"""Reguły jakości danych: walidacja zakresu i wykrywanie duplikatów."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from ..utils.exceptions import DataValidationError
from ..utils.validators import require_column, require_dataframe, require_numeric_column, validate_range


@dataclass(frozen=True)
class RangeRule:
    """Reguła walidacji zakresu dla kolumny numerycznej."""

    column: str
    minimum: float
    maximum: float

    def to_dict(self) -> dict[str, Any]:
        """Słownik z parametrami reguły."""
        return {
            "column": self.column,
            "minimum": self.minimum,
            "maximum": self.maximum,
        }


@dataclass
class RangeValidationResult:
    """Wynik walidacji zakresu."""

    column: str
    minimum: float
    maximum: float
    total_rows: int
    valid_count: int
    invalid_count: int
    missing_count: int
    below_count: int = 0
    above_count: int = 0
    invalid_indices: list[Any] = field(default_factory=list)
    invalid_values: list[float] = field(default_factory=list)

    @property
    def all_valid(self) -> bool:
        """Czy wszystkie wartości mieszczą się w zakresie."""
        return self.invalid_count == 0

    def summary(self) -> str:
        """Czytelne podsumowanie wyniku po polsku."""
        return (
            f"Kolumna „{self.column}”: {self.valid_count} poprawnych, "
            f"{self.invalid_count} niepoprawnych, {self.missing_count} braków. "
            f"Zakres [{self.minimum:g}, {self.maximum:g}]."
        )

    def as_dict(self) -> dict[str, Any]:
        """Słownik z wynikiem walidacji."""
        return {
            "column": self.column,
            "minimum": self.minimum,
            "maximum": self.maximum,
            "total_rows": self.total_rows,
            "valid_count": self.valid_count,
            "invalid_count": self.invalid_count,
            "missing_count": self.missing_count,
            "below_count": self.below_count,
            "above_count": self.above_count,
        }


class RangeValidator:
    """Waliduje, czy wartości kolumny mieszczą się w zadanym zakresie.

    Wartości brakujące (NaN) nie są klasyfikowane jako niepoprawne – są
    raportowane osobno w polu ``missing_count``.
    """

    def validate(
        self,
        dataframe: pd.DataFrame,
        column: str,
        minimum: float,
        maximum: float,
    ) -> RangeValidationResult:
        """Sprawdza zakres wartości w kolumnie.

        Raises:
            DataValidationError: brak kolumny, kolumna nienumeryczna,
                niepoprawne granice lub minimum > maximum.
        """
        require_dataframe(dataframe)
        require_numeric_column(dataframe, column)
        low, high = validate_range(minimum, maximum)

        series = dataframe[column]
        numeric = pd.to_numeric(series, errors="coerce")
        present = numeric.notna()
        below = present & (numeric < low)
        above = present & (numeric > high)
        invalid = below | above

        invalid_indices = list(numeric.index[invalid])
        invalid_values = [float(value) for value in numeric[invalid].tolist()]
        return RangeValidationResult(
            column=column,
            minimum=low,
            maximum=high,
            total_rows=int(len(dataframe)),
            valid_count=int((present & ~invalid).sum()),
            invalid_count=int(invalid.sum()),
            missing_count=int((~present).sum()),
            below_count=int(below.sum()),
            above_count=int(above.sum()),
            invalid_indices=invalid_indices,
            invalid_values=invalid_values,
        )

    def invalid_rows(
        self, dataframe: pd.DataFrame, result: RangeValidationResult
    ) -> pd.DataFrame:
        """Zwraca wiersze naruszające regułę (kopia)."""
        if not result.invalid_indices:
            return dataframe.iloc[0:0].copy()
        return dataframe.loc[result.invalid_indices].copy()

    def valid_rows(
        self, dataframe: pd.DataFrame, result: RangeValidationResult
    ) -> pd.DataFrame:
        """Zwraca wiersze spełniające regułę (kopia)."""
        series = pd.to_numeric(dataframe[result.column], errors="coerce")
        mask = series.between(result.minimum, result.maximum, inclusive="both")
        return dataframe.loc[mask].copy()


class DuplicateDetector:
    """Wykrywa pełne duplikaty wierszy."""

    @staticmethod
    def count(dataframe: pd.DataFrame, subset: list[str] | None = None) -> int:
        """Liczba duplikatów (bez pierwszego wystąpienia)."""
        require_dataframe(dataframe)
        DuplicateDetector._validate_subset(dataframe, subset)
        return int(dataframe.duplicated(subset=subset, keep="first").sum())

    @staticmethod
    def find_duplicates(
        dataframe: pd.DataFrame, subset: list[str] | None = None
    ) -> pd.DataFrame:
        """Zwraca kopię wierszy będących duplikatami."""
        require_dataframe(dataframe)
        DuplicateDetector._validate_subset(dataframe, subset)
        return dataframe.loc[dataframe.duplicated(subset=subset, keep="first")].copy()

    @staticmethod
    def find_all_occurrences(
        dataframe: pd.DataFrame, subset: list[str] | None = None
    ) -> pd.DataFrame:
        """Zwraca wszystkie wystąpienia wierszy, które mają duplikaty."""
        require_dataframe(dataframe)
        DuplicateDetector._validate_subset(dataframe, subset)
        return dataframe.loc[dataframe.duplicated(subset=subset, keep=False)].copy()

    @staticmethod
    def _validate_subset(dataframe: pd.DataFrame, subset: list[str] | None) -> None:
        if not subset:
            return
        if isinstance(subset, str):
            raise DataValidationError(
                "Klucz duplikatów musi być listą nazw kolumn, nie pojedynczą nazwą."
            )
        missing = [column for column in subset if column not in dataframe.columns]
        if missing:
            raise DataValidationError(
                "Kolumny klucza duplikatów nie istnieją: " + ", ".join(missing)
            )
        if len(subset) == len(dataframe.columns):
            return


__all__ = [
    "DuplicateDetector",
    "RangeRule",
    "RangeValidationResult",
    "RangeValidator",
]
