"""Karta statystyk na pulpicie."""

from __future__ import annotations

import customtkinter as ctk

from ...config import COLORS
from ..theme import ui_font


class StatCard(ctk.CTkFrame):
    """Karta z tytułem, dużą wartością i opisem."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        title: str,
        value: str = "—",
        subtitle: str = "",
        accent: str | None = None,
        **kwargs: object,
    ) -> None:
        super().__init__(
            master,
            corner_radius=12,
            fg_color=COLORS["card"],
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        bar = ctk.CTkFrame(
            self,
            width=4,
            corner_radius=2,
            fg_color=accent or COLORS["accent"],
        )
        bar.grid(row=0, column=0, sticky="ns", padx=(12, 10), pady=14)

        text_container = ctk.CTkFrame(self, fg_color="transparent")
        text_container.grid(row=0, column=1, sticky="nsew", padx=(0, 14), pady=12)
        text_container.grid_columnconfigure(0, weight=1)

        self._title = ctk.CTkLabel(
            text_container,
            text=title.upper(),
            font=ui_font(10, "bold"),
            text_color=COLORS["secondary_text"],
            anchor="w",
        )
        self._title.grid(row=0, column=0, sticky="w")

        self._value = ctk.CTkLabel(
            text_container,
            text=value,
            font=ui_font(26, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        self._value.grid(row=1, column=0, sticky="w", pady=(2, 0))

        self._subtitle = ctk.CTkLabel(
            text_container,
            text=subtitle,
            font=ui_font(10),
            text_color=COLORS["secondary_text"],
            anchor="w",
        )
        self._subtitle.grid(row=2, column=0, sticky="w")

    def set_value(self, value: str, subtitle: str | None = None) -> None:
        """Aktualizuje wartość i opcjonalnie opis karty."""
        self._value.configure(text=value)
        if subtitle is not None:
            self._subtitle.configure(text=subtitle)


__all__ = ["StatCard"]
