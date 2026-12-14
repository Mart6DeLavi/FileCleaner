"""Eksport zbioru danych do pliku CSV."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from ..utils.exceptions import DataValidationError, ExportError
from ..utils.validators import require_dataframe

logger = logging.getLogger(__name__)

ALLOWED_SEPARATORS = (",", ";", "\t", "|")


class CsvExporter:
    """Zapisuje ramkę danych do pliku CSV w kodowaniu UTF-8."""

    def export(
        self,
        dataframe: pd.DataFrame,
        path: str | Path,
        separator: str = ",",
        encoding: str = "utf-8",
        include_index: bool = False,
    ) -> Path:
        """Eksportuje dane do CSV.

        Args:
            dataframe: dane do zapisania.
            path: ścieżka docelowa (rozszerzenie ``.csv``).
            separator: separator kolumn.
            encoding: kodowanie znaków (domyślnie UTF-8).
            include_index: czy zapisać indeks wierszy.

        Returns:
            Ścieżka zapisanego pliku.

        Raises:
            DataValidationError: pusta ramka lub niepoprawny separator.
            ExportError: błąd zapisu (np. brak uprawnień).
        """
        require_dataframe(dataframe)
        if dataframe.empty:
            raise DataValidationError("Nie można wyeksportować pustego zbioru danych.")
        if separator not in ALLOWED_SEPARATORS:
            raise DataValidationError(
                "Nieobsługiwany separator. Dozwolone: przecinek, średnik, tabulator, pionowa kreska."
            )
        destination = self._prepare_path(path)
        try:
            dataframe.to_csv(
                destination,
                sep=separator,
                encoding=encoding,
                index=include_index,
                lineterminator="\n",
            )
        except PermissionError as exc:
            raise ExportError(
                f"Brak uprawnień do zapisu pliku „{destination}”."
            ) from exc
        except OSError as exc:
            raise ExportError(
                f"Nie udało się zapisać pliku CSV „{destination}”."
            ) from exc
        logger.info("Wyeksportowano CSV: %s (%s wierszy)", destination, len(dataframe))
        return destination

    @staticmethod
    def _prepare_path(path: str | Path) -> Path:
        destination = Path(path).expanduser()
        if destination.suffix.lower() != ".csv":
            destination = destination.with_suffix(".csv")
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ExportError(
                f"Nie można utworzyć katalogu „{destination.parent}”."
            ) from exc
        return destination


__all__ = ["CsvExporter", "ALLOWED_SEPARATORS"]
