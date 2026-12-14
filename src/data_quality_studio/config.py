"""Konfiguracja globalna aplikacji.

Moduł przechowuje wyłącznie stałe (niemutowalne wartości): paletę kolorów,
czcionki, limity wydajnościowe oraz listy obsługiwanych formatów.
"""

from __future__ import annotations

from pathlib import Path

APP_NAME = "Data Quality & Visualization Studio"
APP_NAME_SHORT = "DQ Studio"
VERSION = "1.0.0"

#: Katalog główny projektu (dwa poziomy w górę od tego pliku).
PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
TEST_DATA_DIR = PROJECT_ROOT / "test_data"
DOCS_DIR = PROJECT_ROOT / "docs"

#: Ciemna paleta interfejsu.
COLORS: dict[str, str] = {
    "background": "#0B1120",
    "secondary_background": "#111827",
    "card": "#1E293B",
    "card_hover": "#273449",
    "accent": "#3B82F6",
    "accent_hover": "#2563EB",
    "secondary_accent": "#06B6D4",
    "success": "#22C55E",
    "warning": "#F59E0B",
    "error": "#EF4444",
    "text": "#F8FAFC",
    "secondary_text": "#94A3B8",
    "border": "#334155",
    "input": "#0F172A",
}

FONT_FAMILY = "Arial"
FONT_SIZE_SMALL = 11
FONT_SIZE_BODY = 13
FONT_SIZE_TITLE = 17
FONT_SIZE_HEADING = 24
FONT_SIZE_DISPLAY = 32

#: Domyślne rozmiary okna.
WINDOW_WIDTH = 1320
WINDOW_HEIGHT = 860
WINDOW_MIN_WIDTH = 1120
WINDOW_MIN_HEIGHT = 720

#: Limity wydajnościowe interfejsu.
TABLE_PAGE_SIZE = 100
TABLE_PAGE_SIZES = (50, 100, 250, 500)
TABLE_MAX_CELL_LENGTH = 60
PROFILE_MAX_ROWS = 500

#: Obsługiwane kodowania plików CSV.
ENCODINGS: tuple[str, ...] = ("utf-8", "utf-8-sig", "cp1250", "iso-8859-2", "latin-1")
DEFAULT_ENCODING = "utf-8"

#: Obsługiwane separatory CSV.
SEPARATOR_LABELS: dict[str, str | None] = {
    "Automatycznie": None,
    "Przecinek ( , )": ",",
    "Średnik ( ; )": ";",
    "Tabulator": "\t",
    "Pionowa kreska ( | )": "|",
}

#: Domyślne parametry wykresów.
DEFAULT_BINS = 20
MIN_BINS = 2
MAX_BINS = 200
DEFAULT_TOP_N = 12
MAX_TOP_N = 50
CHART_DEFAULT_SIZE = (8.2, 5.0)
CHART_DPI = 110

#: Współczynnik IQR używany w detekcji wartości odstających.
IQR_FACTOR = 1.5

#: Minimalna liczba obserwacji wymagana do sensownej analizy IQR.
MIN_IQR_OBSERVATIONS = 4
