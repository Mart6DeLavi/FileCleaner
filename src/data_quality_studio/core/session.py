"""Sesja danych: oryginalny zbiór, kopia robocza i dziennik audytu."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Callable

import pandas as pd

from ..utils.exceptions import DataValidationError
from .audit_logger import AuditEntry, AuditLogger
from .models import CleaningResult, DatasetMetadata

logger = logging.getLogger(__name__)


class DataSession:
    """Zarządza cyklem życia zbioru danych w aplikacji.

    Przechowuje:

    * ``_original`` – niemodyfikowalny zbiór wczytany z pliku,
    * ``_working`` – kopię roboczą, na której wykonywane są operacje,
    * dziennik audytu wszystkich zmian,
    * metadane zbioru.

    Wszystkie operacje modyfikujące dane działają na kopiach, więc oryginał
    nigdy nie ulega zmianie, a reset jest zawsze możliwy.
    """

    def __init__(
        self,
        dataframe: pd.DataFrame,
        metadata: DatasetMetadata | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        if not isinstance(dataframe, pd.DataFrame):
            raise DataValidationError("Sesja wymaga obiektu DataFrame.")
        self._original: pd.DataFrame = dataframe.copy(deep=True)
        self._working: pd.DataFrame = dataframe.copy(deep=True)
        self._audit = AuditLogger(clock=clock)
        self.metadata = metadata or DatasetMetadata(
            rows=len(dataframe), columns=len(dataframe.columns)
        )
        logger.debug("Utworzono sesję danych: %s wierszy", len(dataframe))

    # ------------------------------------------------------------------
    # Odczyt danych
    # ------------------------------------------------------------------
    @property
    def original(self) -> pd.DataFrame:
        """Głęboka kopia oryginalnego zbioru."""
        return self._original.copy(deep=True)

    @property
    def working(self) -> pd.DataFrame:
        """Głęboka kopia aktualnego zbioru roboczego."""
        return self._working.copy(deep=True)

    @property
    def dataframe(self) -> pd.DataFrame:
        """Alias dla :attr:`working` używany przez widoki."""
        return self.working

    @property
    def audit(self) -> AuditLogger:
        """Dziennik audytu sesji."""
        return self._audit

    @property
    def history(self) -> tuple[AuditEntry, ...]:
        """Wpisy dziennika audytu."""
        return self._audit.entries

    @property
    def rows(self) -> int:
        """Liczba wierszy zbioru roboczego."""
        return int(len(self._working))

    @property
    def columns(self) -> int:
        """Liczba kolumn zbioru roboczego."""
        return int(len(self._working.columns))

    @property
    def is_modified(self) -> bool:
        """Czy zbiór roboczy różni się od oryginału."""
        return not self._working.equals(self._original)

    @property
    def dimensions(self) -> tuple[int, int]:
        """Wymiary zbioru roboczego jako ``(wiersze, kolumny)``."""
        return self.rows, self.columns

    def stats(self) -> dict[str, Any]:
        """Podstawowe statystyki zbioru roboczego."""
        return {
            "rows": self.rows,
            "columns": self.columns,
            "missing_values": int(self._working.isna().sum().sum()),
            "duplicate_rows": int(self._working.duplicated().sum()),
            "is_modified": self.is_modified,
            "operations": len(self._audit),
        }

    # ------------------------------------------------------------------
    # Modyfikacja danych
    # ------------------------------------------------------------------
    def apply(self, result: CleaningResult) -> pd.DataFrame:
        """Zapisuje wynik operacji czyszczenia i tworzy wpis audytu.

        Args:
            result: wynik operacji z nową ramką danych i statystykami.

        Returns:
            Kopia nowego zbioru roboczego.
        """
        if not isinstance(result, CleaningResult):
            raise DataValidationError("Oczekiwano obiektu CleaningResult.")
        if not isinstance(result.dataframe, pd.DataFrame):
            raise DataValidationError("Wynik operacji nie zawiera ramki danych.")

        rows_before = self.rows
        self._working = result.dataframe.copy(deep=True)
        self._audit.log(
            result.operation or "unknown_operation",
            description=result.description,
            column=result.affected_columns[0] if len(result.affected_columns) == 1 else None,
            parameters={
                **result.parameters,
                "affected_columns": list(result.affected_columns),
            },
            rows_before=rows_before,
            rows_after=self.rows,
            affected_rows=result.affected_rows,
            affected_values=result.affected_values,
        )
        logger.info(
            "Zastosowano operację %s: %s → %s wierszy",
            result.operation,
            rows_before,
            self.rows,
        )
        return self.working

    def reset(self) -> pd.DataFrame:
        """Przywraca zbiór roboczy do stanu początkowego i loguje operację."""
        rows_before = self.rows
        self._working = self._original.copy(deep=True)
        self._audit.log(
            "reset_dataset",
            description="Przywrócono pierwotny zbiór danych.",
            parameters={"source": self.metadata.file_name},
            rows_before=rows_before,
            rows_after=self.rows,
            affected_rows=abs(rows_before - self.rows),
            affected_values=0,
        )
        logger.info("Zresetowano zbiór danych do wersji oryginalnej.")
        return self.working

    def replace_working_without_audit(self, dataframe: pd.DataFrame) -> None:
        """Podmienia zbiór roboczy bez wpisu audytu (użycie wewnętrzne/testy)."""
        if not isinstance(dataframe, pd.DataFrame):
            raise DataValidationError("Oczekiwano obiektu DataFrame.")
        self._working = dataframe.copy(deep=True)

    def __repr__(self) -> str:  # pragma: no cover - diagnostyka
        return (
            f"DataSession(rows={self.rows}, columns={self.columns}, "
            f"operations={len(self._audit)})"
        )
