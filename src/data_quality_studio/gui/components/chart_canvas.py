"""Osadzanie wykresów Matplotlib w oknie CustomTkinter."""

from __future__ import annotations

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from ...config import COLORS
from ..theme import ui_font


class ChartCanvas(ctk.CTkFrame):
    """Kontener na wykres z obsługą podmiany i usuwania poprzedniej figury."""

    def __init__(self, master: ctk.CTkBaseClass, **kwargs: object) -> None:
        super().__init__(
            master,
            fg_color=COLORS["card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._figure: Figure | None = None
        self._figure_canvas: FigureCanvasTkAgg | None = None
        self._widget: object | None = None
        self._placeholder = ctk.CTkLabel(
            self,
            text="Skonfiguruj wykres i kliknij „Generuj wykres”.",
            font=ui_font(13),
            text_color=COLORS["secondary_text"],
            justify="center",
        )
        self._placeholder.place(relx=0.5, rely=0.5, anchor="center")

    @property
    def figure(self) -> Figure | None:
        """Aktualnie wyświetlana figura."""
        return self._figure

    def show_figure(self, figure: Figure) -> None:
        """Osadza nową figurę, usuwając poprzednią."""
        if not isinstance(figure, Figure):
            raise TypeError("Oczekiwano obiektu matplotlib.figure.Figure.")
        self.clear()
        self._placeholder.place_forget()
        canvas = FigureCanvasTkAgg(figure, master=self)
        widget = canvas.get_tk_widget()
        widget.configure(bg=COLORS["card"], highlightthickness=0)
        widget.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        canvas.draw()
        self._figure_canvas = canvas
        self._widget = widget
        self._figure = figure

    def clear(self) -> None:
        """Usuwa osadzony wykres i przywraca komunikat zastępczy."""
        if self._widget is not None:
            try:
                self._widget.destroy()  # type: ignore[attr-defined]
            except Exception:  # noqa: BLE001 - okno może być już zamykane
                pass
        self._widget = None
        self._figure_canvas = None
        self._figure = None
        self._placeholder.place(relx=0.5, rely=0.5, anchor="center")

    @property
    def has_figure(self) -> bool:
        """Czy w kontenerze znajduje się wykres."""
        return self._figure is not None


__all__ = ["ChartCanvas"]
