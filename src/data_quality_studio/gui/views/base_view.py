"""Bazowy widok z nagłówkiem strony i pomocniczymi elementami."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import customtkinter as ctk

from ...config import COLORS
from ...utils.exceptions import DataQualityError
from ..theme import ui_font

if TYPE_CHECKING:  # pragma: no cover - tylko dla typów
    from ..main_window import MainWindow

logger = logging.getLogger(__name__)


class BaseView(ctk.CTkFrame):
    """Wspólna baza widoków: nagłówek, karty i obsługa błędów."""

    view_key: str = ""
    view_title: str = ""
    view_subtitle: str = ""

    def __init__(
        self, master: ctk.CTkBaseClass, app: "MainWindow", **kwargs: object
    ) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build_heading()
        self._build_body()

    # ------------------------------------------------------------------
    # Do nadpisania
    # ------------------------------------------------------------------
    def _build_body(self) -> None:
        """Buduje zawartość widoku (nadpisywane)."""
        raise NotImplementedError

    def refresh(self) -> None:
        """Odświeża dane widoku po zmianie zbioru (nadpisywane)."""

    def on_show(self) -> None:
        """Wywoływane przy przejściu do widoku."""

    # ------------------------------------------------------------------
    # Nagłówek
    # ------------------------------------------------------------------
    def _build_heading(self) -> None:
        heading = ctk.CTkFrame(self, fg_color="transparent")
        heading.grid(row=0, column=0, sticky="ew", padx=2, pady=(4, 14))
        heading.grid_columnconfigure(0, weight=1)
        title = ctk.CTkLabel(
            heading,
            text=self.view_title,
            font=ui_font(23, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        title.grid(row=0, column=0, sticky="w")
        if self.view_subtitle:
            subtitle = ctk.CTkLabel(
                heading,
                text=self.view_subtitle,
                font=ui_font(11),
                text_color=COLORS["secondary_text"],
                anchor="w",
                justify="left",
                wraplength=1000,
            )
            subtitle.grid(row=1, column=0, sticky="w", pady=(3, 0))

    # ------------------------------------------------------------------
    # Karty
    # ------------------------------------------------------------------
    @staticmethod
    def make_card(
        parent: ctk.CTkBaseClass,
        title: str,
        description: str = "",
        **kwargs: Any,
    ) -> tuple[ctk.CTkFrame, ctk.CTkFrame]:
        """Tworzy kartę z tytułem i zwraca ``(karta, wnętrze)``."""
        card = ctk.CTkFrame(
            parent,
            fg_color=COLORS["card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        card.grid_columnconfigure(0, weight=1)
        title_label = ctk.CTkLabel(
            card,
            text=title,
            font=ui_font(14, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        title_label.grid(row=0, column=0, sticky="w", padx=16, pady=(14, 2))
        if description:
            description_label = ctk.CTkLabel(
                card,
                text=description,
                font=ui_font(10),
                text_color=COLORS["secondary_text"],
                anchor="w",
                justify="left",
                wraplength=560,
            )
            description_label.grid(
                row=1, column=0, sticky="w", padx=16, pady=(0, 8)
            )
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.grid(
            row=2, column=0, sticky="nsew", padx=14, pady=(0, 14)
        )
        card.grid_rowconfigure(2, weight=1)
        return card, inner

    # ------------------------------------------------------------------
    # Pomocnicze
    # ------------------------------------------------------------------
    def require_dataset(self) -> bool:
        """Sprawdza, czy wczytano zbiór danych."""
        if not self.app.has_dataset:
            self.app.notify("Najpierw wczytaj zbiór danych CSV.", "warning")
            return False
        return True

    def handle_error(self, error: Exception) -> None:
        """Prezentuje błąd użytkownikowi bez kończenia aplikacji."""
        if isinstance(error, DataQualityError):
            self.app.show_error(str(error))
        else:  # pragma: no cover - nieoczekiwane błędy
            logger.exception("Nieoczekiwany błąd w widoku %s", self.view_key)
            self.app.show_error(f"Nieoczekiwany błąd: {error}")

    def run_guarded(self, action: Any, *args: Any, **kwargs: Any) -> Any:
        """Wykonuje akcję i przechwytuje oczekiwane błędy."""
        try:
            return action(*args, **kwargs)
        except Exception as error:  # noqa: BLE001 - granica warstwy GUI
            self.handle_error(error)
            return None


__all__ = ["BaseView"]
