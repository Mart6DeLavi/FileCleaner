"""Fabryka wykresów Matplotlib/Seaborn.

Wykresy są budowane jako obiekty :class:`matplotlib.figure.Figure`, dzięki
czemu można je osadzić w oknie CustomTkinter (``FigureCanvasTkAgg``) albo
zapisać do pliku bez otwierania osobnego okna Matplotlib.
"""

from __future__ import annotations

import logging
from typing import Callable

import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.figure import Figure

from ..config import CHART_DEFAULT_SIZE, CHART_DPI, COLORS
from ..utils.exceptions import VisualizationError
from ..utils.validators import is_numeric_column, require_dataframe
from .chart_validator import ChartSpec, ChartType, ChartValidator, numeric_columns
from .correlation import CORRELATION_NOTE, CorrelationAnalyzer

logger = logging.getLogger(__name__)


class ChartFactory:
    """Tworzy wykresy na podstawie zwalidowanej konfiguracji."""

    def __init__(self, validator: ChartValidator | None = None) -> None:
        self._validator = validator or ChartValidator()
        self._correlation = CorrelationAnalyzer()

    # ------------------------------------------------------------------
    # Publiczne API
    # ------------------------------------------------------------------
    def create(self, dataframe: pd.DataFrame, spec: ChartSpec) -> Figure:
        """Generuje wykres i zwraca figurę Matplotlib.

        Raises:
            DataValidationError: niepoprawna konfiguracja.
            VisualizationError: brak danych do narysowania wykresu.
        """
        require_dataframe(dataframe)
        self._validator.validate(dataframe, spec)
        figure = Figure(
            figsize=CHART_DEFAULT_SIZE,
            dpi=CHART_DPI,
            facecolor=COLORS["secondary_background"],
        )
        axes = figure.add_subplot(111)
        draw: Callable[[pd.DataFrame, ChartSpec, Figure, object], None] = {
            ChartType.HISTOGRAM: self._draw_histogram,
            ChartType.SCATTER: self._draw_scatter,
            ChartType.BOX: self._draw_box,
            ChartType.BAR: self._draw_bar,
            ChartType.CORRELATION: self._draw_correlation,
        }[spec.chart_type]
        draw(dataframe, spec, figure, axes)
        self._style_figure(figure, axes, spec)
        figure.tight_layout(rect=(0.0, 0.035, 1.0, 0.97))
        return figure

    def describe(self, dataframe: pd.DataFrame, spec: ChartSpec) -> str:
        """Zwraca krótką interpretację wykresu w języku polskim."""
        self._validator.validate(dataframe, spec)
        if spec.chart_type is ChartType.HISTOGRAM:
            return self._describe_histogram(dataframe, spec)
        if spec.chart_type is ChartType.SCATTER:
            return self._describe_scatter(dataframe, spec)
        if spec.chart_type is ChartType.BOX:
            return self._describe_box(dataframe, spec)
        if spec.chart_type is ChartType.BAR:
            return self._describe_bar(dataframe, spec)
        return self._describe_correlation(dataframe)

    # ------------------------------------------------------------------
    # Rysowanie
    # ------------------------------------------------------------------
    def _draw_histogram(
        self, dataframe: pd.DataFrame, spec: ChartSpec, figure: Figure, axes: object
    ) -> None:
        values = pd.to_numeric(dataframe[spec.x], errors="coerce").dropna()
        if values.empty:
            raise VisualizationError(
                f"Kolumna „{spec.x}” nie zawiera wartości – nie można narysować histogramu."
            )
        sns.histplot(
            x=values,
            bins=spec.bins,
            ax=axes,
            color=COLORS["accent"],
            edgecolor=COLORS["secondary_background"],
            alpha=0.82,
        )
        mean = float(values.mean())
        median = float(values.median())
        axes.axvline(mean, color=COLORS["warning"], linestyle="--", linewidth=1.4)
        axes.axvline(median, color=COLORS["success"], linestyle=":", linewidth=1.6)
        axes.plot([], [], color=COLORS["warning"], linestyle="--", label=f"Średnia: {mean:.4g}")
        axes.plot([], [], color=COLORS["success"], linestyle=":", label=f"Mediana: {median:.4g}")
        axes.legend(
            facecolor=COLORS["card"],
            edgecolor=COLORS["border"],
            labelcolor=COLORS["text"],
            fontsize=9,
            loc="best",
        )
        axes.set_xlabel(spec.resolved_x_label() or spec.x)
        axes.set_ylabel("Liczba obserwacji" if not spec.y_label else spec.y_label)
        axes.set_title(spec.resolved_title())

    def _draw_scatter(
        self, dataframe: pd.DataFrame, spec: ChartSpec, figure: Figure, axes: object
    ) -> None:
        columns = [spec.x, spec.y]
        if spec.hue:
            columns.append(spec.hue)
        plot_data = dataframe[columns].copy()
        plot_data[spec.x] = pd.to_numeric(plot_data[spec.x], errors="coerce")
        plot_data[spec.y] = pd.to_numeric(plot_data[spec.y], errors="coerce")
        plot_data = plot_data.dropna(subset=[spec.x, spec.y])
        if len(plot_data) < 2:
            raise VisualizationError(
                "Za mało kompletnych obserwacji, aby narysować wykres punktowy."
            )
        hue = spec.hue if spec.hue else None
        sns.scatterplot(
            data=plot_data,
            x=spec.x,
            y=spec.y,
            hue=hue,
            ax=axes,
            palette="viridis" if hue else None,
            color=COLORS["secondary_accent"] if not hue else None,
            s=55,
            alpha=0.85,
            edgecolor=COLORS["secondary_background"],
            linewidth=0.4,
        )
        axes.set_xlabel(spec.resolved_x_label() or spec.x)
        axes.set_ylabel(spec.resolved_y_label() or spec.y)
        axes.set_title(spec.resolved_title())

    def _draw_box(
        self, dataframe: pd.DataFrame, spec: ChartSpec, figure: Figure, axes: object
    ) -> None:
        values = pd.to_numeric(dataframe[spec.x], errors="coerce").dropna()
        if values.empty:
            raise VisualizationError(
                f"Kolumna „{spec.x}” nie zawiera wartości – nie można narysować wykresu pudełkowego."
            )
        if spec.hue:
            plot_data = dataframe[[spec.x, spec.hue]].copy()
            plot_data[spec.x] = pd.to_numeric(plot_data[spec.x], errors="coerce")
            plot_data = plot_data.dropna()
            if plot_data.empty:
                raise VisualizationError(
                    "Brak kompletnych danych dla wybranej kolumny i grupowania."
                )
            sns.boxplot(
                data=plot_data,
                x=spec.hue,
                y=spec.x,
                hue=spec.hue,
                palette="viridis",
                ax=axes,
                legend=False,
                linewidth=1.1,
                flierprops={
                    "marker": "o",
                    "markersize": 4,
                    "markerfacecolor": COLORS["error"],
                    "markeredgecolor": COLORS["error"],
                },
            )
            axes.set_xlabel(spec.x_label.strip() or spec.hue)
        else:
            sns.boxplot(
                y=values,
                ax=axes,
                color=COLORS["accent"],
                width=0.35,
                linewidth=1.2,
                flierprops={
                    "marker": "o",
                    "markersize": 5,
                    "markerfacecolor": COLORS["error"],
                    "markeredgecolor": COLORS["error"],
                },
            )
            axes.set_xlabel("")
        axes.set_ylabel(spec.resolved_y_label() or spec.x)
        axes.set_title(spec.resolved_title())

    def _draw_bar(
        self, dataframe: pd.DataFrame, spec: ChartSpec, figure: Figure, axes: object
    ) -> None:
        if spec.aggregation == "count":
            counts = dataframe[spec.x].dropna().value_counts().head(spec.top_n)
            if counts.empty:
                raise VisualizationError(
                    f"Kolumna „{spec.x}” nie zawiera kategorii do zaprezentowania."
                )
            labels = [str(value) for value in counts.index]
            sns.barplot(
                x=labels,
                y=counts.to_numpy(),
                ax=axes,
                color=COLORS["accent"],
                edgecolor=COLORS["secondary_background"],
            )
            y_label = "Liczba wystąpień"
        else:
            if not spec.y:
                raise VisualizationError("Agregacja wymaga wybranej kolumny numerycznej.")
            plot_data = dataframe[[spec.x, spec.y]].copy()
            plot_data[spec.y] = pd.to_numeric(plot_data[spec.y], errors="coerce")
            plot_data = plot_data.dropna()
            if plot_data.empty:
                raise VisualizationError("Brak danych do agregacji dla wybranych kolumn.")
            grouped = (
                plot_data.groupby(spec.x, observed=True)[spec.y]
                .agg(spec.aggregation)
                .dropna()
                .sort_values(ascending=False)
                .head(spec.top_n)
            )
            if grouped.empty:
                raise VisualizationError("Agregacja nie zwróciła żadnych wyników.")
            labels = [str(value) for value in grouped.index]
            sns.barplot(
                x=labels,
                y=grouped.to_numpy(),
                ax=axes,
                color=COLORS["secondary_accent"],
                edgecolor=COLORS["secondary_background"],
            )
            y_label = spec.resolved_y_label()
        if axes.containers:
            axes.bar_label(
                axes.containers[0],
                fmt="%.4g",
                padding=2,
                color=COLORS["secondary_text"],
                fontsize=8,
            )
        axes.set_xlabel(spec.resolved_x_label() or spec.x)
        axes.set_ylabel(y_label)
        axes.set_title(spec.resolved_title())
        if len(labels) > 6 or any(len(label) > 10 for label in labels):
            for tick in axes.get_xticklabels():
                tick.set_rotation(35)
                tick.set_horizontalalignment("right")

    def _draw_correlation(
        self, dataframe: pd.DataFrame, spec: ChartSpec, figure: Figure, axes: object
    ) -> None:
        matrix = self._correlation.correlation_matrix(dataframe)
        annotate = matrix.shape[0] <= 12
        sns.heatmap(
            matrix,
            ax=axes,
            cmap="coolwarm",
            vmin=-1.0,
            vmax=1.0,
            annot=annotate,
            fmt=".2f",
            annot_kws={"fontsize": 8},
            linewidths=0.6,
            linecolor=COLORS["secondary_background"],
            cbar_kws={"shrink": 0.85},
        )
        axes.set_title(spec.resolved_title())
        axes.set_xlabel("")
        axes.set_ylabel("")
        for tick in axes.get_xticklabels():
            tick.set_rotation(35)
            tick.set_horizontalalignment("right")
        figure.text(
            0.5,
            0.012,
            CORRELATION_NOTE,
            ha="center",
            va="bottom",
            color=COLORS["warning"],
            fontsize=10,
            fontstyle="italic",
        )

    # ------------------------------------------------------------------
    # Styl
    # ------------------------------------------------------------------
    @staticmethod
    def _style_figure(figure: Figure, axes: object, spec: ChartSpec) -> None:
        figure.patch.set_facecolor(COLORS["secondary_background"])
        axes.set_facecolor(COLORS["card"])
        axes.tick_params(colors=COLORS["secondary_text"], labelsize=9)
        axes.title.set_color(COLORS["text"])
        axes.title.set_fontsize(13)
        axes.title.set_fontweight("bold")
        axes.xaxis.label.set_color(COLORS["text"])
        axes.yaxis.label.set_color(COLORS["text"])
        for spine in axes.spines.values():
            spine.set_color(COLORS["border"])
        if spec.chart_type is not ChartType.CORRELATION:
            axes.grid(True, color=COLORS["border"], alpha=0.35, linestyle="--", linewidth=0.6)
            axes.set_axisbelow(True)
        legend = axes.get_legend()
        if legend is not None:
            legend.get_frame().set_facecolor(COLORS["card"])
            legend.get_frame().set_edgecolor(COLORS["border"])
            for text in legend.get_texts():
                text.set_color(COLORS["text"])
            if legend.get_title() is not None:
                legend.get_title().set_color(COLORS["text"])

    # ------------------------------------------------------------------
    # Interpretacja
    # ------------------------------------------------------------------
    def _describe_histogram(self, dataframe: pd.DataFrame, spec: ChartSpec) -> str:
        values = pd.to_numeric(dataframe[spec.x], errors="coerce").dropna()
        if values.empty:
            raise VisualizationError(f"Kolumna „{spec.x}” nie zawiera wartości.")
        mean = float(values.mean())
        median = float(values.median())
        spread = float(values.max() - values.min()) or 1.0
        skew = ""
        if mean - median > 0.05 * spread:
            skew = " Średnia jest wyraźnie większa od mediany, co sugeruje skośność prawostronną."
        elif median - mean > 0.05 * spread:
            skew = " Mediana jest wyraźnie większa od średniej, co sugeruje skośność lewostronną."
        else:
            skew = " Średnia i mediana są zbliżone, rozkład jest w przybliżeniu symetryczny."
        return (
            f"Kolumna „{spec.x}”: n = {len(values)}, średnia = {mean:.4g}, "
            f"mediana = {median:.4g}, min = {values.min():.4g}, max = {values.max():.4g}."
            + skew
        )

    def _describe_scatter(self, dataframe: pd.DataFrame, spec: ChartSpec) -> str:
        pair = dataframe[[spec.x, spec.y]].apply(pd.to_numeric, errors="coerce").dropna()
        if len(pair) < 2:
            raise VisualizationError("Za mało danych do interpretacji wykresu punktowego.")
        coefficient = float(pair[spec.x].corr(pair[spec.y]))
        if np.isnan(coefficient):
            return "Nie można obliczyć korelacji – brak zmienności w danych."
        strength = CorrelationAnalyzer.strength_label(coefficient)
        return (
            f"Współczynnik korelacji Pearsona między „{spec.x}” i „{spec.y}” "
            f"wynosi r = {coefficient:.3f} ({strength}); n = {len(pair)}. "
            "Korelacja nie oznacza przyczynowości."
        )

    def _describe_box(self, dataframe: pd.DataFrame, spec: ChartSpec) -> str:
        values = pd.to_numeric(dataframe[spec.x], errors="coerce").dropna()
        if values.empty:
            raise VisualizationError(f"Kolumna „{spec.x}” nie zawiera wartości.")
        q1 = float(values.quantile(0.25))
        median = float(values.median())
        q3 = float(values.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = int(((values < lower) | (values > upper)).sum())
        return (
            f"Kolumna „{spec.x}”: Q1 = {q1:.4g}, mediana = {median:.4g}, "
            f"Q3 = {q3:.4g}. Poza wąsami znalazło się {outliers} wartości (IQR)."
        )

    def _describe_bar(self, dataframe: pd.DataFrame, spec: ChartSpec) -> str:
        if spec.aggregation == "count":
            counts = dataframe[spec.x].dropna().value_counts()
            if counts.empty:
                raise VisualizationError(f"Kolumna „{spec.x}” nie zawiera kategorii.")
            top_label = str(counts.index[0])
            share = counts.iloc[0] / int(counts.sum()) * 100
            return (
                f"Najczęstsza kategoria w kolumnie „{spec.x}” to „{top_label}” "
                f"({counts.iloc[0]} wystąpień, {share:.1f}% wszystkich). "
                f"Łącznie uwzględniono {len(counts)} kategorii."
            )
        plot_data = dataframe[[spec.x, spec.y]].copy()
        plot_data[spec.y] = pd.to_numeric(plot_data[spec.y], errors="coerce")
        plot_data = plot_data.dropna()
        grouped = plot_data.groupby(spec.x, observed=True)[spec.y].agg(spec.aggregation)
        if grouped.empty:
            raise VisualizationError("Brak danych do interpretacji agregacji.")
        top_label = str(grouped.idxmax())
        return (
            f"Najwyższa wartość agregacji „{spec.aggregation}” kolumny „{spec.y}” "
            f"występuje dla kategorii „{top_label}” ({grouped.max():.4g})."
        )

    def _describe_correlation(self, dataframe: pd.DataFrame) -> str:
        return self._correlation.describe(dataframe)


__all__ = ["ChartFactory"]
