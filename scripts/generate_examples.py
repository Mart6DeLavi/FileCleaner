"""Generuje przykładowe pliki wynikowe do katalogu ``outputs``.

Skrypt odtwarza typowy scenariusz pracy z aplikacją: wczytuje zbiór z
problemami jakościowymi, wykonuje serię operacji czyszczenia, zapisuje
dziennik audytu oraz kilka przykładowych wykresów.

Uruchomienie::

    PYTHONPATH=src python3 scripts/generate_examples.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from data_quality_studio.config import OUTPUTS_DIR, TEST_DATA_DIR  # noqa: E402
from data_quality_studio.core.cleaner import DataCleaner  # noqa: E402
from data_quality_studio.core.data_loader import CsvLoader  # noqa: E402
from data_quality_studio.core.profiler import DatasetProfiler  # noqa: E402
from data_quality_studio.core.session import DataSession  # noqa: E402
from data_quality_studio.exporters.chart_exporter import ChartExporter  # noqa: E402
from data_quality_studio.exporters.csv_exporter import CsvExporter  # noqa: E402
from data_quality_studio.exporters.report_exporter import ReportExporter  # noqa: E402
from data_quality_studio.visualization.chart_factory import ChartFactory  # noqa: E402
from data_quality_studio.visualization.chart_validator import (  # noqa: E402
    ChartSpec,
    ChartType,
)


def main() -> None:
    """Tworzy przykładowe artefakty."""
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    loaded = CsvLoader().load(TEST_DATA_DIR / "sample_quality_issues.csv")
    session = DataSession(loaded.dataframe, loaded.metadata)
    cleaner = DataCleaner()

    steps = [
        lambda frame: cleaner.fill_missing(frame, "income", "median"),
        lambda frame: cleaner.fill_missing(frame, "city", "mode"),
        lambda frame: cleaner.convert_to_numeric(frame, "age", "to_nan"),
        lambda frame: cleaner.fill_missing(frame, "age", "median"),
        lambda frame: cleaner.remove_duplicates(frame),
        lambda frame: cleaner.handle_outliers(frame, "income", "clip"),
        lambda frame: cleaner.handle_outliers(frame, "score", "clip"),
    ]
    for step in steps:
        session.apply(step(session.dataframe))

    cleaned = CsvExporter().export(
        session.working,
        OUTPUTS_DIR / "example_cleaned.csv",
        separator=",",
        encoding="utf-8",
    )
    print(f"Zapisano dane: {cleaned}")

    reports = ReportExporter()
    audit_json = reports.export_audit(
        session.audit, OUTPUTS_DIR / "example_audit_report.json"
    )
    audit_csv = reports.export_audit(
        session.audit, OUTPUTS_DIR / "example_audit_report.csv"
    )
    print(f"Zapisano audyt JSON: {audit_json}")
    print(f"Zapisano audyt CSV: {audit_csv}")

    profile = DatasetProfiler().profile(session.working)
    profile_report = reports.export_profile_report(
        profile,
        OUTPUTS_DIR / "example_profile_report.txt",
        dataset_name=loaded.metadata.file_name,
    )
    print(f"Zapisano raport profilu: {profile_report}")

    factory = ChartFactory()
    chart_exporter = ChartExporter()
    charts = [
        (
            ChartSpec(
                ChartType.HISTOGRAM,
                x="age",
                bins=12,
                title="Rozkład wieku po czyszczeniu",
            ),
            "example_histogram_age.png",
        ),
        (
            ChartSpec(
                ChartType.SCATTER,
                x="age",
                y="income",
                hue="city",
                title="Wiek a dochód",
            ),
            "example_scatter_age_income.svg",
        ),
        (
            ChartSpec(ChartType.CORRELATION),
            "example_correlation_heatmap.pdf",
        ),
        (
            ChartSpec(ChartType.BAR, x="city", top_n=8),
            "example_bar_city.png",
        ),
    ]
    for spec, file_name in charts:
        figure = factory.create(session.working, spec)
        destination = chart_exporter.export(figure, OUTPUTS_DIR / file_name)
        print(f"Zapisano wykres: {destination}")

    print(
        f"Gotowe: {session.rows} wierszy × {session.columns} kolumn, "
        f"ocena jakości {profile.quality_score:.2f}/100 ({profile.quality_label})."
    )


if __name__ == "__main__":
    main()
