"""Walidacja konfiguracji wykresów.

Moduł nie rysuje wykresów – sprawdza, czy wybrane kolumny i parametry mają
sens dla danego typu wykresu i zwraca czytelne błędy po polsku.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import pandas as pd

from ..config import DEFAULT_BINS, DEFAULT_TOP_N, MAX_BINS, MAX_TOP_N, MIN_BINS
from ..utils.exceptions import DataValidationError
from ..utils.validators import (
    is_categorical_column,
    is_numeric_column,
    require_column,
    require_dataframe,
)

AGREGATIONS = ("count", "mean", "sum", "median")


class ChartType(str, Enum):
    """Dostępne typy wykresów."""

    HISTOGRAM = "histogram"
    SCATTER = "scatter"
    BOX = "box"
    BAR = "bar"
    CORRELATION = "correlation"

    @property
    def label(self) -> str:
        """Polska nazwa typu wykresu."""
        return {
            ChartType.HISTOGRAM: "Histogram",
            ChartType.SCATTER: "Wykres punktowy",
            ChartType.BOX: "Wykres pudełkowy",
            ChartType.BAR: "Wykres słupkowy",
            ChartType.CORRELATION: "Macierz korelacji",
        }[self]


@dataclass
class ChartSpec:
    """Konfiguracja wykresu."""

    chart_type: ChartType
    x: str | None = None
    y: str | None = None
    hue: str | None = None
    title: str = ""
    x_label: str = ""
    y_label: str = ""
    bins: int = DEFAULT_BINS
    aggregation: str = "count"
    top_n: int = DEFAULT_TOP_N

    def resolved_title(self) -> str:
        """Tytuł wykresu lub wartość domyślna."""
        if self.title.strip():
            return self.title.strip()
        if self.chart_type is ChartType.HISTOGRAM:
            return f"Rozkład wartości: {self.x}"
        if self.chart_type is ChartType.SCATTER:
            return f"Zależność: {self.y} od {self.x}"
        if self.chart_type is ChartType.BOX:
            return f"Rozkład i wartości odstające: {self.x}"
        if self.chart_type is ChartType.BAR:
            return f"Częstość kategorii: {self.x}"
        return "Macierz korelacji (Pearson)"

    def resolved_x_label(self) -> str:
        """Etykieta osi X."""
        return self.x_label.strip() or (self.x or "")

    def resolved_y_label(self) -> str:
        """Etykieta osi Y."""
        if self.y_label.strip():
            return self.y_label.strip()
        if self.chart_type is ChartType.BAR:
            if self.aggregation == "count" or not self.y:
                return "Liczba wystąpień"
            return f"{self.aggregation} kolumny {self.y}"
        if self.chart_type is ChartType.HISTOGRAM:
            return "Liczba obserwacji"
        if self.chart_type is ChartType.BOX:
            return "Wartość"
        return self.y or ""

    def to_dict(self) -> dict[str, object]:
        """Słownik z konfiguracją wykresu."""
        return {
            "chart_type": self.chart_type.value,
            "x": self.x,
            "y": self.y,
            "hue": self.hue,
            "title": self.title,
            "x_label": self.x_label,
            "y_label": self.y_label,
            "bins": self.bins,
            "aggregation": self.aggregation,
            "top_n": self.top_n,
        }


def numeric_columns(dataframe: pd.DataFrame) -> list[str]:
    """Nazwy kolumn numerycznych (z wyłączeniem logicznych)."""
    return [
        str(column)
        for column in dataframe.columns
        if is_numeric_column(dataframe, str(column))
    ]


def categorical_columns(dataframe: pd.DataFrame) -> list[str]:
    """Nazwy kolumn kategorycznych."""
    return [
        str(column)
        for column in dataframe.columns
        if is_categorical_column(dataframe, str(column))
    ]


class ChartValidator:
    """Sprawdza poprawność konfiguracji wykresu."""

    def validate(self, dataframe: pd.DataFrame, spec: ChartSpec) -> ChartSpec:
        """Waliduje konfigurację i zwraca ją (bez modyfikacji danych).

        Raises:
            DataValidationError: gdy konfiguracja jest niepoprawna.
        """
        require_dataframe(dataframe)
        if dataframe.empty:
            raise DataValidationError("Zbiór danych jest pusty – nie można narysować wykresu.")
        if not isinstance(spec, ChartSpec):
            raise DataValidationError("Niepoprawna konfiguracja wykresu.")
        if spec.chart_type not in ChartType:
            raise DataValidationError("Nieznany typ wykresu.")

        if spec.chart_type is ChartType.HISTOGRAM:
            self._require_numeric(dataframe, spec.x, "Histogram")
            self._validate_bins(spec.bins)
        elif spec.chart_type is ChartType.SCATTER:
            self._require_numeric(dataframe, spec.x, "Wykres punktowy")
            self._require_numeric(dataframe, spec.y, "Wykres punktowy")
            if spec.x == spec.y:
                raise DataValidationError(
                    "Kolumny osi X i Y muszą być różne – wykres punktowy "
                    "wymaga dwóch różnych kolumn numerycznych."
                )
        elif spec.chart_type is ChartType.BOX:
            self._require_numeric(dataframe, spec.x, "Wykres pudełkowy")
            if spec.hue:
                self._require_categorical(dataframe, spec.hue, "Grupowanie")
        elif spec.chart_type is ChartType.BAR:
            self._require_categorical(dataframe, spec.x, "Wykres słupkowy")
            if spec.aggregation not in AGREGATIONS:
                raise DataValidationError(
                    "Nieznana agregacja. Dozwolone: " + ", ".join(AGREGATIONS) + "."
                )
            if spec.aggregation != "count":
                self._require_numeric(dataframe, spec.y, "Agregacja")
            self._validate_top_n(spec.top_n)
        elif spec.chart_type is ChartType.CORRELATION:
            columns = numeric_columns(dataframe)
            if len(columns) < 2:
                raise DataValidationError(
                    "Macierz korelacji wymaga co najmniej dwóch kolumn numerycznych."
                )
        return spec

    # ------------------------------------------------------------------
    # Pomocnicze
    # ------------------------------------------------------------------
    @staticmethod
    def _require_numeric(
        dataframe: pd.DataFrame, column: str | None, context: str
    ) -> None:
        if not column:
            raise DataValidationError(f"{context}: nie wybrano kolumny.")
        require_column(dataframe, column)
        if not is_numeric_column(dataframe, column):
            raise DataValidationError(
                f"{context}: kolumna „{column}” nie jest numeryczna."
            )

    @staticmethod
    def _require_categorical(
        dataframe: pd.DataFrame, column: str | None, context: str
    ) -> None:
        if not column:
            raise DataValidationError(f"{context}: nie wybrano kolumny.")
        require_column(dataframe, column)
        if not is_categorical_column(dataframe, column):
            raise DataValidationError(
                f"{context}: kolumna „{column}” nie jest kategoryczna."
            )

    @staticmethod
    def _validate_bins(bins: int) -> None:
        if not isinstance(bins, int):
            raise DataValidationError("Liczba przedziałów histogramu musi być liczbą całkowitą.")
        if not MIN_BINS <= bins <= MAX_BINS:
            raise DataValidationError(
                f"Liczba przedziałów histogramu musi mieścić się w zakresie "
                f"{MIN_BINS}–{MAX_BINS}."
            )

    @staticmethod
    def _validate_top_n(top_n: int) -> None:
        if not isinstance(top_n, int) or not 1 <= top_n <= MAX_TOP_N:
            raise DataValidationError(
                f"Liczba kategorii na wykresie musi mieścić się w zakresie 1–{MAX_TOP_N}."
            )


__all__ = [
    "AGREGATIONS",
    "ChartSpec",
    "ChartType",
    "ChartValidator",
    "categorical_columns",
    "numeric_columns",
]
