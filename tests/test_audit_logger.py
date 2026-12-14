"""Testy dziennika audytu i sesji danych."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from data_quality_studio.core.audit_logger import AuditLogger, export_entries
from data_quality_studio.core.cleaner import DataCleaner
from data_quality_studio.core.session import DataSession

FIXED_TIME = datetime(2026, 1, 15, 12, 30, 45)


@pytest.fixture()
def logger() -> AuditLogger:
    """Dziennik z deterministycznym zegarem."""
    return AuditLogger(clock=lambda: FIXED_TIME)


def test_log_and_entries(logger: AuditLogger) -> None:
    """Wpis trafia do dziennika z poprawnymi metadanymi."""
    entry = logger.log(
        "fill_missing_values",
        description="Wypełniono braki.",
        column="income",
        parameters={"strategy": "median"},
        rows_before=12,
        rows_after=12,
        affected_rows=3,
        affected_values=3,
    )
    assert len(logger) == 1
    assert not logger.is_empty
    assert logger.entries[0] is entry
    assert entry.timestamp == FIXED_TIME
    assert entry.display_time() == "2026-01-15 12:30:45"
    assert entry.to_dict()["operation"] == "fill_missing_values"


def test_to_dataframe_columns(logger: AuditLogger) -> None:
    """Tabela audytu ma polskie nagłówki i wiersz danych."""
    logger.log("remove_duplicates", rows_before=15, rows_after=13, affected_rows=2)
    frame = logger.to_dataframe()
    assert list(frame.columns) == [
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
    assert frame.iloc[0]["Operacja"] == "remove_duplicates"
    assert frame.iloc[0]["Lp."] == 1
    assert frame.iloc[0]["Kolumna"] == "—"


def test_clear(logger: AuditLogger) -> None:
    """Czyszczenie usuwa wszystkie wpisy."""
    logger.log("a")
    logger.log("b")
    assert len(logger) == 2
    logger.clear()
    assert logger.is_empty
    assert len(logger) == 0


def test_export_json(logger: AuditLogger, tmp_path: Path) -> None:
    """Eksport JSON zawiera licznik i wpisy w UTF-8."""
    logger.log("reset_dataset", description="Reset.", rows_before=10, rows_after=10)
    destination = logger.export_json(tmp_path / "audyt.json")
    assert destination.exists()
    payload = json.loads(destination.read_text(encoding="utf-8"))
    assert payload["entry_count"] == 1
    assert payload["entries"][0]["operation"] == "reset_dataset"
    assert payload["generated_at"].startswith("2026-01-15T12:30:45")


def test_export_csv(logger: AuditLogger, tmp_path: Path) -> None:
    """Eksport CSV jest czytelny i zawiera BOM UTF-8."""
    logger.log("fill_missing_values", column="age", parameters={"strategy": "mean"})
    destination = logger.export_csv(tmp_path / "audyt.csv")
    raw = destination.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    with destination.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 1
    assert rows[0]["operation"] == "fill_missing_values"
    assert json.loads(rows[0]["parameters"]) == {"strategy": "mean"}


def test_export_entries_iterable(logger: AuditLogger, tmp_path: Path) -> None:
    """Dowolna kolekcja wpisów może zostać wyeksportowana."""
    logger.log("one")
    logger.log("two")
    destination = export_entries(logger.entries, tmp_path / "wybrane.json")
    payload = json.loads(destination.read_text(encoding="utf-8"))
    assert payload["entry_count"] == 2


def test_export_default_suffix(logger: AuditLogger, tmp_path: Path) -> None:
    """Brak rozszerzenia oznacza format JSON."""
    logger.log("one")
    destination = logger.export_json(tmp_path / "raport")
    assert destination.suffix == ".json"


def test_session_apply_and_reset(missing_dataframe: pd.DataFrame) -> None:
    """Sesja zapisuje operacje i pozwala wrócić do oryginału."""
    session = DataSession(missing_dataframe, clock=lambda: FIXED_TIME)
    result = DataCleaner().fill_missing(missing_dataframe, "income", "median")
    session.apply(result)
    assert session.rows == 12
    assert session.audit.to_dataframe().iloc[0]["Operacja"] == "fill_missing_values"
    assert session.is_modified

    session.reset()
    assert len(session.history) == 2
    assert session.history[-1].operation == "reset_dataset"
    assert session.working.equals(missing_dataframe)
    assert not session.is_modified


def test_session_copies_are_defensive(missing_dataframe: pd.DataFrame) -> None:
    """Modyfikacja kopii roboczej nie zmienia oryginału ani sesji."""
    session = DataSession(missing_dataframe)
    working = session.working
    working.loc[0, "age"] = 999
    assert session.working.loc[0, "age"] != 999
    original = session.original
    original.loc[0, "age"] = 888
    assert session.original.loc[0, "age"] != 888
    assert missing_dataframe.loc[0, "age"] == 25


def test_session_stats(missing_dataframe: pd.DataFrame) -> None:
    """Statystyki sesji opisują zbiór roboczy."""
    session = DataSession(missing_dataframe)
    stats = session.stats()
    assert stats["rows"] == 12
    assert stats["columns"] == 5
    assert stats["missing_values"] == 9
    assert stats["duplicate_rows"] == 0
    assert stats["operations"] == 0
    assert session.dimensions == (12, 5)
