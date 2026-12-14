"""Testy detekcji i obsługi wartości odstających metodą IQR."""

from __future__ import annotations

import pandas as pd
import pytest

from data_quality_studio.core.outlier_detector import (
    IQRDetector,
    OutlierHandler,
)
from data_quality_studio.utils.exceptions import (
    DataValidationError,
    OutlierDetectionError,
)


def test_income_iqr_bounds(quality_dataframe: pd.DataFrame) -> None:
    """Granice IQR dla kolumny ``income`` są zgodne z oczekiwaniami."""
    result = IQRDetector().detect(quality_dataframe, "income")
    assert result.q1 == pytest.approx(5525.0)
    assert result.q3 == pytest.approx(8400.0)
    assert result.iqr == pytest.approx(2875.0)
    assert result.lower_bound == pytest.approx(1212.5)
    assert result.upper_bound == pytest.approx(12712.5)
    assert result.outlier_count == 2
    assert sorted(result.outlier_values) == [250000.0, 300000.0]
    assert result.total_values == 14  # 15 wierszy minus 1 brak
    assert not result.is_constant


def test_score_iqr_outliers(quality_dataframe: pd.DataFrame) -> None:
    """Wartości -10 i 120 są odstające w kolumnie ``score``."""
    result = IQRDetector().detect(quality_dataframe, "score")
    assert result.outlier_count == 2
    assert sorted(result.outlier_values) == [-10.0, 120.0]
    assert result.outlier_pct == pytest.approx(2 / 15 * 100)


def test_custom_factor(quality_dataframe: pd.DataFrame) -> None:
    """Większy współczynnik IQR zawęża zbiór outlierów."""
    result = IQRDetector().detect(quality_dataframe, "income", factor=200.0)
    assert result.factor == 200.0
    assert result.outlier_count == 0
    assert result.upper_bound == pytest.approx(8400.0 + 200.0 * 2875.0)


def test_constant_column_is_handled() -> None:
    """Kolumna stała nie ma outlierów mimo IQR = 0."""
    dataframe = pd.DataFrame({"value": [5, 5, 5, 5, 5]})
    result = IQRDetector().detect(dataframe, "value")
    assert result.is_constant
    assert result.iqr == 0
    assert result.outlier_count == 0
    assert "stała" in result.summary()


def test_empty_numeric_column_raises() -> None:
    """Kolumna bez wartości numerycznych jest błędem."""
    dataframe = pd.DataFrame({"value": [None, None]}, dtype="float64")
    with pytest.raises(OutlierDetectionError, match="wartości numerycznych"):
        IQRDetector().detect(dataframe, "value")


def test_text_column_raises(quality_dataframe: pd.DataFrame) -> None:
    """Kolumna tekstowa nie nadaje się do analizy IQR."""
    with pytest.raises(DataValidationError, match="numeryczna"):
        IQRDetector().detect(quality_dataframe, "city")


def test_invalid_factor_raises() -> None:
    """Współczynnik IQR musi być dodatni."""
    with pytest.raises(DataValidationError):
        IQRDetector(factor=0)
    with pytest.raises(DataValidationError):
        IQRDetector().detect(pd.DataFrame({"v": [1, 2, 3]}), "v", factor=-1)


def test_is_usable(quality_dataframe: pd.DataFrame, missing_dataframe: pd.DataFrame) -> None:
    """Kolumna numeryczna z odpowiednią liczbą wartości jest użyteczna."""
    assert IQRDetector.is_usable(quality_dataframe, "income")
    assert not IQRDetector.is_usable(quality_dataframe, "city")
    assert not IQRDetector.is_usable(missing_dataframe, "brak")


def test_result_as_dict_and_summary(quality_dataframe: pd.DataFrame) -> None:
    """Wynik udostępnia słownik i polskie podsumowanie."""
    result = IQRDetector().detect(quality_dataframe, "income")
    payload = result.as_dict()
    assert payload["outlier_count"] == 2
    assert payload["factor"] == 1.5
    assert "Q1=5525" in result.summary()


def test_mark_outliers(quality_dataframe: pd.DataFrame) -> None:
    """Oznaczanie dodaje kolumnę ``is_outlier``."""
    result = IQRDetector().detect(quality_dataframe, "income")
    marked = OutlierHandler.mark(quality_dataframe, result)
    assert "is_outlier" in marked.dataframe.columns
    assert int(marked.dataframe["is_outlier"].sum()) == 2
    assert marked.operation == "mark_outliers"
    assert marked.rows_after == 15


def test_remove_outliers(quality_dataframe: pd.DataFrame) -> None:
    """Usuwanie eliminuje wiersze z wartościami odstającymi."""
    result = IQRDetector().detect(quality_dataframe, "income")
    removed = OutlierHandler.remove(quality_dataframe, result)
    assert removed.rows_after == 13
    assert removed.affected_rows == 2
    assert removed.dataframe["income"].max() < 12712.5


def test_clip_outliers(quality_dataframe: pd.DataFrame) -> None:
    """Winsoryzacja przycina wartości do granic."""
    result = IQRDetector().detect(quality_dataframe, "income")
    clipped = OutlierHandler.clip(quality_dataframe, result)
    assert clipped.rows_after == 15
    assert clipped.dataframe["income"].max() == pytest.approx(result.upper_bound)
    assert clipped.operation == "clip_outliers"
