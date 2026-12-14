"""Testy reguł jakości: walidacja zakresu i duplikaty."""

from __future__ import annotations

import pandas as pd
import pytest

from data_quality_studio.core.quality_rules import (
    DuplicateDetector,
    RangeRule,
    RangeValidator,
)
from data_quality_studio.utils.exceptions import DataValidationError


def test_range_validation_basic(quality_dataframe: pd.DataFrame) -> None:
    """Walidacja zakresu 0–100 poprawnie klasyfikuje wartości."""
    result = RangeValidator().validate(quality_dataframe, "score", 0, 100)
    assert result.total_rows == 15
    assert result.valid_count == 13
    assert result.invalid_count == 2
    assert result.below_count == 1
    assert result.above_count == 1
    assert result.missing_count == 0
    assert sorted(result.invalid_values) == [-10.0, 120.0]
    assert not result.all_valid


def test_range_validation_missing_values_counted_separately() -> None:
    """Braki nie są klasyfikowane jako wartości niepoprawne."""
    dataframe = pd.DataFrame({"value": [1.0, None, 5.0]})
    result = RangeValidator().validate(dataframe, "value", 0, 10)
    assert result.valid_count == 2
    assert result.invalid_count == 0
    assert result.missing_count == 1
    assert result.all_valid


def test_range_validation_all_valid(quality_dataframe: pd.DataFrame) -> None:
    """Zakres obejmujący wszystkie wartości daje pełną poprawność."""
    result = RangeValidator().validate(quality_dataframe, "score", -100, 200)
    assert result.valid_count == 15
    assert result.invalid_count == 0
    assert result.all_valid


def test_range_validation_rejects_reversed_bounds(quality_dataframe: pd.DataFrame) -> None:
    """Minimum większe od maksimum jest błędem."""
    with pytest.raises(DataValidationError, match="nie może być większa"):
        RangeValidator().validate(quality_dataframe, "score", 100, 0)


def test_range_validation_rejects_text_column(quality_dataframe: pd.DataFrame) -> None:
    """Walidacja zakresu wymaga kolumny numerycznej."""
    with pytest.raises(DataValidationError, match="numeryczna"):
        RangeValidator().validate(quality_dataframe, "city", 0, 10)


def test_range_validation_rejects_unknown_column(quality_dataframe: pd.DataFrame) -> None:
    """Nieistniejąca kolumna jest błędem."""
    with pytest.raises(DataValidationError):
        RangeValidator().validate(quality_dataframe, "missing", 0, 10)


def test_range_invalid_and_valid_rows(quality_dataframe: pd.DataFrame) -> None:
    """Wiersze niepoprawne i poprawne są rozdzielane bez modyfikacji danych."""
    validator = RangeValidator()
    result = validator.validate(quality_dataframe, "score", 0, 100)
    invalid = validator.invalid_rows(quality_dataframe, result)
    valid = validator.valid_rows(quality_dataframe, result)
    assert len(invalid) == 2
    assert len(valid) == 13
    assert sorted(invalid["score"]) == [-10, 120]
    assert quality_dataframe.loc[5, "score"] == 120  # oryginał bez zmian


def test_range_result_summary_and_dict(quality_dataframe: pd.DataFrame) -> None:
    """Wynik udostępnia polskie podsumowanie i słownik."""
    result = RangeValidator().validate(quality_dataframe, "score", 0, 100)
    assert "13 poprawnych" in result.summary()
    payload = result.as_dict()
    assert payload["invalid_count"] == 2
    assert payload["below_count"] == 1


def test_range_rule_to_dict() -> None:
    """Reguła zakresu serializuje się do słownika."""
    rule = RangeRule(column="score", minimum=0, maximum=100)
    assert rule.to_dict() == {"column": "score", "minimum": 0, "maximum": 100}


def test_duplicate_count(quality_dataframe: pd.DataFrame) -> None:
    """Zbiór problemowy zawiera dwa pełne duplikaty."""
    assert DuplicateDetector.count(quality_dataframe) == 2
    assert len(DuplicateDetector.find_duplicates(quality_dataframe)) == 2
    assert len(DuplicateDetector.find_all_occurrences(quality_dataframe)) == 4


def test_duplicate_subset() -> None:
    """Duplikaty można liczyć po wybranych kolumnach."""
    dataframe = pd.DataFrame({"id": [1, 1, 2], "value": [10, 20, 30]})
    assert DuplicateDetector.count(dataframe, subset=["id"]) == 1
    assert DuplicateDetector.count(dataframe) == 0


def test_duplicate_unknown_subset_column(quality_dataframe: pd.DataFrame) -> None:
    """Nieistniejąca kolumna klucza jest błędem."""
    with pytest.raises(DataValidationError):
        DuplicateDetector.count(quality_dataframe, subset=["brak"])


def test_duplicate_subset_must_be_list(quality_dataframe: pd.DataFrame) -> None:
    """Klucz duplikatów musi być listą, a nie tekstem."""
    with pytest.raises(DataValidationError, match="listą"):
        DuplicateDetector.count(quality_dataframe, subset="city")
