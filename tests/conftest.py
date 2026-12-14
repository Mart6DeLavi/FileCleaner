"""Wspólne fixture'y testów."""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

import pandas as pd
import pytest

from data_quality_studio.core.data_loader import CsvLoader
from data_quality_studio.core.session import DataSession

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_DATA = PROJECT_ROOT / "test_data"


@pytest.fixture(scope="session")
def project_root() -> Path:
    """Katalog główny projektu."""
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def test_data_dir() -> Path:
    """Katalog z przykładowymi zbiorami CSV."""
    return TEST_DATA


@pytest.fixture()
def basic_path(test_data_dir: Path) -> Path:
    """Ścieżka do zbioru bez problemów jakościowych."""
    return test_data_dir / "sample_basic.csv"


@pytest.fixture()
def missing_path(test_data_dir: Path) -> Path:
    """Ścieżka do zbioru z brakującymi wartościami."""
    return test_data_dir / "sample_missing_values.csv"


@pytest.fixture()
def quality_path(test_data_dir: Path) -> Path:
    """Ścieżka do zbioru z wieloma problemami jakościowymi."""
    return test_data_dir / "sample_quality_issues.csv"


@pytest.fixture()
def basic_dataframe(basic_path: Path) -> pd.DataFrame:
    """Kopia danych podstawowych."""
    return CsvLoader().load(basic_path).dataframe


@pytest.fixture()
def missing_dataframe(missing_path: Path) -> pd.DataFrame:
    """Kopia danych z brakami."""
    return CsvLoader().load(missing_path).dataframe


@pytest.fixture()
def quality_dataframe(quality_path: Path) -> pd.DataFrame:
    """Kopia danych z problemami jakościowymi."""
    return CsvLoader().load(quality_path).dataframe


@pytest.fixture()
def basic_session(basic_dataframe: pd.DataFrame) -> DataSession:
    """Sesja danych bez problemów."""
    return DataSession(basic_dataframe)


@pytest.fixture()
def gui_app() -> Iterator[object]:
    """Okno aplikacji bez wczytanego zbioru (pomijane bez środowiska Tk)."""
    try:
        import customtkinter  # noqa: F401
        from data_quality_studio.app import create_app
    except Exception as error:  # pragma: no cover - zależy od środowiska
        pytest.skip(f"Brak środowiska GUI: {error}")
    try:
        application = create_app()
        application.update_idletasks()
    except Exception as error:  # pragma: no cover - zależy od środowiska
        pytest.skip(f"Nie można utworzyć okna Tk: {error}")
    try:
        yield application
    finally:
        try:
            application.destroy()
        except Exception:  # pragma: no cover - okno mogło zostać zamknięte
            pass


@pytest.fixture()
def gui_app_with_data(basic_path: Path) -> Iterator[object]:
    """Okno aplikacji z wczytanym zbiorem podstawowym."""
    try:
        from data_quality_studio.app import create_app
        from data_quality_studio.core.data_loader import CsvLoader
        from data_quality_studio.core.session import DataSession
    except Exception as error:  # pragma: no cover
        pytest.skip(f"Brak środowiska GUI: {error}")
    loaded = CsvLoader().load(basic_path)
    try:
        application = create_app(DataSession(loaded.dataframe, loaded.metadata))
        application.update_idletasks()
    except Exception as error:  # pragma: no cover
        pytest.skip(f"Nie można utworzyć okna Tk: {error}")
    try:
        yield application
    finally:
        try:
            application.destroy()
        except Exception:  # pragma: no cover
            pass
