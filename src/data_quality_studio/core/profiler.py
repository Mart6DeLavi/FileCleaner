"""Profilowanie zbiorów danych.

Moduł oblicza statystyki opisowe kolumn, metryki całego zbioru oraz
uproszczoną ocenę jakości danych.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from ..config import MIN_IQR_OBSERVATIONS
from ..utils.validators import is_categorical_column, is_numeric_column, require_dataframe
from .outlier_detector import IQRDetector


@dataclass
class ColumnProfile:
    """Profil pojedynczej kolumny."""

    name: str
    dtype: str
    kind: str
    non_null: int
    missing: int
    missing_pct: float
    unique: int
    mean: float | None = None
    median: float | None = None
    std: float | None = None
    minimum: float | None = None
    maximum: float | None = None
    q25: float | None = None
    q50: float | None = None
    q75: float | None = None
    mode: str | None = None
    mode_frequency: int | None = None
    mode_pct: float | None = None

    def as_dict(self) -> dict[str, Any]:
        """Słownik z profilem kolumny."""
        return {
            "column": self.name,
            "dtype": self.dtype,
            "kind": self.kind,
            "non_null": self.non_null,
            "missing": self.missing,
            "missing_pct": self.missing_pct,
            "unique": self.unique,
            "mean": self.mean,
            "median": self.median,
            "std": self.std,
            "min": self.minimum,
            "max": self.maximum,
            "q25": self.q25,
            "q50": self.q50,
            "q75": self.q75,
            "mode": self.mode,
            "mode_frequency": self.mode_frequency,
            "mode_pct": self.mode_pct,
        }


@dataclass
class DatasetProfile:
    """Pełny profil zbioru danych."""

    rows: int
    columns: int
    total_cells: int
    total_missing: int
    missing_pct: float
    duplicate_rows: int
    duplicate_pct: float
    numeric_columns: list[str] = field(default_factory=list)
    categorical_columns: list[str] = field(default_factory=list)
    column_profiles: list[ColumnProfile] = field(default_factory=list)
    outlier_count: int = 0
    outlier_details: dict[str, int] = field(default_factory=dict)
    quality_score: float = 100.0
    quality_label: str = "Bardzo dobra"

    def as_dict(self) -> dict[str, Any]:
        """Słownik z pełnym profilem."""
        return {
            "rows": self.rows,
            "columns": self.columns,
            "total_cells": self.total_cells,
            "total_missing": self.total_missing,
            "missing_pct": self.missing_pct,
            "duplicate_rows": self.duplicate_rows,
            "duplicate_pct": self.duplicate_pct,
            "numeric_columns": list(self.numeric_columns),
            "categorical_columns": list(self.categorical_columns),
            "outlier_count": self.outlier_count,
            "outlier_details": dict(self.outlier_details),
            "quality_score": self.quality_score,
            "quality_label": self.quality_label,
            "column_profiles": [column.as_dict() for column in self.column_profiles],
        }

    def profile_frame(self) -> pd.DataFrame:
        """Tabela profilu kolumn przygotowana dla widoku GUI."""
        rows = [
            {
                "Kolumna": column.name,
                "Typ": column.dtype,
                "Rodzaj": column.kind,
                "Kompletne": column.non_null,
                "Brakujące": column.missing,
                "Braki (%)": round(column.missing_pct, 2),
                "Unikalne": column.unique,
                "Średnia": _round(column.mean),
                "Mediana": _round(column.median),
                "Odch. std.": _round(column.std),
                "Min": _round(column.minimum),
                "Max": _round(column.maximum),
                "Q25": _round(column.q25),
                "Q50": _round(column.q50),
                "Q75": _round(column.q75),
                "Dominanta": column.mode,
                "Częstość": column.mode_frequency,
            }
            for column in self.column_profiles
        ]
        return pd.DataFrame(rows)


class DatasetProfiler:
    """Oblicza profil zbioru danych i ocenę jego jakości."""

    def __init__(self, outlier_detector: IQRDetector | None = None) -> None:
        self._outliers = outlier_detector or IQRDetector()

    # ------------------------------------------------------------------
    # Profilowanie
    # ------------------------------------------------------------------
    def profile(self, dataframe: pd.DataFrame) -> DatasetProfile:
        """Tworzy kompletny profil zbioru danych."""
        require_dataframe(dataframe)
        rows, columns = dataframe.shape
        total_cells = int(rows * columns)
        total_missing = int(dataframe.isna().sum().sum())
        missing_pct = total_missing / total_cells * 100 if total_cells else 0.0
        duplicate_rows = int(dataframe.duplicated().sum())
        duplicate_pct = duplicate_rows / rows * 100 if rows else 0.0

        profiles = [self.profile_column(dataframe[column]) for column in dataframe.columns]
        numeric_columns = [profile.name for profile in profiles if profile.kind == "numeryczna"]
        categorical_columns = [
            profile.name for profile in profiles if profile.kind == "kategoryczna"
        ]

        outlier_details = self._outlier_details(dataframe, numeric_columns)
        outlier_count = int(sum(outlier_details.values()))

        score = self._quality_score(
            missing_pct=missing_pct,
            duplicate_pct=duplicate_pct,
            outlier_count=outlier_count,
            numeric_cells=self._numeric_cells(dataframe, numeric_columns),
        )
        return DatasetProfile(
            rows=int(rows),
            columns=int(columns),
            total_cells=total_cells,
            total_missing=total_missing,
            missing_pct=missing_pct,
            duplicate_rows=duplicate_rows,
            duplicate_pct=duplicate_pct,
            numeric_columns=numeric_columns,
            categorical_columns=categorical_columns,
            column_profiles=profiles,
            outlier_count=outlier_count,
            outlier_details=outlier_details,
            quality_score=score,
            quality_label=self.quality_label(score),
        )

    def profile_column(self, series: pd.Series) -> ColumnProfile:
        """Tworzy profil jednej kolumny."""
        name = str(series.name)
        total = int(len(series))
        non_null = int(series.notna().sum())
        missing = total - non_null
        missing_pct = missing / total * 100 if total else 0.0
        unique = int(series.nunique(dropna=True))

        profile = ColumnProfile(
            name=name,
            dtype=str(series.dtype),
            kind=self._column_kind(series),
            non_null=non_null,
            missing=missing,
            missing_pct=missing_pct,
            unique=unique,
        )
        self._fill_mode(series, profile)
        if profile.kind == "numeryczna":
            self._fill_numeric_stats(series, profile)
        return profile

    # ------------------------------------------------------------------
    # Ocena jakości
    # ------------------------------------------------------------------
    @staticmethod
    def quality_label(score: float) -> str:
        """Słowna ocena jakości na podstawie punktacji 0–100."""
        if score >= 90:
            return "Bardzo dobra"
        if score >= 75:
            return "Dobra"
        if score >= 55:
            return "Przeciętna"
        if score >= 35:
            return "Słaba"
        return "Krytyczna"

    @staticmethod
    def _quality_score(
        missing_pct: float,
        duplicate_pct: float,
        outlier_count: int,
        numeric_cells: int,
    ) -> float:
        """Uproszczona punktacja jakości (0–100).

        Wzór::

            score = 100 - 55 * udział_braków
                        - 25 * udział_duplikatów
                        - 20 * udział_outlierów_w_komórkach_numerycznych
        """
        missing_ratio = min(max(missing_pct / 100, 0.0), 1.0)
        duplicate_ratio = min(max(duplicate_pct / 100, 0.0), 1.0)
        outlier_ratio = (
            min(outlier_count / numeric_cells, 1.0) if numeric_cells > 0 else 0.0
        )
        score = 100.0 * (1.0 - 0.55 * missing_ratio - 0.25 * duplicate_ratio - 0.20 * outlier_ratio)
        return round(max(0.0, min(100.0, score)), 2)

    # ------------------------------------------------------------------
    # Wykrywanie problemów
    # ------------------------------------------------------------------
    def detect_issues(self, dataframe: pd.DataFrame) -> list[str]:
        """Zwraca listę czytelnych problemów jakościowych w zbiorze."""
        require_dataframe(dataframe)
        issues: list[str] = []
        missing = dataframe.isna().sum()
        missing = missing[missing > 0].sort_values(ascending=False)
        for column, count in missing.items():
            pct = count / len(dataframe) * 100 if len(dataframe) else 0
            issues.append(f"Kolumna „{column}”: {count} braków ({pct:.1f}%).")

        duplicates = int(dataframe.duplicated().sum())
        if duplicates:
            issues.append(f"Wykryto {duplicates} pełnych duplikatów wierszy.")

        for column in dataframe.columns:
            series = dataframe[column]
            if is_numeric_column(dataframe, column):
                valid = series.dropna()
                if len(valid) >= MIN_IQR_OBSERVATIONS and valid.nunique() > 1:
                    try:
                        result = self._outliers.detect(dataframe, column)
                    except Exception:  # noqa: BLE001 - profil nie może przerwać pracy
                        continue
                    if result.outlier_count:
                        issues.append(
                            f"Kolumna „{column}”: {result.outlier_count} wartości odstających (IQR)."
                        )
                if valid.nunique() == 1:
                    issues.append(f"Kolumna „{column}”: brak zmienności (wartość stała).")

        if not issues:
            issues.append("Nie wykryto istotnych problemów jakościowych.")
        return issues

    # ------------------------------------------------------------------
    # Pomocnicze
    # ------------------------------------------------------------------
    @staticmethod
    def _column_kind(series: pd.Series) -> str:
        if pd.api.types.is_bool_dtype(series):
            return "logiczna"
        if pd.api.types.is_datetime64_any_dtype(series):
            return "data"
        if pd.api.types.is_numeric_dtype(series):
            return "numeryczna"
        if is_categorical_column(pd.DataFrame({str(series.name): series}), str(series.name)):
            return "kategoryczna"
        return "inna"

    @staticmethod
    def _fill_mode(series: pd.Series, profile: ColumnProfile) -> None:
        counts = series.dropna().value_counts()
        if counts.empty:
            return
        profile.mode = str(counts.index[0])
        profile.mode_frequency = int(counts.iloc[0])
        non_null = profile.non_null
        profile.mode_pct = (
            round(profile.mode_frequency / non_null * 100, 2) if non_null else 0.0
        )

    @staticmethod
    def _fill_numeric_stats(series: pd.Series, profile: ColumnProfile) -> None:
        numeric = pd.to_numeric(series, errors="coerce").dropna()
        if numeric.empty:
            return
        profile.mean = _to_float(numeric.mean())
        profile.median = _to_float(numeric.median())
        profile.std = _to_float(numeric.std())
        profile.minimum = _to_float(numeric.min())
        profile.maximum = _to_float(numeric.max())
        profile.q25 = _to_float(numeric.quantile(0.25))
        profile.q50 = _to_float(numeric.quantile(0.50))
        profile.q75 = _to_float(numeric.quantile(0.75))

    def _outlier_details(
        self, dataframe: pd.DataFrame, numeric_columns: list[str]
    ) -> dict[str, int]:
        details: dict[str, int] = {}
        for column in numeric_columns:
            valid = dataframe[column].dropna()
            if len(valid) < MIN_IQR_OBSERVATIONS or valid.nunique() <= 1:
                continue
            try:
                result = self._outliers.detect(dataframe, column)
            except Exception:  # noqa: BLE001 - profil ma być odporny
                continue
            if result.outlier_count:
                details[column] = result.outlier_count
        return details

    @staticmethod
    def _numeric_cells(dataframe: pd.DataFrame, numeric_columns: list[str]) -> int:
        if not numeric_columns:
            return 0
        return int(dataframe[numeric_columns].notna().sum().sum())


def _to_float(value: Any) -> float | None:
    if value is None or pd.isna(value) or isinstance(value, complex):
        return None
    return float(value)


def _round(value: float | None, digits: int = 4) -> float | None:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    return round(float(value), digits)


__all__ = ["ColumnProfile", "DatasetProfile", "DatasetProfiler"]
