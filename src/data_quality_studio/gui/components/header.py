"""Górny pasek aplikacji ze statusem zbioru danych."""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from ...config import APP_NAME, COLORS
from ...core.models import DatasetMetadata
from ..theme import ui_font


class Header(ctk.CTkFrame):
    """Nagłówek z nazwą aplikacji, statusem danych i akcjami globalnymi."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        on_load: Callable[[], None],
        on_reset: Callable[[], None],
        on_export: Callable[[], None],
        **kwargs: object,
    ) -> None:
        super().__init__(
            master, height=76, corner_radius=0, fg_color=COLORS["background"], **kwargs
        )
        self._on_load = on_load
        self._on_reset = on_reset
        self._on_export = on_export
        self.grid_columnconfigure(1, weight=1)
        self._build()

    def _build(self) -> None:
        title = ctk.CTkLabel(
            self,
            text=APP_NAME,
            font=ui_font(20, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        title.grid(row=0, column=0, sticky="w", padx=(22, 26), pady=(18, 2))

        self._dataset_label = ctk.CTkLabel(
            self,
            text="Brak zbioru danych",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
            anchor="w",
        )
        self._dataset_label.grid(row=1, column=0, sticky="w", padx=22, pady=(0, 16))

        self._status_dot = ctk.CTkLabel(
            self,
            text="●",
            font=ui_font(15),
            text_color=COLORS["secondary_text"],
        )
        self._status_dot.grid(row=0, column=1, sticky="w", padx=(0, 2))

        self._status_label = ctk.CTkLabel(
            self,
            text="Nie wczytano danych",
            font=ui_font(12),
            text_color=COLORS["secondary_text"],
            anchor="w",
        )
        self._status_label.grid(row=0, column=2, sticky="w", padx=(0, 18))

        self._load_button = ctk.CTkButton(
            self,
            text="Wczytaj CSV",
            width=118,
            height=36,
            corner_radius=8,
            font=ui_font(12, "bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._on_load,
        )
        self._load_button.grid(row=0, column=3, rowspan=2, padx=(0, 8), pady=20)

        self._export_button = ctk.CTkButton(
            self,
            text="Eksport CSV",
            width=108,
            height=36,
            corner_radius=8,
            font=ui_font(12),
            fg_color=COLORS["card"],
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            command=self._on_export,
            state="disabled",
        )
        self._export_button.grid(row=0, column=4, rowspan=2, padx=(0, 8), pady=20)

        self._reset_button = ctk.CTkButton(
            self,
            text="Resetuj dane",
            width=108,
            height=36,
            corner_radius=8,
            font=ui_font(12),
            fg_color=COLORS["card"],
            hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            command=self._on_reset,
            state="disabled",
        )
        self._reset_button.grid(row=0, column=5, rowspan=2, padx=(0, 22), pady=20)

    # ------------------------------------------------------------------
    # Aktualizacja stanu
    # ------------------------------------------------------------------
    def update_dataset(
        self,
        metadata: DatasetMetadata | None,
        rows: int = 0,
        columns: int = 0,
        modified: bool = False,
    ) -> None:
        """Odświeża informacje o wczytanym zbiorze."""
        if metadata is None:
            self._dataset_label.configure(text="Brak zbioru danych")
            self._status_dot.configure(text_color=COLORS["secondary_text"])
            self._status_label.configure(
                text="Nie wczytano danych", text_color=COLORS["secondary_text"]
            )
            self._export_button.configure(state="disabled")
            self._reset_button.configure(state="disabled")
            return

        self._dataset_label.configure(text=f"Plik: {metadata.file_name}")
        status = f"{rows} wierszy × {columns} kolumn"
        if modified:
            status += "  •  zmodyfikowany"
            self._status_dot.configure(text_color=COLORS["warning"])
            self._status_label.configure(text=status, text_color=COLORS["warning"])
        else:
            self._status_dot.configure(text_color=COLORS["success"])
            self._status_label.configure(
                text=status, text_color=COLORS["success"]
            )
        self._export_button.configure(state="normal")
        self._reset_button.configure(state="normal")

    def set_loading(self, loading: bool) -> None:
        """Blokuje przycisk wczytywania na czas operacji."""
        self._load_button.configure(
            state="disabled" if loading else "normal",
            text="Wczytywanie…" if loading else "Wczytaj CSV",
        )


__all__ = ["Header"]
