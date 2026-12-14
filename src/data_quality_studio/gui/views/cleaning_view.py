"""Widok czyszczenia danych."""

from __future__ import annotations

import customtkinter as ctk
import pandas as pd

from ...config import COLORS, IQR_FACTOR
from ...core.cleaner import DataCleaner
from ...core.quality_rules import DuplicateDetector
from ...utils.exceptions import DataQualityError
from ..components.data_table import DataTable
from ..theme import ui_font
from .base_view import BaseView

MISSING_ACTIONS: dict[str, str] = {
    "Wypełnij średnią": "mean",
    "Wypełnij medianą": "median",
    "Wypełnij dominantą": "mode",
    "Wypełnij stałą wartością": "constant",
    "Usuń wiersze z brakami": "remove_rows",
    "Usuń kolumny z brakami": "remove_columns",
}

INVALID_POLICIES: dict[str, str] = {
    "Zamień niepoprawne na braki (NaN)": "to_nan",
    "Pozostaw niepoprawne bez zmian": "keep",
}

OUTLIER_ACTIONS: dict[str, str] = {
    "Oznacz kolumną is_outlier": "mark",
    "Usuń wiersze z outlierami": "remove",
    "Przytnij wartości do granic IQR": "clip",
}


class CleaningView(BaseView):
    """Operacje czyszczenia z pełną kontrolą użytkownika i historią zmian."""

    view_key = "cleaning"
    view_title = "Czyszczenie danych"
    view_subtitle = (
        "Uzupełniaj braki, usuwaj duplikaty, konwertuj wartości i obsługuj "
        "outliery. Każda operacja jest zapisywana w historii, a dane źródłowe "
        "można w każdej chwili przywrócić."
    )

    def _build_body(self) -> None:
        self._cleaner = DataCleaner()
        self._scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0
        )
        self._scroll.grid(row=1, column=0, sticky="nsew")
        self._scroll.grid_columnconfigure(0, weight=1)

        self._build_status_card()
        self._build_missing_card()
        self._build_duplicates_card()
        self._build_conversion_card()
        self._build_outlier_card()
        self._build_reset_card()

    # ------------------------------------------------------------------
    # Karty
    # ------------------------------------------------------------------
    def _build_status_card(self) -> None:
        card, inner = self.make_card(
            self._scroll,
            "Ostatnia operacja",
            "Komunikat potwierdzający wykonaną zmianę wraz z liczbą zmienionych rekordów.",
        )
        card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self._status_label = ctk.CTkLabel(
            inner,
            text="Nie wykonano jeszcze żadnej operacji w tej sesji.",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
            anchor="w",
            justify="left",
            wraplength=1000,
        )
        self._status_label.pack(fill="x")
        self._history_label = ctk.CTkLabel(
            inner,
            text="Liczba operacji w historii: 0",
            font=ui_font(10),
            text_color=COLORS["secondary_text"],
            anchor="w",
        )
        self._history_label.pack(fill="x", pady=(4, 0))

    def _build_missing_card(self) -> None:
        card, inner = self.make_card(
            self._scroll,
            "Braki danych",
            "Wypełnianie średnią i medianą wymaga kolumny numerycznej. "
            "Usuwanie kolumn usuwa te, które zawierają jakiekolwiek braki.",
        )
        card.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        inner.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            inner,
            text="Kolumna:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        self._missing_column = ctk.CTkOptionMenu(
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
        self._missing_column.grid(row=0, column=1, sticky="ew", pady=4)

        ctk.CTkLabel(
            inner,
            text="Operacja:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        self._missing_action = ctk.CTkOptionMenu(
            inner,
            values=list(MISSING_ACTIONS),
            height=32,
            corner_radius=7,
            font=ui_font(11),
            dropdown_font=ui_font(11),
            fg_color=COLORS["secondary_background"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            command=lambda _value: self._update_missing_controls(),
        )
        self._missing_action.set("Wypełnij medianą")
        self._missing_action.grid(row=1, column=1, sticky="ew", pady=4)

        self._constant_frame = ctk.CTkFrame(inner, fg_color="transparent")
        self._constant_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=4)
        self._constant_frame.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(
            self._constant_frame,
            text="Wartość stała:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).grid(row=0, column=0, padx=(0, 8))
        self._constant_entry = ctk.CTkEntry(
            self._constant_frame,
            height=32,
            corner_radius=7,
            font=ui_font(11),
            fg_color=COLORS["input"],
            border_color=COLORS["border"],
            placeholder_text="np. 0 lub „brak danych”",
        )
        self._constant_entry.grid(row=0, column=1, sticky="ew")
        self._constant_entry.configure(state="disabled")

        ctk.CTkButton(
            inner,
            text="Wykonaj operację",
            height=34,
            corner_radius=7,
            font=ui_font(11, "bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._handle_missing,
        ).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 2))
        self._update_missing_controls()

    def _build_duplicates_card(self) -> None:
        card, inner = self.make_card(
            self._scroll,
            "Duplikaty wierszy",
            "Tabela prezentuje wszystkie wystąpienia rekordów, które powtarzają się "
            "w całości. Usunięcie usuwa kolejne wystąpienia i wymaga potwierdzenia.",
        )
        card.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        inner.grid_columnconfigure(0, weight=1)
        inner.grid_rowconfigure(1, weight=1)

        self._duplicate_label = ctk.CTkLabel(
            inner,
            text="Liczba duplikatów: —",
            font=ui_font(12, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        self._duplicate_label.grid(row=0, column=0, sticky="w", pady=(0, 6))

        self._duplicate_table = DataTable(inner, height=6)
        self._duplicate_table.grid(row=1, column=0, sticky="nsew", pady=(0, 6))

        self._remove_duplicates_button = ctk.CTkButton(
            inner,
            text="Usuń duplikaty",
            height=34,
            corner_radius=7,
            font=ui_font(11, "bold"),
            fg_color=COLORS["error"],
            hover_color="#DC2626",
            command=self._handle_remove_duplicates,
            state="disabled",
        )
        self._remove_duplicates_button.grid(row=2, column=0, sticky="ew")

    def _build_conversion_card(self) -> None:
        card, inner = self.make_card(
            self._scroll,
            "Konwersja wartości na liczby",
            "Przydatna, gdy kolumna liczbowa została wczytana jako tekst "
            "(np. z powodu pojedynczych błędnych wpisów).",
        )
        card.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        inner.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            inner,
            text="Kolumna:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        self._conversion_column = ctk.CTkOptionMenu(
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
        self._conversion_column.grid(row=0, column=1, sticky="ew", pady=4)

        ctk.CTkLabel(
            inner,
            text="Niepoprawne wartości:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        self._conversion_policy = ctk.CTkOptionMenu(
            inner,
            values=list(INVALID_POLICIES),
            height=32,
            corner_radius=7,
            font=ui_font(11),
            dropdown_font=ui_font(11),
            fg_color=COLORS["secondary_background"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
        )
        self._conversion_policy.grid(row=1, column=1, sticky="ew", pady=4)

        ctk.CTkButton(
            inner,
            text="Konwertuj kolumnę",
            height=34,
            corner_radius=7,
            font=ui_font(11, "bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._handle_conversion,
        ).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 2))

    def _build_outlier_card(self) -> None:
        card, inner = self.make_card(
            self._scroll,
            "Wartości odstające",
            "Metoda IQR z konfigurowalnym mnożnikiem. Usuwanie wierszy wymaga potwierdzenia.",
        )
        card.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        inner.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            inner,
            text="Kolumna:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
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

        ctk.CTkLabel(
            inner,
            text="Akcja:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        self._outlier_action = ctk.CTkOptionMenu(
            inner,
            values=list(OUTLIER_ACTIONS),
            height=32,
            corner_radius=7,
            font=ui_font(11),
            dropdown_font=ui_font(11),
            fg_color=COLORS["secondary_background"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
        )
        self._outlier_action.grid(row=1, column=1, sticky="ew", pady=4)

        factor_frame = ctk.CTkFrame(inner, fg_color="transparent")
        factor_frame.grid(row=2, column=0, columnspan=2, sticky="w", pady=4)
        ctk.CTkLabel(
            factor_frame,
            text="Mnożnik IQR:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).pack(side="left", padx=(0, 8))
        self._factor_entry = ctk.CTkEntry(
            factor_frame,
            width=100,
            height=32,
            corner_radius=7,
            font=ui_font(11),
            fg_color=COLORS["input"],
            border_color=COLORS["border"],
        )
        self._factor_entry.insert(0, str(IQR_FACTOR))
        self._factor_entry.pack(side="left")

        ctk.CTkButton(
            inner,
            text="Wykonaj akcję",
            height=34,
            corner_radius=7,
            font=ui_font(11, "bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._handle_outliers,
        ).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 2))

    def _build_reset_card(self) -> None:
        card, inner = self.make_card(
            self._scroll,
            "Przywracanie danych źródłowych",
            "Reset odtwarza dokładnie ten zbiór, który został wczytany z pliku, "
            "i czyści zmiany robocze. Historia operacji zostaje zachowana.",
        )
        card.grid(row=5, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkButton(
            inner,
            text="Przywróć dane źródłowe",
            height=36,
            corner_radius=7,
            font=ui_font(11, "bold"),
            fg_color=COLORS["warning"],
            hover_color="#D97706",
            text_color=COLORS["background"],
            command=self.app.reset_dataset,
        ).pack(fill="x")

    # ------------------------------------------------------------------
    # Braki
    # ------------------------------------------------------------------
    def _update_missing_controls(self) -> None:
        action = MISSING_ACTIONS.get(self._missing_action.get(), "median")
        if action == "constant":
            self._constant_entry.configure(state="normal")
        else:
            self._constant_entry.configure(state="disabled")
        state = "disabled" if action in {"remove_rows", "remove_columns"} else "normal"
        self._missing_column.configure(state=state)

    def _handle_missing(self) -> None:
        if not self.require_dataset() or self.app.session is None:
            return
        dataframe = self.app.session.dataframe
        action = MISSING_ACTIONS.get(self._missing_action.get(), "median")
        column = self._missing_column.get()
        try:
            if action == "remove_rows":
                result = self._cleaner.remove_missing_rows(dataframe)
                if result.affected_rows and not self.app.confirm(
                    "Usuwanie wierszy z brakami",
                    f"Usunąć {result.affected_rows} wierszy zawierających brakujące "
                    "wartości? Operacja zostanie zapisana w historii.",
                ):
                    return
            elif action == "remove_columns":
                result = self._cleaner.remove_missing_columns(dataframe)
                if result.affected_columns and not self.app.confirm(
                    "Usuwanie kolumn z brakami",
                    "Usunąć kolumny z brakami: "
                    + ", ".join(result.affected_columns)
                    + "?",
                ):
                    return
            else:
                constant = self._constant_entry.get() if action == "constant" else None
                result = self._cleaner.fill_missing(
                    dataframe, column, action, constant=constant
                )
        except DataQualityError as error:
            self.app.show_error(str(error))
            return
        except Exception as error:  # noqa: BLE001
            self.handle_error(error)
            return
        self._apply_result(result)

    # ------------------------------------------------------------------
    # Duplikaty
    # ------------------------------------------------------------------
    def _handle_remove_duplicates(self) -> None:
        if not self.require_dataset() or self.app.session is None:
            return
        dataframe = self.app.session.dataframe
        try:
            result = self._cleaner.remove_duplicates(dataframe)
        except DataQualityError as error:
            self.app.show_error(str(error))
            return
        if not result.affected_rows:
            self.app.notify("Zbiór nie zawiera duplikatów.", "info")
            return
        if not self.app.confirm(
            "Usuwanie duplikatów",
            f"Usunąć {result.affected_rows} duplikatów wierszy? "
            "Operacja zostanie zapisana w historii.",
        ):
            return
        self._apply_result(result)

    # ------------------------------------------------------------------
    # Konwersja
    # ------------------------------------------------------------------
    def _handle_conversion(self) -> None:
        if not self.require_dataset() or self.app.session is None:
            return
        column = self._conversion_column.get()
        policy = INVALID_POLICIES.get(self._conversion_policy.get(), "to_nan")
        try:
            result = self._cleaner.convert_to_numeric(
                self.app.session.dataframe, column, invalid_policy=policy
            )
        except DataQualityError as error:
            self.app.show_error(str(error))
            return
        self._apply_result(result)

    # ------------------------------------------------------------------
    # Outliery
    # ------------------------------------------------------------------
    def _handle_outliers(self) -> None:
        if not self.require_dataset() or self.app.session is None:
            return
        column = self._outlier_column.get()
        action = OUTLIER_ACTIONS.get(self._outlier_action.get(), "mark")
        try:
            factor = float(self._factor_entry.get().replace(",", "."))
            if factor <= 0:
                raise ValueError
        except ValueError:
            self.app.show_error("Mnożnik IQR musi być liczbą dodatnią.")
            return
        try:
            result = self._cleaner.handle_outliers(
                self.app.session.dataframe, column, action, factor=factor
            )
            if action == "remove" and result.affected_rows:
                if not self.app.confirm(
                    "Usuwanie wartości odstających",
                    f"Usunąć {result.affected_rows} wierszy z wartościami odstającymi "
                    f"w kolumnie „{column}”?",
                ):
                    return
            if action == "clip" and result.affected_values and not self.app.confirm(
                "Przycinanie wartości odstających",
                f"Przytnąć {result.affected_values} wartości w kolumnie „{column}” "
                "do granic IQR?",
            ):
                return
        except DataQualityError as error:
            self.app.show_error(str(error))
            return
        self._apply_result(result)

    # ------------------------------------------------------------------
    # Wspólne
    # ------------------------------------------------------------------
    def _apply_result(self, result: object) -> None:
        if self.app.session is None:
            return
        self.app.session.apply(result)  # type: ignore[arg-type]
        message = result.summary()  # type: ignore[attr-defined]
        self.app.last_operation_message = message
        self.app.notify(message, "success")
        self.app.dataset_changed()

    # ------------------------------------------------------------------
    # Odświeżanie
    # ------------------------------------------------------------------
    def refresh(self) -> None:
        if self.app.session is None:
            self._status_label.configure(
                text="Brak wczytanego zbioru danych.",
                text_color=COLORS["secondary_text"],
            )
            self._history_label.configure(text="Liczba operacji w historii: 0")
            self._duplicate_label.configure(text="Liczba duplikatów: —")
            self._duplicate_table.set_rows([], [])
            self._remove_duplicates_button.configure(state="disabled")
            for menu in (
                self._missing_column,
                self._conversion_column,
                self._outlier_column,
            ):
                menu.configure(values=["—"])
                menu.set("—")
            return

        dataframe = self.app.session.dataframe
        columns = [str(column) for column in dataframe.columns]
        numeric = [
            str(column)
            for column in dataframe.columns
            if pd.api.types.is_numeric_dtype(dataframe[column])
            and not pd.api.types.is_bool_dtype(dataframe[column])
        ]
        for menu, values in (
            (self._missing_column, columns),
            (self._conversion_column, columns),
            (self._outlier_column, numeric),
        ):
            current = menu.get()
            usable = values or ["Brak kolumn"]
            menu.configure(values=usable)
            menu.set(current if current in usable else usable[0])

        message = getattr(self.app, "last_operation_message", None)
        if message:
            self._status_label.configure(text=message, text_color=COLORS["success"])
        else:
            self._status_label.configure(
                text="Nie wykonano jeszcze żadnej operacji w tej sesji.",
                text_color=COLORS["secondary_text"],
            )
        self._history_label.configure(
            text=f"Liczba operacji w historii: {len(self.app.session.audit)}"
        )

        duplicates = DuplicateDetector.count(dataframe)
        self._duplicate_label.configure(text=f"Liczba duplikatów: {duplicates}")
        self._remove_duplicates_button.configure(
            state="normal" if duplicates else "disabled"
        )
        if duplicates:
            occurrences = DuplicateDetector.find_all_occurrences(dataframe).head(100)
            self._duplicate_table.set_dataframe(occurrences, include_index=True)
        else:
            self._duplicate_table.set_rows(
                [], [], empty_message="Brak zduplikowanych wierszy."
            )


__all__ = ["CleaningView"]
