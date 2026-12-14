"""Modele danych współdzielone między modułami aplikacji."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class DatasetMetadata:
    """Metadane wczytanego zbioru danych."""

    file_name: str = "zbiór danych"
    source_path: str | None = None
    separator: str | None = None
    encoding: str | None = None
    loaded_at: datetime | None = None
    rows: int = 0
    columns: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Zwraca metadane w formie słownika gotowego do serializacji."""
        return {
            "file_name": self.file_name,
            "source_path": self.source_path,
            "separator": self.separator,
            "encoding": self.encoding,
            "loaded_at": self.loaded_at.isoformat() if self.loaded_at else None,
            "rows": self.rows,
            "columns": self.columns,
        }


@dataclass(frozen=True)
class LoadedDataset:
    """Wynik wczytania pliku CSV: dane oraz informacje o formacie pliku."""

    dataframe: pd.DataFrame
    path: Path
    separator: str
    encoding: str

    @property
    def metadata(self) -> DatasetMetadata:
        """Buduje metadane na podstawie wyniku wczytania."""
        return DatasetMetadata(
            file_name=self.path.name,
            source_path=str(self.path),
            separator=self.separator,
            encoding=self.encoding,
            loaded_at=datetime.now(),
            rows=len(self.dataframe),
            columns=len(self.dataframe.columns),
        )


@dataclass
class CleaningResult:
    """Wynik pojedynczej operacji czyszczenia danych.

    Atrybuty:
        dataframe: nowa ramka danych po operacji (kopia).
        rows_before: liczba wierszy przed operacją.
        rows_after: liczba wierszy po operacji.
        affected_rows: liczba wierszy objętych zmianą.
        affected_values: liczba zmienionych komórek/wartości.
        affected_columns: nazwy kolumn objętych operacją.
        description: czytelny opis wykonanej operacji.
        operation: techniczna nazwa operacji (do dziennika audytu).
        parameters: parametry operacji (do dziennika audytu).
    """

    dataframe: pd.DataFrame
    rows_before: int
    rows_after: int
    affected_rows: int = 0
    affected_values: int = 0
    affected_columns: list[str] = field(default_factory=list)
    description: str = ""
    operation: str = ""
    parameters: dict[str, Any] = field(default_factory=dict)

    @property
    def rows_removed(self) -> int:
        """Liczba usuniętych wierszy (nigdy ujemna)."""
        return max(0, self.rows_before - self.rows_after)

    @property
    def columns_removed(self) -> int:
        """Liczba usuniętych kolumn."""
        return len(self.affected_columns) if self.operation == "remove_missing_columns" else 0

    def summary(self) -> str:
        """Krótki, polski opis wyniku do prezentacji w GUI."""
        return (
            f"{self.description} | wiersze: {self.rows_before} → {self.rows_after}, "
            f"zmienione wiersze: {self.affected_rows}, "
            f"zmienione wartości: {self.affected_values}"
        )
