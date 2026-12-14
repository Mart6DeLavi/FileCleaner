"""Motyw i wspólne elementy stylistyczne interfejsu."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

from ..config import COLORS, FONT_FAMILY

TABLE_STYLE = "Studio.Treeview"


def ui_font(size: int = 13, weight: str = "normal") -> ctk.CTkFont:
    """Tworzy czcionkę interfejsu o podanym rozmiarze i grubości."""
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def apply_treeview_style(master: tk.Misc) -> None:
    """Nadaje tabelom ttk ciemny, spójny wygląd."""
    style = ttk.Style(master)
    try:
        style.theme_use("clam")
    except tk.TclError:  # pragma: no cover - zależy od platformy
        pass
    style.configure(
        TABLE_STYLE,
        background=COLORS["card"],
        fieldbackground=COLORS["card"],
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
        borderwidth=0,
        rowheight=27,
        font=(FONT_FAMILY, 11),
    )
    style.configure(
        f"{TABLE_STYLE}.Heading",
        background=COLORS["secondary_background"],
        foreground=COLORS["secondary_text"],
        bordercolor=COLORS["border"],
        borderwidth=0,
        relief="flat",
        font=(FONT_FAMILY, 11, "bold"),
        padding=(6, 5),
    )
    style.map(
        f"{TABLE_STYLE}.Heading",
        background=[("active", COLORS["card_hover"])],
    )
    style.map(
        TABLE_STYLE,
        background=[("selected", COLORS["accent"])],
        foreground=[("selected", COLORS["text"])],
    )
    style.configure(
        "Studio.Vertical.TScrollbar",
        background=COLORS["card"],
        troughcolor=COLORS["background"],
        arrowcolor=COLORS["secondary_text"],
        bordercolor=COLORS["background"],
    )
