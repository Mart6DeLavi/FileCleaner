"""Operacje czyszczenia danych.

Każda metoda zwraca :class:`CleaningResult` z nową kopią ramki danych,
statystykami wpływu operacji i metadanymi do dziennika audytu. Oryginalna
ramka nigdy nie jest modyfikowana.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from ..utils.exceptions import CleaningError, DataValidationError
from ..utils.validators import (
    is_numeric_column,
    require_column,
    require_dataframe,
    require_numeric_column,
)
from .models import CleaningResult
from .outlier_detector import IQRDetector, IQRResult, OutlierHandler

FILL_STRATEGIES = ("mean", "median", "mode", "constant")
INVALID_POLICIES = ("to_nan", "keep")
OUTLIER_ACTIONS = ("mark", "remove", "clip")


class DataCleaner:
    """Zestaw niezależnych od GUI operacji czyszczenia danych."""

    # ------------------------------------------------------------------
    # Brakujące wartości
    # ------------------------------------------------------------------
    def remove_missing_rows(
        self, dataframe: pd.DataFrame, columns: list[str] | None = None
    ) -> CleaningResult:
        """Usuwa wiersze zawierające brakujące wartości.

        Args:
            dataframe: dane wejściowe.
            columns: opcjonalny podzbiór kolumn; ``None`` oznacza wszystkie.
        """
        require_dataframe(dataframe)
        selected = self._validated_columns(dataframe, columns)
        mask = dataframe[selected].isna().any(axis=1) if selected else dataframe.isna().any(axis=1)
        new_dataframe = dataframe.loc[~mask].copy(deep=True)
        affected = int(mask.sum())
        return CleaningResult(
            dataframe=new_dataframe,
            rows_before=len(dataframe),
            rows_after=len(new_dataframe),
            affected_rows=affected,
            affected_values=int(dataframe.loc[mask, selected].isna().sum().sum()) if selected else int(
                dataframe.loc[mask].isna().sum().sum()
            ),
            affected_columns=selected,
            description=(
                f"Usunięto {affected} wierszy zawierających brakujące wartości."
            ),
            operation="remove_missing_rows",
            parameters={"columns": selected},
        )

    def remove_missing_columns(
        self, dataframe: pd.DataFrame, threshold: float = 0.0
    ) -> CleaningResult:
        """Usuwa kolumny, w których udział braków przekracza ``threshold``.

        Args:
            threshold: dopuszczalny udział braków w przedziale 0–1
                (0.0 oznacza usunięcie każdej kolumny z jakimkolwiek brakiem).
        """
        require_dataframe(dataframe)
        if not 0.0 <= threshold <= 1.0:
            raise DataValidationError("Próg braków musi mieścić się w zakresie 0–1.")
        missing_ratio = dataframe.isna().mean()
        to_drop = missing_ratio[missing_ratio > threshold].index.tolist()
        if len(to_drop) == len(dataframe.columns):
            raise CleaningError(
                "Operacja usunęłaby wszystkie kolumny. Wybierz inny próg braków."
            )
        new_dataframe = dataframe.drop(columns=to_drop).copy(deep=True)
        return CleaningResult(
            dataframe=new_dataframe,
            rows_before=len(dataframe),
            rows_after=len(new_dataframe),
            affected_rows=0,
            affected_values=int(dataframe[to_drop].isna().sum().sum()) if to_drop else 0,
            affected_columns=to_drop,
            description=(
                f"Usunięto {len(to_drop)} kolumn z brakami: "
                + (", ".join(to_drop) if to_drop else "brak")
                + "."
            ),
            operation="remove_missing_columns",
            parameters={"threshold": threshold, "removed_columns": to_drop},
        )

    def fill_missing(
        self,
        dataframe: pd.DataFrame,
        column: str,
        strategy: str,
        constant: Any | None = None,
    ) -> CleaningResult:
        """Wypełnia brakujące wartości wybraną strategią.

        Strategie: ``mean``, ``median`` (tylko kolumny numeryczne), ``mode``
        (dominanta) oraz ``constant`` (stała wartość).
        """
        require_dataframe(dataframe)
        require_column(dataframe, column)
        if strategy not in FILL_STRATEGIES:
            raise CleaningError(
                f"Nieznana strategia wypełniania: „{strategy}”. "
                f"Dostępne: {', '.join(FILL_STRATEGIES)}."
            )
        series = dataframe[column]
        missing_mask = series.isna()
        missing_count = int(missing_mask.sum())
        if missing_count == 0:
            return CleaningResult(
                dataframe=dataframe.copy(deep=True),
                rows_before=len(dataframe),
                rows_after=len(dataframe),
                affected_rows=0,
                affected_values=0,
                affected_columns=[column],
                description=f"Kolumna „{column}” nie zawiera braków.",
                operation="fill_missing_values",
                parameters={"column": column, "strategy": strategy},
            )

        new_dataframe = dataframe.copy(deep=True)
        fill_value: Any
        if strategy in {"mean", "median"}:
            if not is_numeric_column(dataframe, column):
                raise CleaningError(
                    f"Strategia „{strategy}” wymaga kolumny numerycznej; "
                    f"kolumna „{column}” ma typ {dataframe[column].dtype}."
                )
            numeric = pd.to_numeric(dataframe[column], errors="coerce")
            if numeric.notna().sum() == 0:
                raise CleaningError(
                    f"Nie można obliczyć wartości dla kolumny „{column}” – brak danych."
                )
            fill_value = float(numeric.mean()) if strategy == "mean" else float(numeric.median())
            new_dataframe[column] = numeric.fillna(fill_value)
        elif strategy == "mode":
            valid = series.dropna()
            if valid.empty:
                raise CleaningError(
                    f"Nie można obliczyć dominanty dla kolumny „{column}” – brak danych."
                )
            fill_value = valid.mode().iloc[0]
            new_dataframe[column] = series.fillna(fill_value)
        else:  # constant
            if constant is None or (isinstance(constant, str) and constant.strip() == ""):
                raise CleaningError("Podaj wartość stałą do wypełnienia braków.")
            fill_value = self._coerce_constant(dataframe, column, constant)
            new_dataframe[column] = series.fillna(fill_value)

        return CleaningResult(
            dataframe=new_dataframe,
            rows_before=len(dataframe),
            rows_after=len(new_dataframe),
            affected_rows=missing_count,
            affected_values=missing_count,
            affected_columns=[column],
            description=(
                f"Wypełniono {missing_count} braków w kolumnie „{column}” "
                f"strategią „{strategy}” (wartość: {fill_value})."
            ),
            operation="fill_missing_values",
            parameters={
                "column": column,
                "strategy": strategy,
                "fill_value": _native(fill_value),
            },
        )

    def fill_missing_constant(
        self, dataframe: pd.DataFrame, column: str, value: Any
    ) -> CleaningResult:
        """Wypełnia braki w kolumnie podaną stałą wartością."""
        return self.fill_missing(dataframe, column, "constant", constant=value)

    # ------------------------------------------------------------------
    # Duplikaty
    # ------------------------------------------------------------------
    def remove_duplicates(
        self, dataframe: pd.DataFrame, subset: list[str] | None = None
    ) -> CleaningResult:
        """Usuwa pełne duplikaty wierszy (lub duplikaty klucza ``subset``)."""
        require_dataframe(dataframe)
        selected = self._validated_columns(dataframe, subset)
        duplicated = dataframe.duplicated(subset=selected or None, keep="first")
        new_dataframe = dataframe.loc[~duplicated].copy(deep=True)
        affected = int(duplicated.sum())
        return CleaningResult(
            dataframe=new_dataframe,
            rows_before=len(dataframe),
            rows_after=len(new_dataframe),
            affected_rows=affected,
            affected_values=affected,
            affected_columns=selected,
            description=(
                f"Usunięto {affected} duplikatów wierszy"
                + (f" (klucz: {', '.join(selected)})." if selected else ".")
            ),
            operation="remove_duplicates",
            parameters={"subset": selected},
        )

    # ------------------------------------------------------------------
    # Wartości nieprawidłowe
    # ------------------------------------------------------------------
    def convert_to_numeric(
        self,
        dataframe: pd.DataFrame,
        column: str,
        invalid_policy: str = "to_nan",
    ) -> CleaningResult:
        """Konwertuje kolumnę tekstową do liczb.

        Args:
            invalid_policy: ``"to_nan"`` zamienia niekonwertowalne wartości
                na braki, ``"keep"`` pozostawia je bez zmian.
        """
        require_dataframe(dataframe)
        require_column(dataframe, column)
        if invalid_policy not in INVALID_POLICIES:
            raise CleaningError(
                f"Nieznana polityka obsługi błędnych wartości: „{invalid_policy}”."
            )
        if is_numeric_column(dataframe, column):
            return CleaningResult(
                dataframe=dataframe.copy(deep=True),
                rows_before=len(dataframe),
                rows_after=len(dataframe),
                affected_rows=0,
                affected_values=0,
                affected_columns=[column],
                description=f"Kolumna „{column}” już zawiera wartości numeryczne.",
                operation="convert_invalid_values",
                parameters={"column": column, "invalid_policy": invalid_policy},
            )

        series = dataframe[column]
        converted = pd.to_numeric(series, errors="coerce")
        invalid_mask = converted.isna() & series.notna()
        affected = int(invalid_mask.sum())

        new_dataframe = dataframe.copy(deep=True)
        if affected == 0:
            new_dataframe[column] = converted
        elif invalid_policy == "keep":
            kept = converted.astype(object)
            kept.loc[invalid_mask] = series.loc[invalid_mask]
            new_dataframe[column] = kept
        else:
            new_dataframe[column] = converted

        return CleaningResult(
            dataframe=new_dataframe,
            rows_before=len(dataframe),
            rows_after=len(new_dataframe),
            affected_rows=affected,
            affected_values=affected,
            affected_columns=[column],
            description=(
                f"Skonwertowano kolumnę „{column}” do liczb; "
                f"{affected} wartości nieprawidłowych "
                + (
                    "pozostawiono bez zmian."
                    if invalid_policy == "keep"
                    else "zamieniono na braki."
                )
            ),
            operation="convert_invalid_values",
            parameters={"column": column, "invalid_policy": invalid_policy},
        )

    # ------------------------------------------------------------------
    # Wartości odstające
    # ------------------------------------------------------------------
    def handle_outliers(
        self,
        dataframe: pd.DataFrame,
        column: str,
        action: str,
        factor: float = 1.5,
    ) -> CleaningResult:
        """Wykrywa outliery IQR i wykonuje wybraną akcję.

        Args:
            action: ``"mark"``, ``"remove"`` lub ``"clip"``.
        """
        if action not in OUTLIER_ACTIONS:
            raise CleaningError(
                f"Nieznana akcja dla wartości odstających: „{action}”. "
                f"Dostępne: {', '.join(OUTLIER_ACTIONS)}."
            )
        result = IQRDetector(factor).detect(dataframe, column)
        return self._apply_outlier_action(dataframe, result, action)

    @staticmethod
    def _apply_outlier_action(
        dataframe: pd.DataFrame, result: IQRResult, action: str
    ) -> CleaningResult:
        if action == "mark":
            return OutlierHandler.mark(dataframe, result)
        if action == "remove":
            return OutlierHandler.remove(dataframe, result)
        if action == "clip":
            return OutlierHandler.clip(dataframe, result)
        raise CleaningError(f"Nieznana akcja dla wartości odstających: „{action}”.")

    # ------------------------------------------------------------------
    # Pomocnicze
    # ------------------------------------------------------------------
    @staticmethod
    def _validated_columns(
        dataframe: pd.DataFrame, columns: list[str] | None
    ) -> list[str]:
        if columns is None:
            return list(dataframe.columns)
        if isinstance(columns, str):
            raise DataValidationError("Lista kolumn musi być listą nazw, nie tekstem.")
        if not columns:
            return []
        missing = [column for column in columns if column not in dataframe.columns]
        if missing:
            raise DataValidationError(
                "Kolumny nie istnieją w zbiorze: " + ", ".join(missing)
            )
        return list(columns)

    @staticmethod
    def _coerce_constant(
        dataframe: pd.DataFrame, column: str, constant: Any
    ) -> Any:
        if is_numeric_column(dataframe, column):
            try:
                return float(str(constant).replace(",", "."))
            except (TypeError, ValueError) as exc:
                raise CleaningError(
                    f"Kolumna „{column}” jest numeryczna – wartość stała musi być liczbą."
                ) from exc
        return str(constant)


def _native(value: Any) -> Any:
    """Konwertuje typy numpy/pandas do typów wbudowanych."""
    if hasattr(value, "item"):
        try:
            return value.item()
        except (ValueError, TypeError):  # pragma: no cover - rzadkie przypadki
            return str(value)
    return value


__all__ = ["DataCleaner", "FILL_STRATEGIES", "INVALID_POLICIES", "OUTLIER_ACTIONS"]
