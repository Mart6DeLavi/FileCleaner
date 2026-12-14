"""Launcher aplikacji Data Quality & Visualization Studio."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from data_quality_studio.app import run  # noqa: E402  (ścieżka ustawiana powyżej)


def main() -> None:
    """Uruchamia aplikację desktopową."""
    run()


if __name__ == "__main__":
    main()
