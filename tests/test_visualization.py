"""Testy walidacji, korelacji i fabryki wykresów."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import pandas as pd
import pytest
from matplotlib.figure import Figure

from data_quality_studio.utils.exceptions import (
    DataValidationError,
    VisualizationError,
)
from data_quality_studio.visualization.chart_factory import ChartFactory
from data_quality_studio.visualization.chart_validator import (
    ChartSpec,
    ChartType,
    ChartValidator,
    categorical_columns,
    numeric_columns,
)
from data_quality_studio.visualization.correlation import (
    CORRELATION_NOTE,
    CorrelationAnalyzer,
)


def test_chart_type_labels() -> None:
    """Każdy typ wykresu ma polską etykietę."""
    assert ChartType.HISTOGRAM.label == "Histogram"
    assert ChartType.SCATTER.label == "Wykres punktowy"
    assert ChartType.BOX.label == "Wykres pudełkowy"
    assert ChartType.BAR.label == "Wykres słupkowy"
    assert ChartType.CORRELATION.label == "Macierz korelacji"


def test_chart_spec_defaults() -> None:
    """Konfiguracja wykresu buduje domyślne tytuły i etykiety."""
    spec = ChartSpec(ChartType.HISTOGRAM, x="age")
    assert spec.resolved_title() == "Rozkład wartości: age"
    assert spec.resolved_x_label() == "age"
    assert spec.resolved_y_label() == "Liczba obserwacji"
    assert spec.to_dict()["chart_type"] == "histogram"

    scatter = ChartSpec(ChartType.SCATTER, x="age", y="income")
    assert scatter.resolved_title() == "Zależność: income od age"
    assert scatter.resolved_y_label() == "income"


def test_column_classification(basic_dataframe: pd.DataFrame) -> None:
    """Kolumny są poprawnie dzielone na numeryczne i kategoryczne."""
    numeric = numeric_columns(basic_dataframe)
    categorical = categorical_columns(basic_dataframe)
    assert {"age", "income", "score"} <= set(numeric)
    assert {"city", "department"} <= set(categorical)
    assert "city" not in numeric


def test_validator_histogram(basic_dataframe: pd.DataFrame) -> None:
    """Histogram wymaga kolumny numerycznej i poprawnych przedziałów."""
    validator = ChartValidator()
    spec = ChartSpec(ChartType.HISTOGRAM, x="age", bins=10)
    assert validator.validate(basic_dataframe, spec) is spec
    with pytest.raises(DataValidationError, match="przedziałów"):
        validator.validate(basic_dataframe, ChartSpec(ChartType.HISTOGRAM, x="age", bins=1))
    with pytest.raises(DataValidationError, match="numeryczna"):
        validator.validate(
            basic_dataframe, ChartSpec(ChartType.HISTOGRAM, x="city", bins=10)
        )


def test_validator_scatter(basic_dataframe: pd.DataFrame) -> None:
    """Wykres punktowy wymaga dwóch różnych kolumn numerycznych."""
    validator = ChartValidator()
    validator.validate(basic_dataframe, ChartSpec(ChartType.SCATTER, x="age", y="income"))
    with pytest.raises(DataValidationError, match="różne"):
        validator.validate(basic_dataframe, ChartSpec(ChartType.SCATTER, x="age", y="age"))
    with pytest.raises(DataValidationError):
        validator.validate(basic_dataframe, ChartSpec(ChartType.SCATTER, x="age"))


def test_validator_box_and_bar(basic_dataframe: pd.DataFrame) -> None:
    """Pudełkowy i słupkowy sprawdzają typy kolumn i agregację."""
    validator = ChartValidator()
    validator.validate(basic_dataframe, ChartSpec(ChartType.BOX, x="score", hue="city"))
    with pytest.raises(DataValidationError):
        validator.validate(basic_dataframe, ChartSpec(ChartType.BOX, x="score", hue="age"))

    validator.validate(basic_dataframe, ChartSpec(ChartType.BAR, x="city"))
    validator.validate(
        basic_dataframe, ChartSpec(ChartType.BAR, x="city", aggregation="mean", y="income")
    )
    with pytest.raises(DataValidationError):
        validator.validate(
            basic_dataframe, ChartSpec(ChartType.BAR, x="city", aggregation="mean")
        )
    with pytest.raises(DataValidationError):
        validator.validate(basic_dataframe, ChartSpec(ChartType.BAR, x="age"))


def test_validator_correlation_requires_two_numeric() -> None:
    """Macierz korelacji wymaga co najmniej dwóch kolumn numerycznych."""
    dataframe = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    with pytest.raises(DataValidationError, match="dwóch kolumn"):
        ChartValidator().validate(dataframe, ChartSpec(ChartType.CORRELATION))


def test_validator_empty_dataframe() -> None:
    """Pusty zbiór nie pozwala utworzyć wykresu."""
    with pytest.raises(DataValidationError, match="pusty"):
        ChartValidator().validate(
            pd.DataFrame(), ChartSpec(ChartType.HISTOGRAM, x="a")
        )


def test_correlation_matrix(basic_dataframe: pd.DataFrame) -> None:
    """Macierz korelacji jest kwadratowa, symetryczna i ma jedynki na przekątnej."""
    matrix = CorrelationAnalyzer().correlation_matrix(basic_dataframe)
    assert matrix.shape[0] == matrix.shape[1]
    assert matrix.shape[0] >= 2
    for column in matrix.columns:
        assert matrix.loc[column, column] == pytest.approx(1.0)
    assert (matrix.abs() <= 1.0 + 1e-9).all().all()


def test_correlation_requires_two_numeric_columns() -> None:
    """Zbyt mała liczba kolumn numerycznych jest błędem."""
    with pytest.raises(VisualizationError, match="dwóch kolumn"):
        CorrelationAnalyzer().correlation_matrix(
            pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
        )


def test_correlation_requires_complete_rows() -> None:
    """Potrzebne są co najmniej dwie kompletne obserwacje."""
    dataframe = pd.DataFrame({"a": [1.0, None, None], "b": [None, None, 3.0]})
    with pytest.raises(VisualizationError, match="kompletnych"):
        CorrelationAnalyzer().correlation_matrix(dataframe)


def test_strength_labels() -> None:
    """Opisy siły korelacji odpowiadają progom."""
    assert "bardzo silna dodatnia" in CorrelationAnalyzer.strength_label(0.9)
    assert "silna ujemna" in CorrelationAnalyzer.strength_label(-0.7)
    assert "umiarkowana" in CorrelationAnalyzer.strength_label(0.5)
    assert "słaba" in CorrelationAnalyzer.strength_label(-0.3)
    assert "brak istotnej" in CorrelationAnalyzer.strength_label(0.1)


def test_strong_pairs_and_describe() -> None:
    """Pary o wysokim |r| są wykrywane i opisywane po polsku."""
    dataframe = pd.DataFrame(
        {"x": [1, 2, 3, 4, 5], "y": [2, 4, 6, 8, 10], "z": [5, 3, 1, -1, -3]}
    )
    analyzer = CorrelationAnalyzer()
    pairs = analyzer.strong_pairs(dataframe, threshold=0.9)
    assert len(pairs) == 3
    assert pairs[0].coefficient == pytest.approx(1.0)
    assert "r =" in pairs[0].description
    assert CORRELATION_NOTE in analyzer.describe(dataframe)


def test_chart_factory_histogram(basic_dataframe: pd.DataFrame) -> None:
    """Fabryka tworzy figurę histogramu z osadzonymi elementami."""
    figure = ChartFactory().create(
        basic_dataframe, ChartSpec(ChartType.HISTOGRAM, x="age", bins=8)
    )
    assert isinstance(figure, Figure)
    assert figure.axes
    assert figure.axes[0].get_title() == "Rozkład wartości: age"
    description = ChartFactory().describe(
        basic_dataframe, ChartSpec(ChartType.HISTOGRAM, x="age", bins=8)
    )
    assert "średnia" in description


def test_chart_factory_all_types(basic_dataframe: pd.DataFrame) -> None:
    """Wszystkie typy wykresów generują niepuste figury."""
    specs = [
        ChartSpec(ChartType.SCATTER, x="age", y="income", hue="city"),
        ChartSpec(ChartType.BOX, x="score", hue="department"),
        ChartSpec(ChartType.BAR, x="city"),
        ChartSpec(ChartType.BAR, x="city", aggregation="mean", y="income"),
        ChartSpec(ChartType.CORRELATION),
    ]
    factory = ChartFactory()
    for spec in specs:
        figure = factory.create(basic_dataframe, spec)
        assert isinstance(figure, Figure)
        assert figure.axes


def test_chart_factory_correlation_note(basic_dataframe: pd.DataFrame) -> None:
    """Heatmapa korelacji zawiera ostrzeżenie o przyczynowości."""
    figure = ChartFactory().create(basic_dataframe, ChartSpec(ChartType.CORRELATION))
    texts = [text.get_text() for text in figure.texts]
    assert CORRELATION_NOTE in texts


def test_chart_factory_scatter_description(basic_dataframe: pd.DataFrame) -> None:
    """Interpretacja wykresu punktowego zawiera współczynnik i zastrzeżenie."""
    spec = ChartSpec(ChartType.SCATTER, x="age", y="income")
    description = ChartFactory().describe(basic_dataframe, spec)
    assert "r =" in description
    assert "Korelacja nie oznacza przyczynowości." in description


def test_chart_factory_empty_numeric_column() -> None:
    """Kolumna bez wartości numerycznych nie pozwala narysować histogramu."""
    dataframe = pd.DataFrame({"value": [None, None], "category": ["a", "b"]})
    dataframe["value"] = pd.to_numeric(dataframe["value"])
    with pytest.raises(VisualizationError):
        ChartFactory().create(dataframe, ChartSpec(ChartType.HISTOGRAM, x="value"))
