"""Dziennik audytu operacji czyszczenia danych."""

from __future__ import annotations

import csv
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterable

import pandas as pd

from ..utils.exceptions import ExportError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AuditEntry:
    """Pojedynczy wpis dziennika audytu."""

    operation: str
    timestamp: datetime
    description: str = ""
    column: str | None = None
    parameters: dict[str, Any] = field(default_factory=dict)
    rows_before: int = 0
    rows_after: int = 0
    affected_rows: int = 0
    affected_values: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Serializuje wpis do słownika (JSON-friendly)."""
        return {
            "operation": self.operation,
            "timestamp": self.timestamp.isoformat(timespec="seconds"),
            "column": self.column,
            "parameters": self.parameters,
            "rows_before": self.rows_before,
            "rows_after": self.rows_after,
            "affected_rows": self.affected_rows,
            "affected_values": self.affected_values,
            "description": self.description,
        }

    def display_time(self) -> str:
        """Data i godzina w formacie czytelnym dla użytkownika."""
        return self.timestamp.strftime("%Y-%m-%d %H:%M:%S")


class AuditLogger:
    """Przechowuje i eksportuje historię operacji na zbiorze danych."""

    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self._entries: list[AuditEntry] = []
        self._clock = clock or datetime.now

    # ------------------------------------------------------------------
    # Zapis
    # ------------------------------------------------------------------
    def log(
        self,
        operation: str,
        *,
        description: str = "",
        column: str | None = None,
        parameters: dict[str, Any] | None = None,
        rows_before: int = 0,
        rows_after: int = 0,
        affected_rows: int = 0,
        affected_values: int = 0,
    ) -> AuditEntry:
        """Dodaje wpis do dziennika i zwraca go."""
        entry = AuditEntry(
            operation=operation,
            timestamp=self._clock(),
            description=description,
            column=column,
            parameters=dict(parameters or {}),
            rows_before=int(rows_before),
            rows_after=int(rows_after),
            affected_rows=int(affected_rows),
            affected_values=int(affected_values),
        )
        self._entries.append(entry)
        logger.info("Audyt: %s (%s → %s)", operation, rows_before, rows_after)
        return entry

    def clear(self) -> None:
        """Usuwa wszystkie wpisy."""
        self._entries.clear()

    # ------------------------------------------------------------------
    # Odczyt
    # ------------------------------------------------------------------
    @property
    def entries(self) -> tuple[AuditEntry, ...]:
        """Niemutowalny widok wszystkich wpisów."""
        return tuple(self._entries)

    @property
    def is_empty(self) -> bool:
        """Czy dziennik jest pusty."""
        return not self._entries

    def __len__(self) -> int:
        return len(self._entries)

    def to_dicts(self) -> list[dict[str, Any]]:
        """Zwraca wszystkie wpisy jako listę słowników."""
        return [entry.to_dict() for entry in self._entries]

    def to_dataframe(self) -> pd.DataFrame:
        """Buduje tabelę wpisów do prezentacji w GUI."""
        columns = [
            "Lp.",
            "Operacja",
            "Czas",
            "Kolumna",
            "Wiersze przed",
            "Wiersze po",
            "Zmienione wiersze",
            "Zmienione wartości",
            "Opis",
        ]
        rows = [
            [
                index + 1,
                entry.operation,
                entry.display_time(),
                entry.column or "—",
                entry.rows_before,
                entry.rows_after,
                entry.affected_rows,
                entry.affected_values,
                entry.description or "—",
            ]
            for index, entry in enumerate(self._entries)
        ]
        return pd.DataFrame(rows, columns=columns)

    # ------------------------------------------------------------------
    # Eksport
    # ------------------------------------------------------------------
    def export_json(self, path: str | Path) -> Path:
        """Zapisuje dziennik jako plik JSON."""
        destination = self._prepare_path(path)
        payload = {
            "generated_at": self._clock().isoformat(timespec="seconds"),
            "entry_count": len(self._entries),
            "entries": self.to_dicts(),
        }
        try:
            destination.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError as exc:
            raise ExportError(
                f"Nie można zapisać raportu JSON w „{destination}”. "
                "Sprawdź uprawnienia dostępu."
            ) from exc
        return destination

    def export_csv(self, path: str | Path) -> Path:
        """Zapisuje dziennik jako plik CSV (UTF-8)."""
        destination = self._prepare_path(path)
        fieldnames = [
            "operation",
            "timestamp",
            "column",
            "parameters",
            "rows_before",
            "rows_after",
            "affected_rows",
            "affected_values",
            "description",
        ]
        try:
            with destination.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fieldnames)
                writer.writeheader()
                for entry in self._entries:
                    row = entry.to_dict()
                    row["parameters"] = json.dumps(
                        row["parameters"], ensure_ascii=False, sort_keys=True
                    )
                    row["column"] = row["column"] or ""
                    writer.writerow(row)
        except OSError as exc:
            raise ExportError(
                f"Nie można zapisać raportu CSV w „{destination}”. "
                "Sprawdź uprawnienia dostępu."
            ) from exc
        return destination

    @staticmethod
    def _prepare_path(path: str | Path) -> Path:
        destination = Path(path).expanduser()
        if destination.suffix.lower() not in {".json", ".csv"}:
            destination = destination.with_suffix(".json")
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ExportError(
                f"Nie można utworzyć katalogu „{destination.parent}”."
            ) from exc
        return destination


def export_entries(entries: Iterable[AuditEntry], path: str | Path) -> Path:
    """Eksportuje dowolną kolekcję wpisów do JSON lub CSV."""
    logger_instance = AuditLogger()
    for entry in entries:
        logger_instance._entries.append(entry)  # noqa: SLF001 - kontrolowany import
    destination = Path(path)
    if destination.suffix.lower() == ".csv":
        return logger_instance.export_csv(destination)
    return logger_instance.export_json(destination)
