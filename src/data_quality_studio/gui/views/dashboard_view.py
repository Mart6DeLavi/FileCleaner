"""Pulpit z najważniejszymi statystykami zbioru danych."""

from __future__ import annotations

import customtkinter as ctk

from ...config import COLORS
from ..components.stat_card import StatCard
from ..theme import ui_font
from .base_view import BaseView


class DashboardView(BaseView):
    """Widok pulpitu: karty statystyk, ocena jakości i lista problemów."""

    view_key = "dashboard"
    view_title = "Pulpit"
    view_subtitle = (
        "Przegląd kondycji zbioru danych: wymiary, braki, duplikaty, "
        "wartości odstające i ogólna ocena jakości."
    )

    def _build_body(self) -> None:
        self._content = ctk.CTkFrame(self, fg_color="transparent")
        self._content.grid(row=1, column=0, sticky="nsew")
        self._content.grid_columnconfigure(0, weight=1)
        self._content.grid_rowconfigure(2, weight=1)

        self._cards_frame = ctk.CTkFrame(self._content, fg_color="transparent")
        self._cards_frame.grid(row=0, column=0, sticky="ew")
        for column in range(4):
            self._cards_frame.grid_columnconfigure(column, weight=1, uniform="card")

        self._cards: dict[str, StatCard] = {}
        card_definitions = (
            ("rows", "Wiersze", COLORS["accent"]),
            ("columns", "Kolumny", COLORS["secondary_accent"]),
            ("missing", "Brakujące wartości", COLORS["warning"]),
            ("duplicates", "Duplikaty wierszy", COLORS["error"]),
            ("outliers", "Wartości odstające", "#A855F7"),
            ("quality", "Ocena jakości", COLORS["success"]),
            ("numeric", "Kolumny numeryczne", COLORS["accent"]),
            ("categorical", "Kolumny kategoryczne", COLORS["secondary_accent"]),
        )
        for index, (key, label, color) in enumerate(card_definitions):
            card = StatCard(self._cards_frame, label, accent=color)
            card.grid(
                row=index // 4,
                column=index % 4,
                sticky="ew",
                padx=(0 if index % 4 == 0 else 7, 0),
                pady=(0, 10),
            )
            self._cards[key] = card

        quality_card = ctk.CTkFrame(
            self._content,
            fg_color=COLORS["card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        quality_card.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        quality_card.grid_columnconfigure(0, weight=1)
        self._quality_title = ctk.CTkLabel(
            quality_card,
            text="Ocena jakości danych",
            font=ui_font(14, "bold"),
            text_color=COLORS["text"],
            anchor="w",
        )
        self._quality_title.grid(row=0, column=0, sticky="w", padx=16, pady=(13, 4))
        self._quality_bar = ctk.CTkProgressBar(
            quality_card,
            height=10,
            corner_radius=5,
            progress_color=COLORS["success"],
            fg_color=COLORS["input"],
        )
        self._quality_bar.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 6))
        self._quality_bar.set(0)
        self._quality_caption = ctk.CTkLabel(
            quality_card,
            text="—",
            font=ui_font(10),
            text_color=COLORS["secondary_text"],
            anchor="w",
        )
        self._quality_caption.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 12))

        text_frame = ctk.CTkFrame(self._content, fg_color="transparent")
        text_frame.grid(row=2, column=0, sticky="nsew")
        text_frame.grid_columnconfigure(0, weight=1, uniform="text")
        text_frame.grid_columnconfigure(1, weight=1, uniform="text")
        text_frame.grid_rowconfigure(0, weight=1)

        summary_card, summary_inner = self.make_card(
            text_frame, "Podsumowanie zbioru", "Metadane pliku i podstawowe informacje."
        )
        summary_card.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        summary_inner.grid_rowconfigure(0, weight=1)
        summary_inner.grid_columnconfigure(0, weight=1)
        self._summary = ctk.CTkTextbox(
            summary_inner,
            fg_color=COLORS["input"],
            border_width=0,
            corner_radius=8,
            font=ui_font(11),
            text_color=COLORS["text"],
            wrap="word",
            height=210,
        )
        self._summary.grid(row=0, column=0, sticky="nsew")
        self._summary.configure(state="disabled")

        issues_card, issues_inner = self.make_card(
            text_frame,
            "Wykryte problemy",
            "Automatyczna lista ostrzeżeń jakościowych.",
        )
        issues_card.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        issues_inner.grid_rowconfigure(0, weight=1)
        issues_inner.grid_columnconfigure(0, weight=1)
        self._issues = ctk.CTkTextbox(
            issues_inner,
            fg_color=COLORS["input"],
            border_width=0,
            corner_radius=8,
            font=ui_font(11),
            text_color=COLORS["text"],
            wrap="word",
            height=210,
        )
        self._issues.grid(row=0, column=0, sticky="nsew")
        self._issues.configure(state="disabled")

        self._empty = ctk.CTkFrame(
            self,
            fg_color=COLORS["card"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        empty_title = ctk.CTkLabel(
            self._empty,
            text="Brak wczytanego zbioru danych",
            font=ui_font(19, "bold"),
            text_color=COLORS["text"],
        )
        empty_title.pack(pady=(70, 8))
        empty_text = ctk.CTkLabel(
            self._empty,
            text=(
                "Zaimportuj plik CSV, aby rozpocząć analizę jakości danych.\n"
                "Obsługiwane są separatory przecinek i średnik oraz różne kodowania."
            ),
            font=ui_font(12),
            text_color=COLORS["secondary_text"],
            justify="center",
        )
        empty_text.pack(pady=(0, 18))
        load_button = ctk.CTkButton(
            self._empty,
            text="Wczytaj plik CSV",
            height=40,
            corner_radius=9,
            font=ui_font(13, "bold"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self.app.open_dataset_dialog,
        )
        load_button.pack()

    # ------------------------------------------------------------------
    # Odświeżanie
    # ------------------------------------------------------------------
    def refresh(self) -> None:
        if not self.app.has_dataset:
            self._content.grid_remove()
            self._empty.grid(row=1, column=0, sticky="nsew")
            return
        self._empty.grid_remove()
        self._content.grid(row=1, column=0, sticky="nsew")

        session = self.app.session
        if session is None:  # pragma: no cover - zabezpieczenie
            return
        profile = self.app.get_profile()
        if profile is None:  # pragma: no cover
            return

        rows, columns = session.dimensions
        stats = session.stats()
        self._cards["rows"].set_value(_number(rows), "wierszy w zbiorze roboczym")
        self._cards["columns"].set_value(_number(columns), "kolumn")
        self._cards["missing"].set_value(
            _number(profile.total_missing),
            f"{profile.missing_pct:.1f}% wszystkich komórek",
        )
        self._cards["duplicates"].set_value(
            _number(profile.duplicate_rows),
            f"{profile.duplicate_pct:.1f}% wierszy",
        )
        self._cards["outliers"].set_value(
            _number(profile.outlier_count),
            f"w {len(profile.outlier_details)} kolumnach",
        )
        self._cards["quality"].set_value(
            f"{profile.quality_score:.1f}", profile.quality_label
        )
        self._cards["numeric"].set_value(_number(len(profile.numeric_columns)), "kolumn")
        self._cards["categorical"].set_value(
            _number(len(profile.categorical_columns)), "kolumn"
        )

        self._quality_bar.set(max(0.0, min(1.0, profile.quality_score / 100)))
        color = _quality_color(profile.quality_score)
        self._quality_bar.configure(progress_color=color)
        self._quality_title.configure(text=f"Ocena jakości danych — {profile.quality_label}")
        self._quality_caption.configure(
            text=(
                f"{profile.quality_score:.2f} / 100 pkt. "
                f"Wzór uwzględnia braki, duplikaty i wartości odstające."
            )
        )

        metadata = session.metadata
        separator = _separator_label(metadata.separator)
        loaded_at = (
            metadata.loaded_at.strftime("%Y-%m-%d %H:%M:%S")
            if metadata.loaded_at
            else "—"
        )
        summary_lines = [
            f"Plik: {metadata.file_name}",
            f"Ścieżka: {metadata.source_path or '—'}",
            f"Wczytano: {loaded_at}",
            f"Separator: {separator}   •   Kodowanie: {metadata.encoding or '—'}",
            f"Wymiary: {rows} wierszy × {columns} kolumn",
            f"Komórek: {profile.total_cells}   •   Braków: {profile.total_missing}",
            f"Duplikatów: {profile.duplicate_rows}   •   Outlierów: {profile.outlier_count}",
            f"Liczba operacji w historii: {stats['operations']}",
            "",
            "Kolumny numeryczne: " + (", ".join(profile.numeric_columns) or "brak"),
            "",
            "Kolumny kategoryczne: " + (", ".join(profile.categorical_columns) or "brak"),
        ]
        _set_text(self._summary, "\n".join(summary_lines))

        issues = self.app.get_issues()
        _set_text(self._issues, "\n".join(f"• {issue}" for issue in issues))


def _set_text(widget: ctk.CTkTextbox, text: str) -> None:
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    widget.insert("1.0", text)
    widget.configure(state="disabled")


def _number(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def _separator_label(separator: str | None) -> str:
    return {",": "przecinek (,)", ";": "średnik (;)", "\t": "tabulator", "|": "pionowa kreska"}.get(
        separator or "", separator or "—"
    )


def _quality_color(score: float) -> str:
    if score >= 75:
        return COLORS["success"]
    if score >= 45:
        return COLORS["warning"]
    return COLORS["error"]


__all__ = ["DashboardView"]
