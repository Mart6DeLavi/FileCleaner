"""Powiadomienia typu toast."""

from __future__ import annotations

import customtkinter as ctk

from ...config import COLORS
from ..theme import ui_font

_KIND_COLORS = {
    "info": COLORS["accent"],
    "success": COLORS["success"],
    "warning": COLORS["warning"],
    "error": COLORS["error"],
}

_KIND_ICONS = {
    "info": "ℹ",
    "success": "✓",
    "warning": "⚠",
    "error": "✕",
}


class Toast(ctk.CTkFrame):
    """Krótkie powiadomienie wyświetlane w prawym dolnym rogu okna."""

    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(
            master,
            fg_color=COLORS["card"],
            border_width=1,
            border_color=COLORS["accent"],
            corner_radius=10,
        )
        self.grid_columnconfigure(1, weight=1)
        self._icon = ctk.CTkLabel(
            self,
            text="ℹ",
            font=ui_font(15, "bold"),
            text_color=COLORS["accent"],
        )
        self._icon.grid(row=0, column=0, padx=(14, 8), pady=10)
        self._label = ctk.CTkLabel(
            self,
            text="",
            font=ui_font(12),
            text_color=COLORS["text"],
            justify="left",
            wraplength=430,
            anchor="w",
        )
        self._label.grid(row=0, column=1, padx=(0, 16), pady=10, sticky="w")
        self._job: str | None = None

    def show(self, message: str, kind: str = "info", duration_ms: int = 4200) -> None:
        """Pokazuje powiadomienie na określony czas."""
        color = _KIND_COLORS.get(kind, COLORS["accent"])
        self.configure(border_color=color)
        self._icon.configure(text=_KIND_ICONS.get(kind, "ℹ"), text_color=color)
        self._label.configure(text=message)
        self.place(relx=1.0, rely=1.0, x=-24, y=-22, anchor="se")
        self.lift()
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except Exception:  # noqa: BLE001 - okno może być zamykane
                pass
        self._job = self.after(duration_ms, self.hide)

    def hide(self) -> None:
        """Ukrywa powiadomienie."""
        self._job = None
        self.place_forget()


__all__ = ["Toast"]
