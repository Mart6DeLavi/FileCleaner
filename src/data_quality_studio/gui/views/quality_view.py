"""Widok jakości danych: walidacja zakresu i detekcja wartości odstających."""

from __future__ import annotations

import customtkinter as ctk

from ...config import COLORS, IQR_FACTOR
from ...core.outlier_detector import IQRDetector, IQRResult, OutlierHandler
from ...core.quality_rules import RangeValidator
from ...utils.exceptions import DataQualityError
from ...utils.validators import validate_range
from ..components.data_table import DataTable
from ..theme import ui_font
from .base_view import BaseView


class QualityView(BaseView):
    """Reguły jakości: zakres wartości oraz metoda IQR."""

    view_key = "quality"
    view_title = "Jakość danych"
    view_subtitle = (
        "Definiuj reguły walidacji i wykrywaj wartości odstające. "
        "Detekcja nigdy nie modyfikuje danych bez wyraźnej decyzji użytkownika."
    )

    def _build_body(self) -> None:
        self._outlier_result: IQRResult | None = None
        self._range_result = None

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1, uniform="quality")
        body.grid_columnconfigure(1, weight=1, uniform="quality")
        body.grid_rowconfigure(0, weight=1)

        self._build_range_card(body)
        self._build_outlier_card(body)

    # ------------------------------------------------------------------
    # Walidacja zakresu
    # ------------------------------------------------------------------
    def _build_range_card(self, parent: ctk.CTkFrame) -> None:
        card, inner = self.make_card(
            parent,
            "Walidacja zakresu wartości",
            "Wybierz kolumnę numeryczną i dopuszczalny przedział. "
            "Walidacja tylko raportuje naruszenia – nie zmienia danych.",
        )
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        inner.grid_columnconfigure(1, weight=1)
        inner.grid_rowconfigure(5, weight=1)

        ctk.CTkLabel(
            inner,
            text="Kolumna:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        self._range_column = ctk.CTkOptionMenu(
            inner,
            values=["—"],
            height=32,
            corner_radius=7,
            font=ui_font(11),
            dropdown_font=ui_font(11),
            fg_color=COLORS["secondary_background"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            command=self._on_range_column_change,
        )
        self._range_column.grid(row=0, column=1, sticky="ew", pady=4)

        bounds = ctk.CTkFrame(inner, fg_color="transparent")
        bounds.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 4))
        bounds.grid_columnconfigure(1, weight=1)
        bounds.grid_columnconfigure(3, weight=1)
        ctk.CTkLabel(
            bounds,
            text="Minimum:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).grid(row=0, column=0, padx=(0, 6))
        self._range_min = ctk.CTkEntry(
            bounds,
            height=32,
            corner_radius=7,
            font=ui_font(11),
            fg_color=COLORS["input"],
            border_color=COLORS["border"],
            placeholder_text="np. 0",
        )
        self._range_min.grid(row=0, column=1, sticky="ew", padx=(0, 16))
        ctk.CTkLabel(
            bounds,
            text="Maksimum:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).grid(row=0, column=2, padx=(0, 6))
        self._range_max = ctk.CTkEntry(
            bounds,
            height=32,
            corner_radius=7,
            font=ui_font(11),
            fg_color=COLORS["input"],
            border_color=COLORS["border"],
            placeholder_text="np. 100",
        )
        self._range_max.grid(row=0, column=3, sticky="ew")

        ctk.CTkButton(
            inner,
            text="Waliduj zakres",
            height=34,
            corner_radius=7,
            font=ui_font(11, "bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._validate_range,
        ).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 6))

        self._range_summary = ctk.CTkLabel(
            inner,
            text="Nie przeprowadzono walidacji.",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
            anchor="w",
            justify="left",
            wraplength=520,
        )
        self._range_summary.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 4))

        metrics = ctk.CTkFrame(inner, fg_color="transparent")
        metrics.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(4, 6))
        for index in range(2):
            metrics.grid_columnconfigure(index, weight=1)
        self._range_metrics = {
            "valid": _metric(metrics, 0, 0, "Poprawne"),
            "invalid": _metric(metrics, 0, 1, "Niepoprawne"),
            "below": _metric(metrics, 1, 0, "Poniżej minimum"),
            "above": _metric(metrics, 1, 1, "Powyżej maksimum"),
            "missing": _metric(metrics, 2, 0, "Braki pominięte"),
            "bounds": _metric(metrics, 2, 1, "Zakres"),
        }

        ctk.CTkLabel(
            inner,
            text="Rekordy naruszające regułę:",
            font=ui_font(10, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        ).grid(row=5, column=0, columnspan=2, sticky="w", pady=(2, 2))
        self._invalid_table = DataTable(inner, height=7)
        self._invalid_table.grid(row=6, column=0, columnspan=2, sticky="nsew")
        inner.grid_rowconfigure(6, weight=1)

    def _on_range_column_change(self, column: str) -> None:
        dataframe = self.app.dataframe
        if dataframe is None or column not in dataframe.columns:
            return
        try:
            import pandas as pd

            numeric = pd.to_numeric(dataframe[column], errors="coerce").dropna()
            if numeric.empty:
                return
            self._range_min.delete(0, "end")
            self._range_min.insert(0, f"{numeric.min():g}")
            self._range_max.delete(0, "end")
            self._range_max.insert(0, f"{numeric.max():g}")
        except Exception:  # noqa: BLE001 - wyłącznie podpowiedź w formularzu
            return

    def _validate_range(self) -> None:
        if not self.require_dataset() or self.app.session is None:
            return
        column = self._range_column.get()
        try:
            low, high = validate_range(self._range_min.get(), self._range_max.get())
            result = RangeValidator().validate(
                self.app.session.dataframe, column, low, high
            )
        except DataQualityError as error:
            self.app.show_error(str(error))
            return

        self._range_result = result
        self._range_metrics["valid"].configure(text=str(result.valid_count))
        self._range_metrics["invalid"].configure(text=str(result.invalid_count))
        self._range_metrics["below"].configure(text=str(result.below_count))
        self._range_metrics["above"].configure(text=str(result.above_count))
        self._range_metrics["missing"].configure(text=str(result.missing_count))
        self._range_metrics["bounds"].configure(text=f"{low:g} … {high:g}")
        if result.invalid_count:
            self._range_summary.configure(
                text=(
                    f"Wykryto {result.invalid_count} wartości poza zakresem "
                    f"[{low:g}, {high:g}] w kolumnie „{column}”."
                ),
                text_color=COLORS["warning"],
            )
            invalid_rows = RangeValidator().invalid_rows(
                self.app.session.dataframe, result
            ).head(100)
            self._invalid_table.set_dataframe(invalid_rows, include_index=True)
        else:
            self._range_summary.configure(
                text=(
                    f"Wszystkie {result.valid_count} wartości kolumny „{column}” "
                    f"mieszczą się w zakresie [{low:g}, {high:g}]."
                ),
                text_color=COLORS["success"],
            )
            self._invalid_table.set_rows([], [], empty_message="Brak naruszeń zakresu.")
        self.app.notify(f"Walidacja zakończona: {result.invalid_count} naruszeń.", "info")

    # ------------------------------------------------------------------
    # Wartości odstające
    # ------------------------------------------------------------------
    def _build_outlier_card(self, parent: ctk.CTkFrame) -> None:
        card, inner = self.make_card(
            parent,
            "Wartości odstające (IQR)",
            "IQR = Q3 − Q1. Granice: Q1 − 1.5·IQR oraz Q3 + 1.5·IQR. "
            "O outlierach decyduje użytkownik.",
        )
        card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        inner.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            inner,
            text="Kolumna:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        self._outlier_column = ctk.CTkOptionMenu(
            inner,
            values=["—"],
            height=32,
            corner_radius=7,
            font=ui_font(11),
            dropdown_font=ui_font(11),
            fg_color=COLORS["secondary_background"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
        )
        self._outlier_column.grid(row=0, column=1, sticky="ew", pady=4)

        factor_frame = ctk.CTkFrame(inner, fg_color="transparent")
        factor_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 4))
        ctk.CTkLabel(
            factor_frame,
            text="Mnożnik IQR:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).pack(side="left", padx=(0, 8))
        self._factor_entry = ctk.CTkEntry(
            factor_frame,
            width=90,
            height=32,
            corner_radius=7,
            font=ui_font(11),
            fg_color=COLORS["input"],
            border_color=COLORS["border"],
        )
        self._factor_entry.insert(0, str(IQR_FACTOR))
        self._factor_entry.pack(side="left", padx=(0, 16))
        ctk.CTkButton(
            factor_frame,
            text="Wykryj outliery",
            height=32,
            corner_radius=7,
            font=ui_font(11, "bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._detect_outliers,
        ).pack(side="left", fill="x", expand=True)

        metrics = ctk.CTkFrame(inner, fg_color="transparent")
        metrics.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 4))
        for index in range(2):
            metrics.grid_columnconfigure(index, weight=1)
        self._outlier_metrics = {
            "q1": _metric(metrics, 0, 0, "Q1"),
            "q3": _metric(metrics, 0, 1, "Q3"),
            "iqr": _metric(metrics, 1, 0, "IQR"),
            "count": _metric(metrics, 1, 1, "Liczba outlierów"),
            "lower": _metric(metrics, 2, 0, "Dolna granica"),
            "upper": _metric(metrics, 2, 1, "Górna granica"),
        }

        self._outlier_status = ctk.CTkLabel(
            inner,
            text="Nie przeprowadzono detekcji.",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
            anchor="w",
            justify="left",
            wraplength=520,
        )
        self._outlier_status.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(4, 8))

        actions = ctk.CTkFrame(inner, fg_color="transparent")
        actions.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(4, 2))
        for index in range(2):
            actions.grid_columnconfigure(index, weight=1)
        self._action_buttons: list[ctk.CTkButton] = []
        definitions = (
            ("Oznacz outlierów", COLORS["accent"], lambda: self._apply_outlier("mark"), 0, 0),
            ("Usuń wiersze", COLORS["error"], lambda: self._apply_outlier("remove"), 0, 1),
            ("Przytnij wartości", COLORS["secondary_accent"], lambda: self._apply_outlier("clip"), 1, 0),
            ("Pozostaw bez zmian", COLORS["card_hover"], self._keep_outliers, 1, 1),
        )
        for text, color, command, row, column in definitions:
            button = ctk.CTkButton(
                actions,
                text=text,
                height=32,
                corner_radius=7,
                font=ui_font(11),
                fg_color=color,
                hover_color=COLORS["card_hover"],
                command=command,
                state="disabled",
                text_color=COLORS["text"],
            )
            button.grid(
                row=row,
                column=column,
                sticky="ew",
                padx=(0 if column == 0 else 5, 0),
                pady=3,
            )
            self._action_buttons.append(button)

        ctk.CTkLabel(
            inner,
            text=(
                "Oznaczenie dodaje kolumnę logiczną is_outlier. Usunięcie wymaga "
                "potwierdzenia. Przytnięcie (winsoryzacja) zastępuje wartości granicami IQR."
            ),
            font=ui_font(10),
            text_color=COLORS["secondary_text"],
            anchor="w",
            justify="left",
            wraplength=520,
        ).grid(row=5, column=0, columnspan=2, sticky="ew", pady=(6, 2))

    def _detect_outliers(self) -> None:
        if not self.require_dataset() or self.app.session is None:
            return
        column = self._outlier_column.get()
        try:
            factor = float(self._factor_entry.get().replace(",", "."))
            if factor <= 0:
                raise ValueError
            result = IQRDetector(factor).detect(self.app.session.dataframe, column)
        except (ValueError, DataQualityError) as error:
            if isinstance(error, DataQualityError):
                self.app.show_error(str(error))
            else:
                self.app.show_error("Mnożnik IQR musi być liczbą dodatnią.")
            return

        self._outlier_result = result
        self._outlier_metrics["q1"].configure(text=f"{result.q1:.4g}")
        self._outlier_metrics["q3"].configure(text=f"{result.q3:.4g}")
        self._outlier_metrics["iqr"].configure(text=f"{result.iqr:.4g}")
        self._outlier_metrics["count"].configure(text=str(result.outlier_count))
        self._outlier_metrics["lower"].configure(text=f"{result.lower_bound:.4g}")
        self._outlier_metrics["upper"].configure(text=f"{result.upper_bound:.4g}")
        if result.is_constant:
            self._outlier_status.configure(
                text="Kolumna jest stała (IQR = 0) – nie ma wartości odstających.",
                text_color=COLORS["warning"],
            )
        elif result.outlier_count:
            self._outlier_status.configure(
                text=(
                    f"Wykryto {result.outlier_count} wartości odstających "
                    f"({result.outlier_pct:.1f}% wartości) w kolumnie „{column}”. "
                    "Wybierz sposób postępowania."
                ),
                text_color=COLORS["warning"],
            )
        else:
            self._outlier_status.configure(
                text=f"Nie wykryto wartości odstających w kolumnie „{column}”.",
                text_color=COLORS["success"],
            )
        state = "normal"
        for button in self._action_buttons:
            button.configure(state=state)
        self.app.notify(
            f"Detekcja IQR: {result.outlier_count} wartości odstających.", "info"
        )

    def _apply_outlier(self, action: str) -> None:
        if self.app.session is None or self._outlier_result is None:
            self.app.notify("Najpierw wykryj wartości odstające.", "warning")
            return
        result = self._outlier_result
        if action == "remove" and not self.app.confirm(
            "Usuwanie wartości odstających",
            f"Usunąć {result.outlier_count} wierszy zawierających wartości odstające "
            f"w kolumnie „{result.column}”? Operacja zostanie zapisana w historii.",
        ):
            return
        dataframe = self.app.session.dataframe
        if action == "mark":
            cleaning = OutlierHandler.mark(dataframe, result)
        elif action == "remove":
            cleaning = OutlierHandler.remove(dataframe, result)
        else:
            cleaning = OutlierHandler.clip(dataframe, result)
        try:
            self.app.session.apply(cleaning)
        except DataQualityError as error:
            self.app.show_error(str(error))
            return
        self._outlier_result = None
        self.app.notify(cleaning.summary(), "success")
        self.app.dataset_changed()

    def _keep_outliers(self) -> None:
        self.app.notify(
            "Wartości odstające pozostawiono bez zmian. Zbiór danych nie został zmodyfikowany.",
            "info",
        )
        self._outlier_result = None
        for button in self._action_buttons:
            button.configure(state="disabled")

    # ------------------------------------------------------------------
    # Odświeżanie
    # ------------------------------------------------------------------
    def refresh(self) -> None:
        self._outlier_result = None
        self._range_result = None
        for button in self._action_buttons:
            button.configure(state="disabled")
        for label in self._outlier_metrics.values():
            label.configure(text="—")
        for label in self._range_metrics.values():
            label.configure(text="—")
        self._outlier_status.configure(
            text="Nie przeprowadzono detekcji.", text_color=COLORS["secondary_text"]
        )
        self._range_summary.configure(
            text="Nie przeprowadzono walidacji.", text_color=COLORS["secondary_text"]
        )
        self._invalid_table.set_rows([], [])

        if not self.app.has_dataset:
            self._range_column.configure(values=["—"])
            self._range_column.set("—")
            self._outlier_column.configure(values=["—"])
            self._outlier_column.set("—")
            return

        dataframe = self.app.dataframe
        if dataframe is None:
            return
        import pandas as pd

        numeric = [
            str(column)
            for column in dataframe.columns
            if pd.api.types.is_numeric_dtype(dataframe[column])
            and not pd.api.types.is_bool_dtype(dataframe[column])
        ]
        values = numeric or ["Brak kolumn numerycznych"]
        for menu in (self._range_column, self._outlier_column):
            current = menu.get()
            menu.configure(values=values)
            menu.set(current if current in values else values[0])


def _metric(
    parent: ctk.CTkFrame, row: int, column: int, label: str
) -> ctk.CTkLabel:
    frame = ctk.CTkFrame(
        parent,
        fg_color=COLORS["input"],
        corner_radius=7,
        border_width=1,
        border_color=COLORS["border"],
    )
    frame.grid(
        row=row,
        column=column,
        sticky="ew",
        padx=(0 if column == 0 else 4, 0),
        pady=3,
    )
    frame.grid_columnconfigure(0, weight=1)
    ctk.CTkLabel(
        frame,
        text=label,
        font=ui_font(9),
        text_color=COLORS["secondary_text"],
        anchor="w",
    ).grid(row=0, column=0, sticky="w", padx=9, pady=(5, 0))
    value = ctk.CTkLabel(
        frame,
        text="—",
        font=ui_font(14, "bold"),
        text_color=COLORS["text"],
        anchor="w",
    )
    value.grid(row=1, column=0, sticky="w", padx=9, pady=(0, 5))
    return value


__all__ = ["QualityView"]
