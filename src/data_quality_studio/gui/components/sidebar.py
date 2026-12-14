"""Nawigacja boczna aplikacji."""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from ...config import APP_NAME_SHORT, COLORS, VERSION
from ..theme import ui_font

NAV_ITEMS: tuple[tuple[str, str, str], ...] = (
    ("dashboard", "Pulpit", "▦"),
    ("data", "Dane i profil", "▤"),
    ("quality", "Jakość danych", "✓"),
    ("cleaning", "Czyszczenie", "⚙"),
    ("visualization", "Wizualizacja", "◔"),
    ("history", "Historia operacji", "↺"),
)


class Sidebar(ctk.CTkFrame):
    """Panel nawigacyjny z przyciskami widoków."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_select: Callable[[str], None],
        **kwargs: object,
    ) -> None:
        super().__init__(
            master,
            width=232,
            corner_radius=0,
            fg_color=COLORS["secondary_background"],
            **kwargs,
        )
        self._on_select = on_select
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._active: str | None = None
        self._build()

    def _build(self) -> None:
        self.grid_rowconfigure(len(NAV_ITEMS) + 2, weight=1)
        brand = ctk.CTkLabel(
            self,
            text="◆  DQ STUDIO",
            font=ui_font(19, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        brand.grid(row=0, column=0, sticky="ew", padx=22, pady=(26, 4))
        subtitle = ctk.CTkLabel(
            self,
            text=APP_NAME_SHORT,
            font=ui_font(10),
            text_color=COLORS["secondary_text"],
            anchor="w",
        )
        subtitle.grid(row=1, column=0, sticky="ew", padx=23, pady=(0, 22))

        for index, (key, label, icon) in enumerate(NAV_ITEMS, start=2):
            button = ctk.CTkButton(
                self,
                text=f"  {icon}   {label}",
                anchor="w",
                height=42,
                corner_radius=9,
                fg_color="transparent",
                hover_color=COLORS["card"],
                text_color=COLORS["secondary_text"],
                font=ui_font(13),
                command=lambda name=key: self._on_select(name),
            )
            button.grid(row=index, column=0, sticky="ew", padx=14, pady=3)
            self._buttons[key] = button

        separator = ctk.CTkFrame(
            self, height=1, fg_color=COLORS["border"], corner_radius=0
        )
        separator.grid(
            row=len(NAV_ITEMS) + 2, column=0, sticky="sew", padx=18, pady=(10, 6)
        )
        footer = ctk.CTkLabel(
            self,
            text=f"Programowanie V\nwersja {VERSION}",
            font=ui_font(10),
            text_color=COLORS["secondary_text"],
            justify="left",
            anchor="w",
        )
        footer.grid(row=len(NAV_ITEMS) + 3, column=0, sticky="sw", padx=22, pady=(0, 20))

    def set_active(self, key: str) -> None:
        """Podświetla aktywny element nawigacji."""
        self._active = key
        for name, button in self._buttons.items():
            if name == key:
                button.configure(
                    fg_color=COLORS["accent"],
                    hover_color=COLORS["accent_hover"],
                    text_color=COLORS["text"],
                )
            else:
                button.configure(
                    fg_color="transparent",
                    hover_color=COLORS["card"],
                    text_color=COLORS["secondary_text"],
                )

    @property
    def active(self) -> str | None:
        """Klucz aktywnego widoku."""
        return self._active


__all__ = ["NAV_ITEMS", "Sidebar"]
