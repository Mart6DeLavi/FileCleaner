"""Widok historii operacji i eksportu dziennika audytu."""

from __future__ import annotations

import json
from tkinter import filedialog

import customtkinter as ctk

from ...config import COLORS, OUTPUTS_DIR
from ...exporters.report_exporter import ReportExporter
from ...utils.exceptions import DataQualityError
from ..components.data_table import DataTable
from ..theme import ui_font
from .base_view import BaseView


class HistoryView(BaseView):
    """Tabela operacji z możliwością podglądu szczegółów i eksportu."""

    view_key = "history"
    view_title = "Historia operacji"
    view_subtitle = (
        "Pełny dziennik audytu: każda zmiana danych wraz z czasem, parametrami "
        "i liczbą zmodyfikowanych rekordów. Historię można wyeksportować."
    )

    def _build_body(self) -> None:
        self._entries: tuple[object, ...] = ()

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(body, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        toolbar.grid_columnconfigure(0, weight=1)
        self._count_label = ctk.CTkLabel(
            toolbar,
            text="Liczba operacji: 0",
            font=ui_font(12, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        self._count_label.grid(row=0, column=0, sticky="w")

        self._export_json_button = ctk.CTkButton(
            toolbar,
            text="Eksport JSON",
            width=118,
            height=32,
            corner_radius=7,
            font=ui_font(10, "bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=lambda: self._export("json"),
            state="disabled",
        )
        self._export_json_button.grid(row=0, column=1, padx=(0, 6))
        self._export_csv_button = ctk.CTkButton(
            toolbar,
            text="Eksport CSV",
            width=110,
            height=32,
            corner_radius=7,
            font=ui_font(10),
            fg_color=COLORS["secondary_background"],
            hover_color=COLORS["card_hover"],
            command=lambda: self._export("csv"),
            state="disabled",
        )
        self._export_csv_button.grid(row=0, column=2)

        content = ctk.CTkFrame(body, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew")
        content.grid_columnconfigure(0, weight=3)
        content.grid_columnconfigure(1, weight=2)
        content.grid_rowconfigure(0, weight=1)

        table_card, table_inner = self.make_card(
            content,
            "Dziennik operacji",
            "Kliknij wiersz, aby zobaczyć szczegóły operacji.",
        )
        table_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        table_inner.grid_rowconfigure(0, weight=1)
        table_inner.grid_columnconfigure(0, weight=1)
        self._table = DataTable(table_inner, height=16)
        self._table.grid(row=0, column=0, sticky="nsew")
        self._table.tree.bind("<<TreeviewSelect>>", self._on_select)

        details_card, details_inner = self.make_card(
            content,
            "Szczegóły operacji",
            "Parametry techniczne i pełny opis zmiany.",
        )
        details_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        details_inner.grid_rowconfigure(0, weight=1)
        details_inner.grid_columnconfigure(0, weight=1)
        self._details = ctk.CTkTextbox(
            details_inner,
            fg_color=COLORS["input"],
            border_width=0,
            corner_radius=8,
            font=ui_font(11),
            text_color=COLORS["text"],
            wrap="word",
        )
        self._details.grid(row=0, column=0, sticky="nsew")
        self._details.configure(state="disabled")

    # ------------------------------------------------------------------
    # Odświeżanie i wybór
    # ------------------------------------------------------------------
    def refresh(self) -> None:
        if self.app.session is None:
            self._entries = ()
            self._table.set_rows([], [], empty_message="Brak historii operacji.")
            self._count_label.configure(text="Liczba operacji: 0")
            self._export_json_button.configure(state="disabled")
            self._export_csv_button.configure(state="disabled")
            _set_text(self._details, "Brak wczytanego zbioru danych.")
            return

        audit = self.app.session.audit
        self._entries = audit.entries
        self._count_label.configure(text=f"Liczba operacji: {len(self._entries)}")
        if self._entries:
            frame = audit.to_dataframe()
            self._table.set_dataframe(frame, include_index=False)
            self._export_json_button.configure(state="normal")
            self._export_csv_button.configure(state="normal")
        else:
            self._table.set_rows(
                [],
                [],
                empty_message=(
                    "Brak operacji. Wykonaj czyszczenie lub reset, aby zapisać wpis."
                ),
            )
            self._export_json_button.configure(state="disabled")
            self._export_csv_button.configure(state="disabled")
        _set_text(
            self._details,
            "Wybierz operację z tabeli, aby zobaczyć jej szczegóły.",
        )

    def _on_select(self, _event: object) -> None:
        index = self._table.selected_index
        if index is None or index >= len(self._entries):
            return
        entry = self._entries[index]
        parameters = getattr(entry, "parameters", {}) or {}
        lines = [
            f"Operacja: {getattr(entry, 'operation', '—')}",
            f"Czas: {entry.display_time()}",
            f"Kolumna: {getattr(entry, 'column', None) or '—'}",
            "",
            f"Wiersze przed: {getattr(entry, 'rows_before', 0)}",
            f"Wiersze po: {getattr(entry, 'rows_after', 0)}",
            f"Zmienione wiersze: {getattr(entry, 'affected_rows', 0)}",
            f"Zmienione wartości: {getattr(entry, 'affected_values', 0)}",
            "",
            "Opis:",
            getattr(entry, "description", "") or "—",
        ]
        if parameters:
            lines.extend(
                [
                    "",
                    "Parametry:",
                    json.dumps(parameters, ensure_ascii=False, indent=2, default=str),
                ]
            )
        _set_text(self._details, "\n".join(lines))

    # ------------------------------------------------------------------
    # Eksport
    # ------------------------------------------------------------------
    def _export(self, kind: str) -> None:
        if self.app.session is None or not self._entries:
            self.app.notify("Brak operacji do wyeksportowania.", "warning")
            return
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        extension = "json" if kind == "json" else "csv"
        path = filedialog.asksaveasfilename(
            title="Eksport historii operacji",
            initialdir=str(OUTPUTS_DIR),
            initialfile=f"historia_operacji.{extension}",
            defaultextension=f".{extension}",
            filetypes=[
                ("Plik JSON" if kind == "json" else "Plik CSV", f"*.{extension}"),
                ("Wszystkie pliki", "*.*"),
            ],
        )
        if not path:
            return
        try:
            ReportExporter().export_audit(self.app.session.audit, path)
        except DataQualityError as error:
            self.app.show_error(str(error))
            return
        self.app.notify(f"Zapisano historię operacji: {path}", "success")


def _set_text(widget: ctk.CTkTextbox, text: str) -> None:
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    widget.insert("1.0", text)
    widget.configure(state="disabled")


__all__ = ["HistoryView"]
