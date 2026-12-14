"""Walidatory współdzielone przez warstwę logiki biznesowej."""

from __future__ import annotations

from typing import Any

import pandas as pd

from .exceptions import DataValidationError


def require_dataframe(dataframe: Any, name: str = "zbiór danych") -> pd.DataFrame:
    """Sprawdza, czy przekazany obiekt jest niepustą ramką danych.

    Raises:
        DataValidationError: gdy obiekt nie jest DataFrame lub jest ``None``.
    """
    if not isinstance(dataframe, pd.DataFrame):
        raise DataValidationError(f"Obiekt „{name}” nie jest ramką danych pandas.")
    return dataframe


def require_column(dataframe: pd.DataFrame, column: str) -> str:
    """Sprawdza istnienie kolumny i zwraca jej nazwę.

    Raises:
        DataValidationError: gdy kolumna nie istnieje.
    """
    if column is None or column == "":
        raise DataValidationError("Nie wybrano kolumny.")
    if column not in dataframe.columns:
        raise DataValidationError(f"Kolumna „{column}” nie istnieje w zbiorze danych.")
    return column


def is_numeric_column(dataframe: pd.DataFrame, column: str) -> bool:
    """Zwraca ``True``, jeśli kolumna ma typ numeryczny (bez bool)."""
    if column not in dataframe.columns:
        return False
    series = dataframe[column]
    return bool(pd.api.types.is_numeric_dtype(series)) and not bool(
        pd.api.types.is_bool_dtype(series)
    )


def is_categorical_column(dataframe: pd.DataFrame, column: str) -> bool:
    """Zwraca ``True`` dla kolumn tekstowych, kategorycznych i logicznych."""
    if column not in dataframe.columns:
        return False
    series = dataframe[column]
    return bool(
        pd.api.types.is_object_dtype(series)
        or pd.api.types.is_string_dtype(series)
        or isinstance(series.dtype, pd.CategoricalDtype)
        or pd.api.types.is_bool_dtype(series)
    )


def require_numeric_column(dataframe: pd.DataFrame, column: str) -> str:
    """Wymaga kolumny numerycznej.

    Raises:
        DataValidationError: gdy kolumna nie istnieje lub nie jest numeryczna.
    """
    require_column(dataframe, column)
    if not is_numeric_column(dataframe, column):
        raise DataValidationError(
            f"Kolumna „{column}” nie jest numeryczna. Wybierz kolumnę z liczbami."
        )
    return column


def require_categorical_column(dataframe: pd.DataFrame, column: str) -> str:
    """Wymaga kolumny kategorycznej.

    Raises:
        DataValidationError: gdy kolumna nie istnieje lub nie jest kategoryczna.
    """
    require_column(dataframe, column)
    if not is_categorical_column(dataframe, column):
        raise DataValidationError(
            f"Kolumna „{column}” nie jest kategoryczna. Wybierz kolumnę tekstową."
        )
    return column


def require_not_empty(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Wymaga, aby zbiór zawierał co najmniej jeden wiersz.

    Raises:
        DataValidationError: gdy zbiór jest pusty.
    """
    require_dataframe(dataframe)
    if dataframe.empty:
        raise DataValidationError("Zbiór danych nie zawiera żadnych wierszy.")
    return dataframe


def validate_range(minimum: float, maximum: float) -> tuple[float, float]:
    """Sprawdza poprawność zakresu liczbowego.

    Raises:
        DataValidationError: gdy wartości nie są liczbami lub min > max.
    """
    try:
        low = float(minimum)
        high = float(maximum)
    except (TypeError, ValueError) as exc:
        raise DataValidationError("Granice zakresu muszą być liczbami.") from exc
    if pd.isna(low) or pd.isna(high):
        raise DataValidationError("Granice zakresu muszą być liczbami.")
    if low > high:
        raise DataValidationError(
            "Wartość minimalna nie może być większa od wartości maksymalnej."
        )
    return low, high


def validate_positive_int(value: Any, name: str = "wartość", minimum: int = 1) -> int:
    """Konwertuje wartość do liczby całkowitej i sprawdza dolny limit."""
    try:
        number = int(float(value))
    except (TypeError, ValueError) as exc:
        raise DataValidationError(f"Parametr „{name}” musi być liczbą całkowitą.") from exc
    if number < minimum:
        raise DataValidationError(
            f"Parametr „{name}” musi być liczbą całkowitą nie mniejszą niż {minimum}."
        )
    return number
