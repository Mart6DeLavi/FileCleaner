"""Widok wizualizacji: konfiguracja i eksport wykresów."""

from __future__ import annotations

from tkinter import filedialog

import customtkinter as ctk
import pandas as pd

from ...config import (
    COLORS,
    DEFAULT_BINS,
    DEFAULT_TOP_N,
    MAX_BINS,
    MAX_TOP_N,
    MIN_BINS,
    OUTPUTS_DIR,
)
from ...exporters.chart_exporter import ChartExporter
from ...utils.exceptions import DataQualityError
from ...visualization.chart_factory import ChartFactory
from ...visualization.chart_validator import ChartSpec, ChartType
from ..components.chart_canvas import ChartCanvas
from ..theme import ui_font
from .base_view import BaseView

CHART_LABELS: dict[str, ChartType] = {
    chart_type.label: chart_type
    for chart_type in (
        ChartType.HISTOGRAM,
        ChartType.SCATTER,
        ChartType.BOX,
        ChartType.BAR,
        ChartType.CORRELATION,
    )
}

AGGREGATION_LABELS: dict[str, str] = {
    "Zliczanie": "count",
    "Średnia": "mean",
    "Suma": "sum",
    "Mediana": "median",
}

NO_VALUE = "Brak"
NO_AGGREGATION = "Brak (zliczanie)"


class VisualizationView(BaseView):
    """Konstruktor wykresów z eksportem do PNG, PDF i SVG."""

    view_key = "visualization"
    view_title = "Wizualizacja danych"
    view_subtitle = (
        "Twórz histogramy, wykresy punktowe, pudełkowe, słupkowe i macierze "
        "korelacji. Wykresy są osadzone w aplikacji i można je eksportować."
    )

    def _build_body(self) -> None:
        self._factory = ChartFactory()
        self._exporter = ChartExporter()
        self._spec: ChartSpec | None = None
        self._current_type = ChartType.HISTOGRAM

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, minsize=348)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self._panel = ctk.CTkScrollableFrame(
            body,
            width=330,
            fg_color=COLORS["card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        self._panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self._panel.grid_columnconfigure(0, weight=1)
        self._build_panel()

        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(0, weight=1)

        self._chart_canvas = ChartCanvas(right)
        self._chart_canvas.grid(row=0, column=0, sticky="nsew")

        description_card = ctk.CTkFrame(
            right,
            fg_color=COLORS["card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        description_card.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        description_card.grid_columnconfigure(0, weight=1)
        self._description = ctk.CTkLabel(
            description_card,
            text="Opis wykresu pojawi się po jego wygenerowaniu.",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
            anchor="w",
            justify="left",
            wraplength=760,
        )
        self._description.grid(row=0, column=0, sticky="ew", padx=16, pady=12)

        self._build_panel_footer()

    # ------------------------------------------------------------------
    # Panel konfiguracji
    # ------------------------------------------------------------------
    def _build_panel(self) -> None:
        title = ctk.CTkLabel(
            self._panel,
            text="Konfiguracja wykresu",
            font=ui_font(15, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        title.grid(row=0, column=0, sticky="ew", padx=4, pady=(6, 10))

        self._rows: dict[str, ctk.CTkFrame] = {}
        self._chart_type_menu = self._add_menu_row(
            "Typ wykresu", list(CHART_LABELS), command=self._on_type_change
        )
        self._chart_type_menu.set(ChartType.HISTOGRAM.label)

        self._x_menu = self._add_menu_row("Kolumna X", ["—"])
        self._y_menu = self._add_menu_row("Kolumna Y", ["—"])
        self._hue_menu = self._add_menu_row("Grupowanie (opcjonalnie)", [NO_VALUE])
        self._bins_entry = self._add_entry_row("Liczba przedziałów", str(DEFAULT_BINS))
        self._aggregation_menu = self._add_menu_row(
            "Agregacja", list(AGGREGATION_LABELS)
        )
        self._aggregation_menu.set("Zliczanie")
        self._top_entry = self._add_entry_row("Liczba kategorii (top N)", str(DEFAULT_TOP_N))
        self._title_entry = self._add_entry_row("Tytuł", "", placeholder="Tytuł wykresu")
        self._xlabel_entry = self._add_entry_row(
            "Etykieta osi X", "", placeholder="Etykieta osi X"
        )
        self._ylabel_entry = self._add_entry_row(
            "Etykieta osi Y", "", placeholder="Etykieta osi Y"
        )

        generate = ctk.CTkButton(
            self._panel,
            text="Generuj wykres",
            height=38,
            corner_radius=8,
            font=ui_font(12, "bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._generate,
        )
        generate.grid(row=90, column=0, sticky="ew", padx=4, pady=(12, 8))

        export_label = ctk.CTkLabel(
            self._panel,
            text="EKSPORT WYKRESU",
            font=ui_font(9, "bold"),
            text_color=COLORS["secondary_text"],
            anchor="w",
        )
        export_label.grid(row=91, column=0, sticky="ew", padx=4, pady=(4, 4))
        exports = ctk.CTkFrame(self._panel, fg_color="transparent")
        exports.grid(row=92, column=0, sticky="ew", padx=4, pady=(0, 4))
        for index in range(3):
            exports.grid_columnconfigure(index, weight=1)
        self._export_buttons: list[ctk.CTkButton] = []
        for index, (label, extension) in enumerate(
            (("PNG", "png"), ("PDF", "pdf"), ("SVG", "svg"))
        ):
            button = ctk.CTkButton(
                exports,
                text=label,
                height=32,
                corner_radius=7,
                font=ui_font(10, "bold"),
                fg_color=COLORS["secondary_background"],
                hover_color=COLORS["card_hover"],
                command=lambda fmt=extension: self._export(fmt),
                state="disabled",
            )
            button.grid(
                row=0,
                column=index,
                sticky="ew",
                padx=(0 if index == 0 else 4, 0),
            )
            self._export_buttons.append(button)

        self._update_visibility(ChartType.HISTOGRAM)

    def _build_panel_footer(self) -> None:
        self._status = ctk.CTkLabel(
            self._panel,
            text="Wybierz typ wykresu i kolumny.",
            font=ui_font(9),
            text_color=COLORS["secondary_text"],
            anchor="w",
            justify="left",
            wraplength=300,
        )
        self._status.grid(row=93, column=0, sticky="ew", padx=4, pady=(4, 8))

    def _add_row(self, label: str) -> tuple[ctk.CTkFrame, ctk.CTkFrame]:
        row = ctk.CTkFrame(self._panel, fg_color="transparent")
        row.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            row,
            text=label,
            font=ui_font(9, "bold"),
            text_color=COLORS["secondary_text"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 2))
        content = ctk.CTkFrame(row, fg_color="transparent")
        content.grid(row=1, column=0, sticky="ew")
        content.grid_columnconfigure(0, weight=1)
        return row, content

    def _add_menu_row(
        self, label: str, values: list[str], command: object = None
    ) -> ctk.CTkOptionMenu:
        row, content = self._add_row(label)
        menu = ctk.CTkOptionMenu(
            content,
            values=values,
            height=30,
            corner_radius=7,
            font=ui_font(10),
            dropdown_font=ui_font(10),
            fg_color=COLORS["secondary_background"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            command=command,  # type: ignore[arg-type]
        )
        menu.grid(row=0, column=0, sticky="ew")
        self._rows[label] = row
        return menu

    def _add_entry_row(
        self, label: str, value: str = "", placeholder: str = ""
    ) -> ctk.CTkEntry:
        row, content = self._add_row(label)
        entry = ctk.CTkEntry(
            content,
            height=30,
            corner_radius=7,
            font=ui_font(10),
            fg_color=COLORS["input"],
            border_color=COLORS["border"],
            placeholder_text=placeholder,
        )
        if value:
            entry.insert(0, value)
        entry.grid(row=0, column=0, sticky="ew")
        self._rows[label] = row
        return entry

    def _layout_rows(self) -> None:
        order = [
            "Typ wykresu",
            "Kolumna X",
            "Kolumna Y",
            "Grupowanie (opcjonalnie)",
            "Liczba przedziałów",
            "Agregacja",
            "Liczba kategorii (top N)",
            "Tytuł",
            "Etykieta osi X",
            "Etykieta osi Y",
        ]
        for index, label in enumerate(order, start=1):
            self._rows[label].grid(
                row=index, column=0, sticky="ew", padx=4, pady=(0, 8)
            )

    def _on_type_change(self, selected: str) -> None:
        chart_type = CHART_LABELS.get(selected, ChartType.HISTOGRAM)
        self._current_type = chart_type
        self._update_visibility(chart_type)
        self._update_column_options(chart_type)

    def _update_visibility(self, chart_type: ChartType) -> None:
        visible = {
            ChartType.HISTOGRAM: {"Kolumna X", "Liczba przedziałów"},
            ChartType.SCATTER: {
                "Kolumna X",
                "Kolumna Y",
                "Grupowanie (opcjonalnie)",
            },
            ChartType.BOX: {"Kolumna X", "Grupowanie (opcjonalnie)"},
            ChartType.BAR: {
                "Kolumna X",
                "Kolumna Y",
                "Agregacja",
                "Liczba kategorii (top N)",
            },
            ChartType.CORRELATION: set(),
        }[chart_type]
        visible |= {"Typ wykresu", "Tytuł"}
        if chart_type is not ChartType.CORRELATION:
            visible |= {"Etykieta osi X", "Etykieta osi Y"}
        for label, row in self._rows.items():
            if label in visible:
                row.grid()
            else:
                row.grid_remove()

    # ------------------------------------------------------------------
    # Opcje kolumn
    # ------------------------------------------------------------------
    def _column_lists(self) -> tuple[list[str], list[str]]:
        dataframe = self.app.dataframe
        if dataframe is None:
            return [], []
        numeric: list[str] = []
        categorical: list[str] = []
        for column in dataframe.columns:
            series = dataframe[column]
            if pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(
                series
            ):
                numeric.append(str(column))
            else:
                categorical.append(str(column))
        return numeric, categorical

    @staticmethod
    def _set_menu(menu: ctk.CTkOptionMenu, values: list[str], fallback: str) -> None:
        usable = values or [fallback]
        current = menu.get()
        menu.configure(values=usable)
        menu.set(current if current in usable else usable[0])

    def _update_column_options(self, chart_type: ChartType) -> None:
        numeric, categorical = self._column_lists()
        if chart_type is ChartType.HISTOGRAM:
            self._set_menu(self._x_menu, numeric, "Brak kolumn numerycznych")
        elif chart_type is ChartType.SCATTER:
            self._set_menu(self._x_menu, numeric, "Brak kolumn numerycznych")
            self._set_menu(self._y_menu, numeric, "Brak kolumn numerycznych")
            self._set_menu(self._hue_menu, [NO_VALUE, *categorical], NO_VALUE)
        elif chart_type is ChartType.BOX:
            self._set_menu(self._x_menu, numeric, "Brak kolumn numerycznych")
            self._set_menu(self._hue_menu, [NO_VALUE, *categorical], NO_VALUE)
        elif chart_type is ChartType.BAR:
            self._set_menu(self._x_menu, categorical, "Brak kolumn kategorycznych")
            self._set_menu(
                self._y_menu, [NO_AGGREGATION, *numeric], NO_AGGREGATION
            )

    # ------------------------------------------------------------------
    # Generowanie
    # ------------------------------------------------------------------
    def _generate(self) -> None:
        if not self.require_dataset():
            return
        dataframe = self.app.dataframe
        if dataframe is None:
            return
        chart_type = self._current_type
        try:
            bins = int(self._bins_entry.get().strip() or DEFAULT_BINS)
            top_n = int(self._top_entry.get().strip() or DEFAULT_TOP_N)
        except ValueError:
            self.app.show_error(
                "Liczba przedziałów i liczba kategorii muszą być liczbami całkowitymi."
            )
            return
        if not MIN_BINS <= bins <= MAX_BINS:
            self.app.show_error(
                f"Liczba przedziałów musi mieścić się w zakresie {MIN_BINS}–{MAX_BINS}."
            )
            return
        if not 1 <= top_n <= MAX_TOP_N:
            self.app.show_error(
                f"Liczba kategorii musi mieścić się w zakresie 1–{MAX_TOP_N}."
            )
            return

        aggregation = AGGREGATION_LABELS.get(
            self._aggregation_menu.get(), "count"
        )
        x: str | None = None
        y: str | None = None
        hue: str | None = None
        if chart_type is not ChartType.CORRELATION:
            x = self._x_menu.get()
        if chart_type in {ChartType.SCATTER, ChartType.BAR}:
            y = self._y_menu.get()
        if chart_type in {ChartType.SCATTER, ChartType.BOX}:
            selected_hue = self._hue_menu.get()
            hue = None if selected_hue == NO_VALUE else selected_hue
        if chart_type is ChartType.BAR:
            if aggregation == "count" or y == NO_AGGREGATION:
                y = None

        spec = ChartSpec(
            chart_type=chart_type,
            x=x,
            y=y,
            hue=hue,
            title=self._title_entry.get(),
            x_label=self._xlabel_entry.get(),
            y_label=self._ylabel_entry.get(),
            bins=bins,
            aggregation=aggregation,
            top_n=top_n,
        )
        try:
            figure = self._factory.create(dataframe, spec)
            description = self._factory.describe(dataframe, spec)
        except DataQualityError as error:
            self.app.show_error(str(error))
            return
        except Exception as error:  # noqa: BLE001 - granica warstwy GUI
            self.handle_error(error)
            return

        self._spec = spec
        self._chart_canvas.show_figure(figure)
        self._description.configure(
            text=description, text_color=COLORS["text"]
        )
        for button in self._export_buttons:
            button.configure(state="normal")
        self._status.configure(
            text="Wykres wygenerowany. Możesz go wyeksportować lub zmienić konfigurację.",
            text_color=COLORS["success"],
        )
        self.app.notify(f"Wygenerowano wykres: {chart_type.label}.", "success")

    # ------------------------------------------------------------------
    # Eksport
    # ------------------------------------------------------------------
    def _export(self, extension: str) -> None:
        if self._chart_canvas.figure is None:
            self.app.notify("Najpierw wygeneruj wykres.", "warning")
            return
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        default_name = f"wykres_{self._current_type.value}.{extension}"
        path = filedialog.asksaveasfilename(
            title="Eksport wykresu",
            initialdir=str(OUTPUTS_DIR),
            initialfile=default_name,
            defaultextension=f".{extension}",
            filetypes=[
                (f"Plik {extension.upper()}", f"*.{extension}"),
                ("Wszystkie pliki", "*.*"),
            ],
        )
        if not path:
            return
        try:
            self._exporter.export(self._chart_canvas.figure, path)
        except DataQualityError as error:
            self.app.show_error(str(error))
            return
        self.app.notify(f"Zapisano wykres do pliku: {path}", "success")

    # ------------------------------------------------------------------
    # Odświeżanie
    # ------------------------------------------------------------------
    def refresh(self) -> None:
        self._layout_rows()
        if not self.app.has_dataset:
            self._chart_canvas.clear()
            self._description.configure(
                text="Opis wykresu pojawi się po jego wygenerowaniu.",
                text_color=COLORS["secondary_text"],
            )
            self._status.configure(
                text="Wczytaj zbiór danych, aby tworzyć wykresy.",
                text_color=COLORS["secondary_text"],
            )
            for button in self._export_buttons:
                button.configure(state="disabled")
            self._spec = None
            self._update_visibility(self._current_type)
            return

        self._chart_canvas.clear()
        self._spec = None
        for button in self._export_buttons:
            button.configure(state="disabled")
        self._description.configure(
            text="Opis wykresu pojawi się po jego wygenerowaniu.",
            text_color=COLORS["secondary_text"],
        )
        self._status.configure(
            text="Wybierz typ wykresu i kolumny.",
            text_color=COLORS["secondary_text"],
        )
        self._update_visibility(self._current_type)
        self._update_column_options(self._current_type)


__all__ = ["VisualizationView"]
