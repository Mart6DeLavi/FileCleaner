"""Eksport wykresów Matplotlib do formatów graficznych."""

from __future__ import annotations

import logging
from pathlib import Path

from matplotlib.figure import Figure

from ..utils.exceptions import DataValidationError, ExportError

logger = logging.getLogger(__name__)

SUPPORTED_FORMATS = (".png", ".pdf", ".svg")


class ChartExporter:
    """Zapisuje figury Matplotlib do PNG, PDF lub SVG."""

    def export(
        self,
        figure: Figure,
        path: str | Path,
        dpi: int = 150,
        transparent: bool = False,
    ) -> Path:
        """Eksportuje wykres.

        Args:
            figure: figura Matplotlib.
            path: ścieżka docelowa; rozszerzenie decyduje o formacie.
            dpi: rozdzielczość dla formatów rastrowych.
            transparent: czy tło ma być przezroczyste.

        Returns:
            Ścieżka zapisanego pliku.

        Raises:
            DataValidationError: brak figury lub nieobsługiwany format.
            ExportError: błąd zapisu pliku.
        """
        if not isinstance(figure, Figure):
            raise DataValidationError("Brak wykresu do wyeksportowania.")
        destination = self._prepare_path(path)
        if destination.suffix.lower() not in SUPPORTED_FORMATS:
            raise DataValidationError(
                "Obsługiwane formaty wykresów: PNG, PDF, SVG."
            )
        try:
            figure.savefig(
                destination,
                dpi=dpi,
                format=destination.suffix.lower().lstrip("."),
                facecolor=figure.get_facecolor(),
                bbox_inches="tight",
                transparent=transparent,
            )
        except PermissionError as exc:
            raise ExportError(
                f"Brak uprawnień do zapisu pliku „{destination}”."
            ) from exc
        except (OSError, ValueError) as exc:
            raise ExportError(
                f"Nie udało się zapisać wykresu „{destination}”."
            ) from exc
        logger.info("Wyeksportowano wykres: %s", destination)
        return destination

    @staticmethod
    def _prepare_path(path: str | Path) -> Path:
        destination = Path(path).expanduser()
        if destination.suffix == "":
            destination = destination.with_suffix(".png")
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ExportError(
                f"Nie można utworzyć katalogu „{destination.parent}”."
            ) from exc
        return destination


__all__ = ["ChartExporter", "SUPPORTED_FORMATS"]
