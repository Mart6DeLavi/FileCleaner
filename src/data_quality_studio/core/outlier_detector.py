"""Detekcja i obsługa wartości odstających metodą IQR.

Wzory::

    IQR = Q3 - Q1
    dolna granica = Q1 - 1.5 * IQR
    górna granica = Q3 + 1.5 * IQR
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from ..config import IQR_FACTOR, MIN_IQR_OBSERVATIONS
from ..utils.exceptions import DataValidationError, OutlierDetectionError
from ..utils.validators import require_dataframe, require_numeric_column
from .models import CleaningResult


@dataclass(frozen=True)
class IQRResult:
    """Wynik detekcji wartości odstających dla jednej kolumny."""

    column: str
    q1: float
    q3: float
    iqr: float
    lower_bound: float
    upper_bound: float
    outlier_count: int
    total_values: int
    outlier_indices: list[Any] = field(default_factory=list)
    outlier_values: list[float] = field(default_factory=list)
    is_constant: bool = False
    factor: float = IQR_FACTOR

    @property
    def outlier_pct(self) -> float:
        """Udział wartości odstających wśród wartości niebrakujących."""
        return self.outlier_count / self.total_values * 100 if self.total_values else 0.0

    def as_dict(self) -> dict[str, Any]:
        """Słownik z wynikiem detekcji."""
        return {
            "column": self.column,
            "q1": self.q1,
            "q3": self.q3,
            "iqr": self.iqr,
            "lower_bound": self.lower_bound,
            "upper_bound": self.upper_bound,
            "outlier_count": self.outlier_count,
            "total_values": self.total_values,
            "outlier_pct": self.outlier_pct,
            "is_constant": self.is_constant,
            "factor": self.factor,
        }

    def summary(self) -> str:
        """Czytelne podsumowanie po polsku."""
        if self.is_constant:
            return (
                f"Kolumna „{self.column}” jest stała (IQR = 0); "
                "nie wykryto wartości odstających."
            )
        return (
            f"Kolumna „{self.column}”: Q1={self.q1:g}, Q3={self.q3:g}, "
            f"IQR={self.iqr:g}, granice=[{self.lower_bound:g}, {self.upper_bound:g}], "
            f"outliery={self.outlier_count}."
        )


class IQRDetector:
    """Wykrywa wartości odstające metodą rozstępu międzykwartylowego."""

    def __init__(self, factor: float = IQR_FACTOR) -> None:
        if factor <= 0:
            raise DataValidationError("Współczynnik IQR musi być liczbą dodatnią.")
        self.factor = float(factor)

    def detect(
        self, dataframe: pd.DataFrame, column: str, factor: float | None = None
    ) -> IQRResult:
        """Oblicza granice IQR i wykrywa wartości odstające.

        Raises:
            DataValidationError: brak kolumny lub kolumna nienumeryczna.
            OutlierDetectionError: kolumna nie zawiera wartości numerycznych.
        """
        require_dataframe(dataframe)
        require_numeric_column(dataframe, column)
        multiplier = float(factor) if factor is not None else self.factor
        if multiplier <= 0:
            raise DataValidationError("Współczynnik IQR musi być liczbą dodatnią.")

        series = pd.to_numeric(dataframe[column], errors="coerce")
        valid = series.dropna()
        if valid.empty:
            raise OutlierDetectionError(
                f"Kolumna „{column}” nie zawiera żadnych wartości numerycznych."
            )

        q1 = float(valid.quantile(0.25))
        q3 = float(valid.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - multiplier * iqr
        upper = q3 + multiplier * iqr
        is_constant = iqr == 0

        if is_constant:
            mask = pd.Series(False, index=series.index)
        else:
            mask = series.notna() & ((series < lower) | (series > upper))

        indices = list(series.index[mask])
        values = [float(value) for value in series[mask].tolist()]
        return IQRResult(
            column=column,
            q1=q1,
            q3=q3,
            iqr=iqr,
            lower_bound=lower,
            upper_bound=upper,
            outlier_count=int(mask.sum()),
            total_values=int(len(valid)),
            outlier_indices=indices,
            outlier_values=values,
            is_constant=is_constant,
            factor=multiplier,
        )

    @staticmethod
    def is_usable(dataframe: pd.DataFrame, column: str) -> bool:
        """Czy kolumna nadaje się do analizy IQR (numeryczna, min. 4 wartości)."""
        if column not in dataframe.columns:
            return False
        if not pd.api.types.is_numeric_dtype(dataframe[column]):
            return False
        return int(dataframe[column].dropna().shape[0]) >= MIN_IQR_OBSERVATIONS

    def mask(self, dataframe: pd.DataFrame, result: IQRResult) -> pd.Series:
        """Zwraca maskę logiczną wartości odstających dla wyników detekcji."""
        if result.column not in dataframe.columns:
            raise DataValidationError(f"Kolumna „{result.column}” nie istnieje.")
        series = pd.to_numeric(dataframe[result.column], errors="coerce")
        if result.is_constant:
            return pd.Series(False, index=series.index)
        return series.notna() & (
            (series < result.lower_bound) | (series > result.upper_bound)
        )


class OutlierHandler:
    """Wykonuje akcje na wykrytych wartościach odstających."""

    @staticmethod
    def mark(
        dataframe: pd.DataFrame,
        result: IQRResult,
        marker_column: str = "is_outlier",
    ) -> CleaningResult:
        """Dodaje kolumnę logiczną oznaczającą wartości odstające."""
        require_dataframe(dataframe)
        detector = IQRDetector(result.factor)
        mask = detector.mask(dataframe, result)
        new_dataframe = dataframe.copy(deep=True)
        new_dataframe[marker_column] = mask
        return CleaningResult(
            dataframe=new_dataframe,
            rows_before=len(dataframe),
            rows_after=len(new_dataframe),
            affected_rows=int(mask.sum()),
            affected_values=int(mask.sum()),
            affected_columns=[result.column, marker_column],
            description=(
                f"Oznaczono {int(mask.sum())} wartości odstających w kolumnie "
                f"„{result.column}” (kolumna „{marker_column}”)."
            ),
            operation="mark_outliers",
            parameters={"column": result.column, "marker_column": marker_column},
        )

    @staticmethod
    def remove(dataframe: pd.DataFrame, result: IQRResult) -> CleaningResult:
        """Usuwa wiersze zawierające wartości odstające."""
        require_dataframe(dataframe)
        detector = IQRDetector(result.factor)
        mask = detector.mask(dataframe, result)
        new_dataframe = dataframe.loc[~mask].copy(deep=True)
        return CleaningResult(
            dataframe=new_dataframe,
            rows_before=len(dataframe),
            rows_after=len(new_dataframe),
            affected_rows=int(mask.sum()),
            affected_values=int(mask.sum()),
            affected_columns=[result.column],
            description=(
                f"Usunięto {int(mask.sum())} wierszy z wartościami odstającymi "
                f"w kolumnie „{result.column}”."
            ),
            operation="remove_outliers",
            parameters={"column": result.column, "factor": result.factor},
        )

    @staticmethod
    def clip(dataframe: pd.DataFrame, result: IQRResult) -> CleaningResult:
        """Winsoryzacja: przycina wartości do granic IQR."""
        require_dataframe(dataframe)
        detector = IQRDetector(result.factor)
        mask = detector.mask(dataframe, result)
        new_dataframe = dataframe.copy(deep=True)
        series = pd.to_numeric(new_dataframe[result.column], errors="coerce")
        new_dataframe[result.column] = series.clip(
            lower=result.lower_bound, upper=result.upper_bound
        )
        affected = int(mask.sum())
        return CleaningResult(
            dataframe=new_dataframe,
            rows_before=len(dataframe),
            rows_after=len(new_dataframe),
            affected_rows=affected,
            affected_values=affected,
            affected_columns=[result.column],
            description=(
                f"Przycięto {affected} wartości w kolumnie „{result.column}” "
                f"do granic [{result.lower_bound:g}, {result.upper_bound:g}]."
            ),
            operation="clip_outliers",
            parameters={
                "column": result.column,
                "factor": result.factor,
                "lower_bound": result.lower_bound,
                "upper_bound": result.upper_bound,
            },
        )


__all__ = ["IQRDetector", "IQRResult", "OutlierHandler"]
