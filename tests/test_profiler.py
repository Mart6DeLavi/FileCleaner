"""Testy profilowania danych."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from data_quality_studio.core.data_loader import CsvLoader
from data_quality_studio.core.profiler import DatasetProfiler
from data_quality_studio.utils.exceptions import DataValidationError


def test_basic_file_profile(basic_path: Path) -> None:
    dataframe = CsvLoader().load(basic_path).dataframe
    profile = DatasetProfiler().profile(dataframe)
    assert profile.rows == 20
    assert profile.columns == 6
    assert profile.total_cells == 120
    assert profile.total_missing == 0
    assert profile.missing_pct == 0.0
    assert profile.duplicate_rows == 0
    assert profile.outlier_count == 0
    assert profile.quality_score == 100.0
    assert profile.quality_label == "Bardzo dobra"


def test_numeric_column_statistics(basic_dataframe: pd.DataFrame) -> None:
    profile = DatasetProfiler().profile(basic_dataframe)
    age = next(item for item in profile.column_profiles if item.name == "age")
    series = basic_dataframe["age"]
    assert age.kind == "numeryczna"
    assert age.non_null == 20
    assert age.missing == 0
    assert age.unique == series.nunique()
    assert age.mean == pytest.approx(series.mean())
    assert age.median == pytest.approx(series.median())
    assert age.std == pytest.approx(series.std())
    assert age.minimum == series.min()
    assert age.maximum == series.max()
    assert age.q25 == pytest.approx(series.quantile(0.25))
    assert age.q50 == pytest.approx(series.quantile(0.50))
    assert age.q75 == pytest.approx(series.quantile(0.75))


def test_missing_values_profile(missing_dataframe: pd.DataFrame) -> None:
    profile = DatasetProfiler().profile(missing_dataframe)
    assert profile.rows == 12
    assert profile.columns == 5
    assert profile.total_cells == 60
    assert profile.total_missing == 9
    assert profile.missing_pct == pytest.approx(15.0)
    assert profile.duplicate_rows == 0
    assert profile.quality_score < 100
    assert profile.quality_label == "Bardzo dobra"


def test_categorical_mode(missing_dataframe: pd.DataFrame) -> None:
    profile = DatasetProfiler().profile(missing_dataframe)
    city = next(item for item in profile.column_profiles if item.name == "city")
    assert city.kind == "kategoryczna"
    assert city.mode == "Warszawa"
    assert city.mode_frequency == 5
    assert city.mode_pct == pytest.approx(50.0)


def test_quality_issues_profile(quality_dataframe: pd.DataFrame) -> None:
    profile = DatasetProfiler().profile(quality_dataframe)
    assert profile.rows == 15
    assert profile.columns == 5
    assert profile.total_missing == 2
    assert profile.duplicate_rows == 2
    assert profile.duplicate_pct == pytest.approx(13.33, rel=0.01)
    assert profile.outlier_count == 4
    assert profile.outlier_details == {"income": 2, "score": 2}
    assert profile.quality_score == pytest.approx(93.38, rel=0.01)
    assert profile.quality_label == "Bardzo dobra"


def test_profile_frame_has_polish_columns(quality_dataframe: pd.DataFrame) -> None:
    frame = DatasetProfiler().profile(quality_dataframe).profile_frame()
    assert isinstance(frame, pd.DataFrame)
    assert len(frame) == 5
    expected = {
        "Kolumna",
        "Typ",
        "Rodzaj",
        "Kompletne",
        "Brakujące",
        "Braki (%)",
        "Unikalne",
        "Średnia",
        "Mediana",
        "Odch. std.",
        "Min",
        "Max",
        "Q25",
        "Q50",
        "Q75",
        "Dominanta",
        "Częstość",
    }
    assert expected.issubset(set(frame.columns))


def test_quality_labels() -> None:
    assert DatasetProfiler.quality_label(100) == "Bardzo dobra"
    assert DatasetProfiler.quality_label(90) == "Bardzo dobra"
    assert DatasetProfiler.quality_label(89.9) == "Dobra"
    assert DatasetProfiler.quality_label(75) == "Dobra"
    assert DatasetProfiler.quality_label(60) == "Przeciętna"
    assert DatasetProfiler.quality_label(40) == "Słaba"
    assert DatasetProfiler.quality_label(10) == "Krytyczna"


def test_detect_issues_lists_problems(quality_dataframe: pd.DataFrame) -> None:
    issues = DatasetProfiler().detect_issues(quality_dataframe)
    joined = " ".join(issues)
    assert any("braków" in issue for issue in issues)
    assert "duplikat" in joined
    assert "odstających" in joined


def test_detect_issues_clean_dataset(basic_dataframe: pd.DataFrame) -> None:
    issues = DatasetProfiler().detect_issues(basic_dataframe)
    assert issues == ["Nie wykryto istotnych problemów jakościowych."]


def test_empty_dataframe_returns_empty_profile() -> None:
    """Pusty zbiór daje neutralny profil zamiast przerywać pracę aplikacji."""
    profile = DatasetProfiler().profile(pd.DataFrame())
    assert profile.rows == 0
    assert profile.columns == 0
    assert profile.quality_score == 100.0
