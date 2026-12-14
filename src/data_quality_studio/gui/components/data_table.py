"""Tabela danych oparta o ttk.Treeview z ciemnym motywem."""

from __future__ import annotations

import math
from typing import Any, Sequence

import customtkinter as ctk
import pandas as pd
from tkinter import ttk

from ...config import COLORS, TABLE_MAX_CELL_LENGTH
from ..theme import TABLE_STYLE, apply_treeview_style, ui_font


class DataTable(ctk.CTkFrame):
    """Przewijalna tabela do prezentacji danych i wyników analiz."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        height: int = 10,
        **kwargs: object,
    ) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        apply_treeview_style(self)

        self.tree = ttk.Treeview(
            self,
            show="headings",
            style=TABLE_STYLE,
            height=height,
            selectmode="browse",
        )
        self.tree.grid(row=0, column=0, sticky="nsew")

        self._vertical = ctk.CTkScrollbar(
            self,
            orientation="vertical",
            command=self.tree.yview,
            fg_color="transparent",
            button_color=COLORS["border"],
            button_hover_color=COLORS["card_hover"],
        )
        self._vertical.grid(row=0, column=1, sticky="ns")
        self._horizontal = ctk.CTkScrollbar(
            self,
            orientation="horizontal",
            command=self.tree.xview,
            fg_color="transparent",
            button_color=COLORS["border"],
            button_hover_color=COLORS["card_hover"],
        )
        self._horizontal.grid(row=1, column=0, sticky="ew")
        self.tree.configure(
            yscrollcommand=self._vertical.set,
            xscrollcommand=self._horizontal.set,
        )

        self._empty_label: ctk.CTkLabel | None = None
        self.set_rows([], [], empty_message="Brak danych do wyświetlenia.")

    # ------------------------------------------------------------------
    # Publiczne API
    # ------------------------------------------------------------------
    def set_dataframe(
        self,
        dataframe: pd.DataFrame,
        include_index: bool = True,
        empty_message: str = "Brak danych do wyświetlenia.",
    ) -> None:
        """Wyświetla ramkę danych (bez limitu wierszy – decyduje wywołujący)."""
        columns = [str(column) for column in dataframe.columns]
        values: list[list[Any]] = []
        for index, row in dataframe.iterrows():
            record: list[Any] = []
            if include_index:
                record.append(index + 1 if isinstance(index, int) else index)
            record.extend(row.tolist())
            values.append([_format_cell(value) for value in record])
        headers = (["Lp."] if include_index else []) + columns
        raw_values = values
        self.set_rows(headers, raw_values, empty_message=empty_message)

    def set_rows(
        self,
        columns: Sequence[str],
        rows: Sequence[Sequence[Any]],
        empty_message: str = "Brak danych do wyświetlenia.",
    ) -> None:
        """Ustawia nagłówki i wiersze tabeli."""
        self.clear()
        self._show_empty(not rows, empty_message)
        if not columns:
            return
        self.tree.configure(columns=[f"c{index}" for index in range(len(columns))])
        widths = _column_widths(columns, rows)
        for index, (name, width) in enumerate(zip(columns, widths)):
            self.tree.heading(f"c{index}", text=str(name))
            self.tree.column(
                f"c{index}",
                width=width,
                minwidth=70,
                stretch=False,
                anchor="w",
            )
        for row in rows:
            self.tree.insert("", "end", values=list(row))

    def clear(self) -> None:
        """Usuwa wszystkie wiersze."""
        for item in self.tree.get_children():
            self.tree.delete(item)
        if self._empty_label is not None:
            self._empty_label.grid_remove()

    @property
    def selected_index(self) -> int | None:
        """Indeks (0-based) zaznaczonego wiersza lub ``None``."""
        selection = self.tree.selection()
        if not selection:
            return None
        return self.tree.index(selection[0])

    def selected_values(self) -> tuple[Any, ...]:
        """Wartości zaznaczonego wiersza."""
        selection = self.tree.selection()
        if not selection:
            return ()
        return tuple(self.tree.item(selection[0], "values"))

    # ------------------------------------------------------------------
    # Pomocnicze
    # ------------------------------------------------------------------
    def _show_empty(self, is_empty: bool, message: str) -> None:
        if not is_empty:
            return
        if self._empty_label is None:
            self._empty_label = ctk.CTkLabel(
                self,
                text=message,
                font=ui_font(12),
                text_color=COLORS["secondary_text"],
            )
        self._empty_label.configure(text=message)
        self._empty_label.grid(row=0, column=0, sticky="nsew")


def _format_cell(value: Any) -> str:
    if value is None:
        return "—"
    try:
        if pd.isna(value):
            return "—"
    except (TypeError, ValueError):
        pass
    if isinstance(value, float):
        if math.isinf(value):
            return "∞" if value > 0 else "-∞"
        return f"{value:.6g}"
    text = str(value)
    if len(text) > TABLE_MAX_CELL_LENGTH:
        return text[: TABLE_MAX_CELL_LENGTH - 1] + "…"
    return text


def _column_widths(
    columns: Sequence[str], rows: Sequence[Sequence[Any]]
) -> list[int]:
    widths: list[int] = []
    sample = list(rows)[:200]
    for index, name in enumerate(columns):
        longest = len(str(name))
        for row in sample:
            if index < len(row):
                longest = max(longest, len(str(row[index])))
        widths.append(max(88, min(42 + longest * 7, 250)))
    return widths


__all__ = ["DataTable"]
