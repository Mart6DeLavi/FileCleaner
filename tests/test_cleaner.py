"""Testy operacji czyszczenia danych (:mod:`core.cleaner`)."""

from __future__ import annotations

import pandas as pd
import pytest

from data_quality_studio.core.cleaner import DataCleaner
from data_quality_studio.utils.exceptions import (
    CleaningError,
    DataValidationError,
)


@pytest.fixture()
def cleaner() -> DataCleaner:
    """Świeża instancja czyściciela danych."""
    return DataCleaner()


def test_remove_missing_rows(missing_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Usuwanie wierszy z brakami raportuje poprawną liczbę zmian."""
    result = cleaner.remove_missing_rows(missing_dataframe)
    assert result.rows_before == 12
    assert result.rows_after == 3
    assert result.affected_rows == 9
    assert result.affected_values == 9
    assert result.dataframe.isna().sum().sum() == 0
    assert result.operation == "remove_missing_rows"
    # Oryginał pozostaje nietknięty.
    assert missing_dataframe.isna().sum().sum() == 9


def test_remove_missing_rows_selected_column(
    missing_dataframe: pd.DataFrame, cleaner: DataCleaner
) -> None:
    """Ograniczenie do jednej kolumny usuwa tylko wiersze z jej brakami."""
    result = cleaner.remove_missing_rows(missing_dataframe, columns=["city"])
    assert result.rows_after == 10
    assert result.affected_rows == 2
    assert result.dataframe["city"].isna().sum() == 0
    # Braki w innych kolumnach pozostają.
    assert result.dataframe["age"].isna().sum() == 3


def test_remove_missing_columns(missing_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Próg braków usuwa kolumny o większym udziale braków."""
    result = cleaner.remove_missing_columns(missing_dataframe, threshold=0.20)
    assert set(result.affected_columns) == {"age", "income"}
    assert result.dataframe.shape == (12, 3)
    assert result.columns_removed == 2
    assert "age" not in result.dataframe.columns


def test_remove_missing_columns_refuses_all(cleaner: DataCleaner) -> None:
    """Nie można usunąć wszystkich kolumn zbioru."""
    dataframe = pd.DataFrame({"a": [1, None], "b": [None, 2]})
    with pytest.raises(CleaningError, match="wszystkie kolumny"):
        cleaner.remove_missing_columns(dataframe)


def test_remove_missing_columns_invalid_threshold(cleaner: DataCleaner) -> None:
    """Próg poza zakresem 0–1 jest odrzucany."""
    dataframe = pd.DataFrame({"a": [1, 2]})
    with pytest.raises(DataValidationError):
        cleaner.remove_missing_columns(dataframe, threshold=1.5)


def test_fill_missing_median(missing_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Wypełnianie medianą używa statystyki z niebrakujących wartości."""
    result = cleaner.fill_missing(missing_dataframe, "income", "median")
    assert result.affected_values == 3
    assert result.dataframe["income"].isna().sum() == 0
    assert result.dataframe["income"].iloc[2] == pytest.approx(6200.0)
    assert result.parameters["strategy"] == "median"


def test_fill_missing_mean(missing_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Wypełnianie średnią arytmetyczną jest poprawne."""
    result = cleaner.fill_missing(missing_dataframe, "age", "mean")
    assert result.dataframe["age"].isna().sum() == 0
    assert result.dataframe["age"].iloc[1] == pytest.approx(332 / 9)


def test_fill_missing_mode(missing_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Wypełnianie dominantą działa dla kolumn tekstowych."""
    result = cleaner.fill_missing(missing_dataframe, "city", "mode")
    assert result.dataframe["city"].isna().sum() == 0
    assert set(result.dataframe["city"].iloc[[3, 7]]) == {"Warszawa"}


def test_fill_missing_mean_rejects_text(cleaner: DataCleaner) -> None:
    """Średnia i mediana wymagają kolumny numerycznej."""
    dataframe = pd.DataFrame({"city": ["A", None, "B"]})
    with pytest.raises(CleaningError, match="numerycznej"):
        cleaner.fill_missing(dataframe, "city", "mean")


def test_fill_missing_constant_numeric(cleaner: DataCleaner) -> None:
    """Stała dla kolumny numerycznej akceptuje przecinek dziesiętny."""
    dataframe = pd.DataFrame({"value": [1.0, None, 3.0]})
    result = cleaner.fill_missing_constant(dataframe, "value", "2,5")
    assert result.dataframe["value"].iloc[1] == pytest.approx(2.5)
    assert result.affected_values == 1


def test_fill_missing_constant_requires_value(cleaner: DataCleaner) -> None:
    """Pusta wartość stała jest błędem."""
    dataframe = pd.DataFrame({"value": [1.0, None]})
    with pytest.raises(CleaningError, match="stałą"):
        cleaner.fill_missing(dataframe, "value", "constant", constant="")


def test_fill_missing_no_missing_values(cleaner: DataCleaner) -> None:
    """Brak braków to operacja bez zmian (nie błąd)."""
    dataframe = pd.DataFrame({"value": [1.0, 2.0]})
    result = cleaner.fill_missing(dataframe, "value", "mean")
    assert result.affected_values == 0
    assert result.rows_after == 2
    assert "nie zawiera braków" in result.description


def test_fill_missing_unknown_strategy(cleaner: DataCleaner) -> None:
    """Nieznana strategia jest odrzucana."""
    dataframe = pd.DataFrame({"value": [1.0, None]})
    with pytest.raises(CleaningError, match="strategia"):
        cleaner.fill_missing(dataframe, "value", "unknown")


def test_remove_duplicates(quality_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Usuwanie duplikatów zostawia pierwsze wystąpienie."""
    result = cleaner.remove_duplicates(quality_dataframe)
    assert result.rows_before == 15
    assert result.rows_after == 13
    assert result.affected_rows == 2
    assert result.dataframe.duplicated().sum() == 0


def test_remove_duplicates_subset(cleaner: DataCleaner) -> None:
    """Duplikaty można wykrywać po wybranym kluczu."""
    dataframe = pd.DataFrame({"id": [1, 1, 2], "value": [10, 20, 30]})
    result = cleaner.remove_duplicates(dataframe, subset=["id"])
    assert result.rows_after == 2
    assert result.affected_rows == 1


def test_remove_duplicates_missing_subset_column(cleaner: DataCleaner) -> None:
    """Nieistniejąca kolumna klucza jest błędem."""
    dataframe = pd.DataFrame({"id": [1, 2]})
    with pytest.raises(DataValidationError):
        cleaner.remove_duplicates(dataframe, subset=["brak"])


def test_convert_to_numeric_to_nan(quality_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Niepoprawne wartości są zamieniane na braki."""
    result = cleaner.convert_to_numeric(quality_dataframe, "age", "to_nan")
    assert result.affected_values == 2
    assert pd.api.types.is_numeric_dtype(result.dataframe["age"])
    assert result.dataframe["age"].isna().sum() == 2
    assert result.operation == "convert_invalid_values"


def test_convert_to_numeric_keep(quality_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Polityka ``keep`` pozostawia niepoprawne teksty w kolumnie."""
    result = cleaner.convert_to_numeric(quality_dataframe, "age", "keep")
    assert result.affected_values == 2
    assert set(result.dataframe["age"].dropna().astype(str)) >= {"dwadzieścia", "brak"}


def test_convert_to_numeric_already_numeric(cleaner: DataCleaner) -> None:
    """Kolumna numeryczna nie wymaga konwersji."""
    dataframe = pd.DataFrame({"value": [1, 2, 3]})
    result = cleaner.convert_to_numeric(dataframe, "value")
    assert result.affected_values == 0
    assert "już zawiera" in result.description


def test_convert_to_numeric_invalid_policy(cleaner: DataCleaner) -> None:
    """Nieznana polityka konwersji jest błędem."""
    dataframe = pd.DataFrame({"value": ["1", "x"]})
    with pytest.raises(CleaningError, match="polityka"):
        cleaner.convert_to_numeric(dataframe, "value", "ignore")


def test_handle_outliers_mark(quality_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Akcja ``mark`` dodaje kolumnę logiczną."""
    result = cleaner.handle_outliers(quality_dataframe, "income", "mark")
    assert "is_outlier" in result.dataframe.columns
    assert int(result.dataframe["is_outlier"].sum()) == 2
    assert result.operation == "mark_outliers"
    assert result.rows_after == 15


def test_handle_outliers_remove(quality_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Akcja ``remove`` usuwa wiersze z outlierami."""
    result = cleaner.handle_outliers(quality_dataframe, "income", "remove")
    assert result.rows_after == 13
    assert result.affected_rows == 2
    assert result.dataframe["income"].max() < 12712.5


def test_handle_outliers_clip(quality_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Akcja ``clip`` przycina wartości do granic IQR."""
    result = cleaner.handle_outliers(quality_dataframe, "income", "clip")
    assert result.rows_after == 15
    assert result.dataframe["income"].max() == pytest.approx(12712.5)
    assert result.dataframe["income"].min() >= 1212.5


def test_handle_outliers_invalid_action(quality_dataframe: pd.DataFrame, cleaner: DataCleaner) -> None:
    """Nieznana akcja obsługi outlierów jest odrzucana."""
    with pytest.raises(CleaningError, match="akcja"):
        cleaner.handle_outliers(quality_dataframe, "income", "delete")
