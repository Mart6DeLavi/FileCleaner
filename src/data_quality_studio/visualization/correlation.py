"""Analiza korelacji kolumn numerycznych."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from ..utils.exceptions import VisualizationError
from ..utils.validators import require_dataframe
from .chart_validator import numeric_columns

CORRELATION_NOTE = "Korelacja nie oznacza przyczynowości."


@dataclass(frozen=True)
class CorrelationPair:
    """Para kolumn o istotnej korelacji."""

    column_a: str
    column_b: str
    coefficient: float
    strength: str

    @property
    def description(self) -> str:
        """Czytelny opis pary kolumn."""
        return (
            f"{self.column_a} ↔ {self.column_b}: r = {self.coefficient:.3f} "
            f"({self.strength})"
        )


class CorrelationAnalyzer:
    """Oblicza macierz korelacji i interpretuje jej wyniki."""

    def correlation_matrix(
        self,
        dataframe: pd.DataFrame,
        method: str = "pearson",
        columns: list[str] | None = None,
    ) -> pd.DataFrame:
        """Zwraca macierz korelacji dla kolumn numerycznych.

        Raises:
            VisualizationError: mniej niż dwie kolumny numeryczne lub brak
                wystarczających danych.
        """
        require_dataframe(dataframe)
        selected = columns or numeric_columns(dataframe)
        selected = [column for column in selected if column in dataframe.columns]
        if len(selected) < 2:
            raise VisualizationError(
                "Analiza korelacji wymaga co najmniej dwóch kolumn numerycznych."
            )
        numeric = dataframe[selected].apply(pd.to_numeric, errors="coerce")
        numeric = numeric.dropna(how="all")
        if numeric.dropna(how="any").shape[0] < 2:
            raise VisualizationError(
                "Zbyt mało kompletnych obserwacji, aby obliczyć korelację."
            )
        matrix = numeric.corr(method=method)
        if matrix.isna().all().all():
            raise VisualizationError(
                "Nie udało się obliczyć korelacji – brak zmienności w danych."
            )
        return matrix

    def strong_pairs(
        self,
        dataframe: pd.DataFrame,
        threshold: float = 0.5,
        method: str = "pearson",
    ) -> list[CorrelationPair]:
        """Zwraca pary kolumn o |r| >= ``threshold``, posortowane malejąco."""
        matrix = self.correlation_matrix(dataframe, method=method)
        pairs: list[CorrelationPair] = []
        columns = list(matrix.columns)
        for index, column_a in enumerate(columns):
            for column_b in columns[index + 1 :]:
                value = matrix.loc[column_a, column_b]
                if pd.isna(value):
                    continue
                coefficient = float(value)
                if abs(coefficient) >= threshold:
                    pairs.append(
                        CorrelationPair(
                            column_a=str(column_a),
                            column_b=str(column_b),
                            coefficient=coefficient,
                            strength=self.strength_label(coefficient),
                        )
                    )
        pairs.sort(key=lambda pair: abs(pair.coefficient), reverse=True)
        return pairs

    @staticmethod
    def strength_label(coefficient: float) -> str:
        """Słowny opis siły korelacji."""
        magnitude = abs(coefficient)
        direction = "dodatnia" if coefficient >= 0 else "ujemna"
        if magnitude >= 0.8:
            return f"bardzo silna {direction}"
        if magnitude >= 0.6:
            return f"silna {direction}"
        if magnitude >= 0.4:
            return f"umiarkowana {direction}"
        if magnitude >= 0.2:
            return f"słaba {direction}"
        return "brak istotnej zależności liniowej"

    def describe(self, dataframe: pd.DataFrame, threshold: float = 0.5) -> str:
        """Krótka interpretacja korelacji w języku polskim."""
        pairs = self.strong_pairs(dataframe, threshold=threshold)
        if not pairs:
            return (
                "Nie wykryto par kolumn o istotnej korelacji liniowej. "
                + CORRELATION_NOTE
            )
        strongest = pairs[0]
        message = (
            f"Najsilniejsza zależność: {strongest.column_a} ↔ {strongest.column_b} "
            f"(r = {strongest.coefficient:.3f}, {strongest.strength}). "
            f"Wykryto {len(pairs)} par o |r| ≥ {threshold:.2f}. "
        )
        return message + CORRELATION_NOTE


__all__ = ["CORRELATION_NOTE", "CorrelationAnalyzer", "CorrelationPair"]
