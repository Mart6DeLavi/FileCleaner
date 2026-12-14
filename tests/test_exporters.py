"""Testy eksportu danych, wykresów i raportów."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import pandas as pd
import pytest

from data_quality_studio.core.audit_logger import AuditLogger
from data_quality_studio.core.data_loader import CsvLoader
from data_quality_studio.core.profiler import DatasetProfiler
from data_quality_studio.exporters.chart_exporter import ChartExporter
from data_quality_studio.exporters.csv_exporter import CsvExporter
from data_quality_studio.exporters.report_exporter import ReportExporter
from data_quality_studio.utils.exceptions import (
    DataValidationError,
    ExportError,
)
from data_quality_studio.visualization.chart_factory import ChartFactory
from data_quality_studio.visualization.chart_validator import ChartSpec, ChartType

FIXED_TIME = datetime(2026, 2, 1, 9, 0, 0)


@pytest.fixture()
def logger() -> AuditLogger:
    """Dziennik audytu z dwoma wpisami."""
    audit = AuditLogger(clock=lambda: FIXED_TIME)
    audit.log(
        "fill_missing_values",
        description="Wypełniono braki medianą.",
        column="income",
        parameters={"strategy": "median"},
        rows_before=15,
        rows_after=15,
        affected_rows=1,
        affected_values=1,
    )
    audit.log(
        "remove_duplicates",
        description="Usunięto duplikaty.",
        rows_before=15,
        rows_after=13,
        affected_rows=2,
    )
    return audit


def test_csv_export_and_reimport(
    basic_dataframe: pd.DataFrame, tmp_path: Path
) -> None:
    """Eksport CSV można ponownie wczytać z zachowaniem polskich znaków."""
    destination = CsvExporter().export(
        basic_dataframe, tmp_path / "dane_cleaned.csv"
    )
    assert destination.exists()
    loaded = CsvLoader().load(destination)
    assert loaded.dataframe.shape == basic_dataframe.shape
    assert list(loaded.dataframe.columns) == list(basic_dataframe.columns)
    assert "Warszawa" in loaded.dataframe["city"].values


def test_csv_export_semicolon(
    basic_dataframe: pd.DataFrame, tmp_path: Path
) -> None:
    """Eksport obsługuje średnik jako separator."""
    destination = CsvExporter().export(
        basic_dataframe, tmp_path / "dane.csv", separator=";"
    )
    first_line = destination.read_text(encoding="utf-8").splitlines()[0]
    assert ";" in first_line
    loaded = CsvLoader().load(destination)
    assert loaded.separator == ";"
    assert loaded.dataframe.shape == basic_dataframe.shape


def test_csv_export_adds_suffix(
    basic_dataframe: pd.DataFrame, tmp_path: Path
) -> None:
    """Brak rozszerzenia jest uzupełniany przez ``.csv``."""
    destination = CsvExporter().export(basic_dataframe, tmp_path / "wynik")
    assert destination.suffix == ".csv"


def test_csv_export_creates_directories(
    basic_dataframe: pd.DataFrame, tmp_path: Path
) -> None:
    """Katalogi docelowe są tworzone automatycznie."""
    destination = CsvExporter().export(
        basic_dataframe, tmp_path / "a" / "b" / "dane.csv"
    )
    assert destination.exists()


def test_csv_export_rejects_empty_dataframe(tmp_path: Path) -> None:
    """Pusty zbiór nie może zostać wyeksportowany."""
    with pytest.raises(DataValidationError, match="pustego"):
        CsvExporter().export(pd.DataFrame(), tmp_path / "puste.csv")


def test_csv_export_rejects_invalid_separator(
    basic_dataframe: pd.DataFrame, tmp_path: Path
) -> None:
    """Nieobsługiwany separator jest błędem."""
    with pytest.raises(DataValidationError, match="separator"):
        CsvExporter().export(basic_dataframe, tmp_path / "dane.csv", separator=":")


def test_chart_export_png_svg_pdf(
    basic_dataframe: pd.DataFrame, tmp_path: Path
) -> None:
    """Wykres można zapisać w każdym z trzech formatów."""
    figure = ChartFactory().create(
        basic_dataframe, ChartSpec(ChartType.HISTOGRAM, x="age", bins=10)
    )
    exporter = ChartExporter()
    for suffix in (".png", ".svg", ".pdf"):
        destination = exporter.export(figure, tmp_path / f"wykres{suffix}")
        assert destination.exists()
        assert destination.stat().st_size > 0


def test_chart_export_default_png(
    basic_dataframe: pd.DataFrame, tmp_path: Path
) -> None:
    """Brak rozszerzenia oznacza format PNG."""
    figure = ChartFactory().create(
        basic_dataframe, ChartSpec(ChartType.HISTOGRAM, x="age", bins=10)
    )
    destination = ChartExporter().export(figure, tmp_path / "wykres")
    assert destination.suffix == ".png"


def test_chart_export_rejects_bad_format(
    basic_dataframe: pd.DataFrame, tmp_path: Path
) -> None:
    """Nieobsługiwane rozszerzenie jest błędem."""
    figure = ChartFactory().create(
        basic_dataframe, ChartSpec(ChartType.HISTOGRAM, x="age", bins=10)
    )
    with pytest.raises(DataValidationError, match="PNG"):
        ChartExporter().export(figure, tmp_path / "wykres.txt")


def test_chart_export_requires_figure(tmp_path: Path) -> None:
    """Brak figury uniemożliwia eksport."""
    with pytest.raises(DataValidationError, match="Brak wykresu"):
        ChartExporter().export(None, tmp_path / "wykres.png")  # type: ignore[arg-type]


def test_report_audit_json(logger: AuditLogger, tmp_path: Path) -> None:
    """Raport audytu JSON zawiera wpisy i polskie opisy."""
    destination = ReportExporter().export_audit(logger, tmp_path / "audyt.json")
    payload = json.loads(destination.read_text(encoding="utf-8"))
    assert payload["entry_count"] == 2
    assert payload["entries"][0]["operation"] == "fill_missing_values"
    assert "medianą" in payload["entries"][0]["description"]


def test_report_audit_csv(logger: AuditLogger, tmp_path: Path) -> None:
    """Raport audytu CSV ma nagłówki i dwa wiersze."""
    destination = ReportExporter().export_audit(logger, tmp_path / "audyt.csv")
    lines = destination.read_text(encoding="utf-8-sig").splitlines()
    assert len(lines) == 3
    assert lines[0].startswith("operation,timestamp")


def test_report_audit_default_format(logger: AuditLogger, tmp_path: Path) -> None:
    """Brak rozszerzenia oznacza raport JSON."""
    destination = ReportExporter().export_audit(logger, tmp_path / "raport")
    assert destination.suffix == ".json"


def test_report_profile(
    basic_dataframe: pd.DataFrame, tmp_path: Path
) -> None:
    """Raport profilu zawiera najważniejsze statystyki po polsku."""
    profile = DatasetProfiler().profile(basic_dataframe)
    destination = ReportExporter().export_profile_report(
        profile, tmp_path / "profil.txt", dataset_name="sample_basic.csv"
    )
    text = destination.read_text(encoding="utf-8")
    assert "RAPORT PROFILU DANYCH" in text
    assert "sample_basic.csv" in text
    assert "Ocena jakości:" in text
    assert "PROFIL KOLUMN" in text
    assert "age" in text
