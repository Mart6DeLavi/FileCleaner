"""Testy wczytywania plików CSV."""

from __future__ import annotations

from pathlib import Path

import pytest

from data_quality_studio.core.data_loader import CsvLoader, load_csv
from data_quality_studio.utils.exceptions import (
    DataLoadError,
    EmptyDatasetError,
    MissingFileError,
)


def test_load_basic_file(basic_path: Path) -> None:
    loaded = CsvLoader().load(basic_path)
    assert loaded.dataframe.shape == (20, 6)
    assert loaded.separator == ","
    assert loaded.encoding is not None
    assert loaded.metadata.rows == 20
    assert loaded.metadata.columns == 6
    assert loaded.metadata.file_name == "sample_basic.csv"
    assert list(loaded.dataframe.columns) == [
        "id",
        "age",
        "income",
        "score",
        "city",
        "department",
    ]


def test_detects_semicolon_separator(missing_path: Path) -> None:
    loaded = CsvLoader().load(missing_path)
    assert loaded.separator == ";"
    assert loaded.dataframe.shape == (12, 5)
    assert loaded.dataframe["city"].isna().sum() == 2


def test_manual_separator_is_respected(missing_path: Path) -> None:
    loaded = CsvLoader().load(missing_path, separator=";")
    assert loaded.separator == ";"
    assert loaded.dataframe.shape == (12, 5)


def test_detect_separator_method() -> None:
    loader = CsvLoader()
    assert loader.detect_separator("a,b,c\n1,2,3\n") == ","
    assert loader.detect_separator("a;b;c\n1;2;3\n") == ";"
    assert loader.detect_separator("a\tb\tc\n1\t2\t3\n") == "\t"


def test_bom_is_removed(tmp_path: Path) -> None:
    path = tmp_path / "bom.csv"
    path.write_text("a,b\n1,2\n3,4\n", encoding="utf-8-sig")
    loaded = CsvLoader().load(path)
    assert list(loaded.dataframe.columns) == ["a", "b"]
    assert loaded.dataframe.shape == (2, 2)


def test_cp1250_encoding_and_polish_characters(tmp_path: Path) -> None:
    path = tmp_path / "cp1250.csv"
    path.write_bytes("imię,miasto\nŻółć,Kraków\n".encode("cp1250"))
    loaded = CsvLoader().load(path)
    assert loaded.dataframe.iloc[0, 0] == "Żółć"
    assert loaded.encoding in {"cp1250", "iso-8859-2", "latin-1"}


def test_explicit_wrong_encoding_raises(tmp_path: Path) -> None:
    path = tmp_path / "cp1250.csv"
    path.write_text("a,b\nżółć,2\n", encoding="cp1250")
    with pytest.raises(DataLoadError):
        CsvLoader().load(path, encoding="utf-8-sig")


def test_missing_file_raises(missing_path: Path) -> None:
    with pytest.raises(MissingFileError):
        CsvLoader().load(missing_path.parent / "nie_istnieje.csv")


def test_empty_file_raises(tmp_path: Path) -> None:
    path = tmp_path / "pusty.csv"
    path.write_text("", encoding="utf-8")
    with pytest.raises(DataLoadError):
        CsvLoader().load(path)


def test_header_only_file_raises(tmp_path: Path) -> None:
    path = tmp_path / "tylko_naglowek.csv"
    path.write_text("a,b\n", encoding="utf-8")
    with pytest.raises(EmptyDatasetError):
        CsvLoader().load(path)


def test_duplicate_columns_are_normalized(tmp_path: Path) -> None:
    path = tmp_path / "duplikaty.csv"
    path.write_text("a,a,b\n1,2,3\n4,5,6\n", encoding="utf-8")
    loaded = CsvLoader().load(path)
    assert len(set(loaded.dataframe.columns)) == len(loaded.dataframe.columns)
    assert loaded.dataframe.shape == (2, 3)


def test_module_level_load_csv(basic_path: Path) -> None:
    loaded = load_csv(basic_path)
    assert loaded.dataframe.shape == (20, 6)
