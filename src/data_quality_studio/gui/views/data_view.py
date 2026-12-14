"""Widok danych: import CSV, podgląd tabeli i profil kolumn."""

from __future__ import annotations

from tkinter import filedialog

import customtkinter as ctk

from ...config import (
    COLORS,
    ENCODINGS,
    TABLE_PAGE_SIZE,
    TABLE_PAGE_SIZES,
)
from ..components.data_table import DataTable
from ..theme import ui_font
from .base_view import BaseView

SEPARATOR_CHOICES = (
    "Automatycznie",
    "Przecinek ( , )",
    "Średnik ( ; )",
    "Tabulator",
    "Pionowa kreska ( | )",
)

SEPARATOR_VALUES: dict[str, str | None] = {
    "Automatycznie": None,
    "Przecinek ( , )": ",",
    "Średnik ( ; )": ";",
    "Tabulator": "\t",
    "Pionowa kreska ( | )": "|",
}


class DataView(BaseView):
    """Import plików CSV, podgląd rekordów i pełny profil danych."""

    view_key = "data"
    view_title = "Dane i profilowanie"
    view_subtitle = (
        "Wczytaj plik CSV, przeglądaj rekordy z podziałem na strony "
        "oraz analizuj typy, braki i statystyki opisowe każdej kolumny."
    )

    def _build_body(self) -> None:
        self._page = 0
        self._page_size = TABLE_PAGE_SIZE
        self._last_shape: tuple[int, int] | None = None

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(2, weight=1)

        self._build_load_card(body)

        self._info_label = ctk.CTkLabel(
            body,
            text="Nie wczytano zbioru danych.",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
            anchor="w",
        )
        self._info_label.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        self._tabs = ctk.CTkTabview(
            body,
            fg_color=COLORS["card"],
            segmented_button_selected_color=COLORS["accent"],
            segmented_button_selected_hover_color=COLORS["accent_hover"],
            segmented_button_unselected_color=COLORS["secondary_background"],
            segmented_button_unselected_hover_color=COLORS["card_hover"],
            text_color=COLORS["text"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        self._tabs.grid(row=2, column=0, sticky="nsew")
        preview_tab = self._tabs.add("Podgląd danych")
        profile_tab = self._tabs.add("Profilowanie")
        self._build_preview_tab(preview_tab)
        self._build_profile_tab(profile_tab)

    # ------------------------------------------------------------------
    # Import
    # ------------------------------------------------------------------
    def _build_load_card(self, parent: ctk.CTkFrame) -> None:
        card, inner = self.make_card(
            parent,
            "Import pliku CSV",
            "Obsługiwane są separatory przecinek i średnik oraz kodowania UTF-8 i Windows-1250.",
        )
        card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        inner.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            inner,
            text="Plik:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        self._path_entry = ctk.CTkEntry(
            inner,
            height=34,
            corner_radius=7,
            font=ui_font(11),
            fg_color=COLORS["input"],
            border_color=COLORS["border"],
            placeholder_text="Wybierz plik CSV lub wpisz ścieżkę…",
        )
        self._path_entry.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=4)
        ctk.CTkButton(
            inner,
            text="Przeglądaj…",
            width=104,
            height=34,
            corner_radius=7,
            font=ui_font(11),
            fg_color=COLORS["secondary_background"],
            hover_color=COLORS["card_hover"],
            command=self._browse,
        ).grid(row=0, column=2, padx=(0, 6), pady=4)
        ctk.CTkButton(
            inner,
            text="Wczytaj",
            width=94,
            height=34,
            corner_radius=7,
            font=ui_font(11, "bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._load,
        ).grid(row=0, column=3, pady=4)

        options = ctk.CTkFrame(inner, fg_color="transparent")
        options.grid(row=1, column=0, columnspan=4, sticky="w", pady=(6, 2))
        ctk.CTkLabel(
            options,
            text="Separator:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).pack(side="left", padx=(0, 6))
        self._separator_menu = ctk.CTkOptionMenu(
            options,
            values=list(SEPARATOR_CHOICES),
            width=150,
            height=30,
            corner_radius=7,
            font=ui_font(11),
            dropdown_font=ui_font(11),
            fg_color=COLORS["secondary_background"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
        )
        self._separator_menu.set("Automatycznie")
        self._separator_menu.pack(side="left", padx=(0, 18))

        ctk.CTkLabel(
            options,
            text="Kodowanie:",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
        ).pack(side="left", padx=(0, 6))
        self._encoding_menu = ctk.CTkOptionMenu(
            options,
            values=["Automatycznie", *ENCODINGS],
            width=142,
            height=30,
            corner_radius=7,
            font=ui_font(11),
            dropdown_font=ui_font(11),
            fg_color=COLORS["secondary_background"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
        )
        self._encoding_menu.set("Automatycznie")
        self._encoding_menu.pack(side="left")

    def _browse(self) -> None:
        path = filedialog.askopenfilename(
            title="Wybierz plik CSV",
            filetypes=[("Pliki CSV", "*.csv"), ("Pliki tekstowe", "*.txt"), ("Wszystkie pliki", "*.*")],
        )
        if path:
            self._path_entry.delete(0, "end")
            self._path_entry.insert(0, path)

    def _load(self) -> None:
        path = self._path_entry.get().strip()
        if not path:
            self.app.notify("Wskaż plik CSV do wczytania.", "warning")
            return
        separator = SEPARATOR_VALUES.get(self._separator_menu.get())
        encoding = self._encoding_menu.get()
        self.app.load_file(
            path,
            separator=separator,
            encoding=None if encoding == "Automatycznie" else encoding,
        )

    # ------------------------------------------------------------------
    # Zakładka podglądu
    # ------------------------------------------------------------------
    def _build_preview_tab(self, tab: ctk.CTkFrame) -> None:
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(tab, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 6))
        toolbar.grid_columnconfigure(5, weight=1)

        ctk.CTkLabel(
            toolbar,
            text="Wierszy na stronę:",
            font=ui_font(10),
            text_color=COLORS["secondary_text"],
        ).grid(row=0, column=0, padx=(0, 6))
        self._page_size_menu = ctk.CTkOptionMenu(
            toolbar,
            values=[str(size) for size in TABLE_PAGE_SIZES],
            width=78,
            height=28,
            font=ui_font(10),
            dropdown_font=ui_font(10),
            fg_color=COLORS["secondary_background"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            command=self._change_page_size,
        )
        self._page_size_menu.set(str(self._page_size))
        self._page_size_menu.grid(row=0, column=1, padx=(0, 14))

        self._prev_button = ctk.CTkButton(
            toolbar,
            text="◀ Poprzednia",
            width=104,
            height=28,
            font=ui_font(10),
            fg_color=COLORS["secondary_background"],
            hover_color=COLORS["card_hover"],
            command=lambda: self._change_page(-1),
        )
        self._prev_button.grid(row=0, column=2, padx=(0, 6))
        self._page_label = ctk.CTkLabel(
            toolbar,
            text="—",
            font=ui_font(10),
            text_color=COLORS["text"],
        )
        self._page_label.grid(row=0, column=3, padx=6)
        self._next_button = ctk.CTkButton(
            toolbar,
            text="Następna ▶",
            width=104,
            height=28,
            font=ui_font(10),
            fg_color=COLORS["secondary_background"],
            hover_color=COLORS["card_hover"],
            command=lambda: self._change_page(1),
        )
        self._next_button.grid(row=0, column=4, padx=(6, 0))

        self._preview_table = DataTable(tab, height=16)
        self._preview_table.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 4))

        self._preview_footer = ctk.CTkLabel(
            tab,
            text="",
            font=ui_font(10),
            text_color=COLORS["secondary_text"],
            anchor="w",
        )
        self._preview_footer.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 8))

    def _change_page_size(self, value: str) -> None:
        try:
            self._page_size = int(value)
        except ValueError:
            self._page_size = TABLE_PAGE_SIZE
        self._page = 0
        self._update_preview()

    def _change_page(self, delta: int) -> None:
        if not self.app.has_dataset:
            return
        rows = self.app.session.rows if self.app.session else 0
        max_page = max(0, (rows - 1) // self._page_size)
        self._page = max(0, min(max_page, self._page + delta))
        self._update_preview()

    def _update_preview(self) -> None:
        if not self.app.has_dataset or self.app.session is None:
            self._preview_table.set_rows([], [])
            self._page_label.configure(text="—")
            self._preview_footer.configure(text="Brak wczytanego zbioru danych.")
            self._prev_button.configure(state="disabled")
            self._next_button.configure(state="disabled")
            return
        dataframe = self.app.session.dataframe
        rows = len(dataframe)
        max_page = max(0, (rows - 1) // self._page_size)
        if self._page > max_page:
            self._page = max_page
        start = self._page * self._page_size
        end = min(rows, start + self._page_size)
        page = dataframe.iloc[start:end]
        self._preview_table.set_dataframe(page, include_index=True)
        self._page_label.configure(text=f"Strona {self._page + 1} z {max_page + 1}")
        shown = end - start
        self._preview_footer.configure(
            text=(
                f"Wyświetlono {shown} z {rows} wierszy "
                f"(rekordy {start + 1}–{end}). Tabela przewijana w obu osiach."
            )
        )
        self._prev_button.configure(state="normal" if self._page > 0 else "disabled")
        self._next_button.configure(
            state="normal" if self._page < max_page else "disabled"
        )

    # ------------------------------------------------------------------
    # Zakładka profilu
    # ------------------------------------------------------------------
    def _build_profile_tab(self, tab: ctk.CTkFrame) -> None:
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        self._profile_summary = ctk.CTkLabel(
            tab,
            text="Brak danych profilu.",
            font=ui_font(11),
            text_color=COLORS["secondary_text"],
            anchor="w",
            justify="left",
            wraplength=1100,
        )
        self._profile_summary.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 6))

        self._profile_table = DataTable(tab, height=15)
        self._profile_table.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 4))

        ctk.CTkLabel(
            tab,
            text=(
                "Statystyki numeryczne: średnia, mediana, odchylenie standardowe, "
                "min/max oraz kwartyle Q25, Q50, Q75. Dla kolumn kategorycznych "
                "prezentowana jest dominanta i jej częstość."
            ),
            font=ui_font(10),
            text_color=COLORS["secondary_text"],
            anchor="w",
            justify="left",
            wraplength=1100,
        ).grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 8))

    # ------------------------------------------------------------------
    # Odświeżanie
    # ------------------------------------------------------------------
    def refresh(self) -> None:
        if not self.app.has_dataset or self.app.session is None:
            self._info_label.configure(text="Nie wczytano zbioru danych.")
            self._profile_summary.configure(text="Brak danych profilu.")
            self._profile_table.set_rows([], [])
            self._update_preview()
            return

        session = self.app.session
        metadata = session.metadata
        self._info_label.configure(
            text=(
                f"Plik: {metadata.file_name}   •   "
                f"{session.rows} wierszy × {session.columns} kolumn   •   "
                f"separator: {metadata.separator!r}   •   kodowanie: {metadata.encoding}"
            )
        )
        if metadata.source_path:
            current = self._path_entry.get().strip()
            if current != metadata.source_path:
                self._path_entry.delete(0, "end")
                self._path_entry.insert(0, metadata.source_path)

        if self._last_shape != session.dimensions:
            self._page = 0
            self._last_shape = session.dimensions
        self._update_preview()

        profile = self.app.get_profile()
        if profile is None:  # pragma: no cover
            return
        self._profile_summary.configure(
            text=(
                f"Wymiary: {profile.rows} × {profile.columns}   •   "
                f"Komórki: {profile.total_cells}   •   "
                f"Braki: {profile.total_missing} ({profile.missing_pct:.2f}%)   •   "
                f"Duplikaty: {profile.duplicate_rows}   •   "
                f"Outliery: {profile.outlier_count}   •   "
                f"Ocena jakości: {profile.quality_score:.1f}/100 ({profile.quality_label})"
            )
        )
        profile_frame = profile.profile_frame()
        self._profile_table.set_dataframe(profile_frame, include_index=False)


__all__ = ["DataView"]
