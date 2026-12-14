"""Punkt wejścia aplikacji: konfiguracja i uruchomienie okna."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from .core.session import DataSession
from .gui.main_window import MainWindow


def configure_logging(level: int = logging.INFO) -> None:
    """Konfiguruje podstawowe logowanie do konsoli."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )


def create_app(session: Optional[DataSession] = None) -> MainWindow:
    """Tworzy okno aplikacji (przydatne w testach i przy starcie)."""
    return MainWindow(session=session)


def run() -> None:
    """Uruchamia pętlę zdarzeń aplikacji."""
    configure_logging()
    app = create_app()
    app.mainloop()


def open_dataset(path: str | Path) -> MainWindow:
    """Tworzy aplikację z wczytanym zbiorem danych (użycie programistyczne)."""
    from .core.data_loader import CsvLoader

    loaded = CsvLoader().load(path)
    return create_app(DataSession(loaded.dataframe, loaded.metadata))


__all__ = ["configure_logging", "create_app", "open_dataset", "run"]
