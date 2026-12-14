"""Wczytywanie zbiorów danych z plików CSV.

Moduł odpowiada za:

* wykrywanie kodowania znaków i separatora,
* walidację poprawności pliku,
* zwracanie czytelnych błędów w języku polskim.

Nie zawiera żadnej logiki interfejsu graficznego.
"""

from __future__ import annotations

import csv
import logging
from pathlib import Path

import pandas as pd

from ..config import DEFAULT_ENCODING, ENCODINGS
from ..utils.exceptions import DataLoadError, EmptyDatasetError, MissingFileError
from .models import LoadedDataset

logger = logging.getLogger(__name__)

#: Separatory brane pod uwagę przy automatycznym wykrywaniu.
CANDIDATE_SEPARATORS = ",;|\t"


class CsvLoader:
    """Wczytuje pliki CSV z automatycznym wykrywaniem formatu."""

    def __init__(self, encodings: tuple[str, ...] = ENCODINGS) -> None:
        self.encodings = encodings

    # ------------------------------------------------------------------
    # Publiczne API
    # ------------------------------------------------------------------
    def load(
        self,
        path: str | Path,
        separator: str | None = None,
        encoding: str | None = None,
    ) -> LoadedDataset:
        """Wczytuje plik CSV.

        Args:
            path: ścieżka do pliku.
            separator: separator kolumn; ``None`` oznacza automatyczne wykrywanie.
            encoding: kodowanie znaków; ``None`` oznacza automatyczne wykrywanie.

        Returns:
            :class:`LoadedDataset` z danymi i metadanymi formatu.

        Raises:
            MissingFileError: plik nie istnieje lub nie jest plikiem.
            DataLoadError: plik jest nieczytelny, ma złe kodowanie lub zły format.
            EmptyDatasetError: plik nie zawiera wierszy danych.
        """
        file_path = self._resolve_path(path)
        resolved_encoding = encoding or self.detect_encoding(file_path)
        self._verify_encoding(file_path, resolved_encoding)

        try:
            text_sample = self._read_text(file_path, resolved_encoding)[:8192]
        except UnicodeDecodeError as exc:
            raise DataLoadError(
                f"Nie można odczytać pliku w kodowaniu „{resolved_encoding}”. "
                "Wybierz inne kodowanie (np. cp1250 lub latin-1)."
            ) from exc

        resolved_separator = separator or self.detect_separator(text_sample)

        try:
            dataframe = pd.read_csv(
                file_path,
                sep=resolved_separator,
                encoding=resolved_encoding,
                skipinitialspace=True,
                engine="c",
            )
        except pd.errors.EmptyDataError as exc:
            raise EmptyDatasetError(
                "Plik CSV nie zawiera danych. Sprawdź, czy plik nie jest pusty."
            ) from exc
        except pd.errors.ParserError as exc:
            logger.warning("Błąd parsowania CSV %s: %s", file_path, exc)
            raise DataLoadError(
                "Plik CSV ma nieprawidłową strukturę (np. wiersze o różnej liczbie "
                "kolumn lub niepoprawne cudzysłowy). Popraw plik i spróbuj ponownie."
            ) from exc
        except UnicodeDecodeError as exc:
            raise DataLoadError(
                "Nie udało się zdekodować pliku. Wybierz inne kodowanie znaków."
            ) from exc
        except OSError as exc:
            raise DataLoadError(
                "Nie można odczytać pliku. Sprawdź uprawnienia dostępu."
            ) from exc

        if dataframe.empty:
            raise EmptyDatasetError(
                "Plik CSV nie zawiera żadnych wierszy danych (jest tylko nagłówek)."
            )
        if len(dataframe.columns) == 0:
            raise DataLoadError("Plik CSV nie zawiera żadnych kolumn.")

        dataframe = self._normalize_columns(dataframe)
        if dataframe.columns.duplicated().any():
            dataframe = self._deduplicate_columns(dataframe)

        logger.info(
            "Wczytano %s: %s wierszy, %s kolumn, separator=%r, kodowanie=%s",
            file_path.name,
            len(dataframe),
            len(dataframe.columns),
            resolved_separator,
            resolved_encoding,
        )
        return LoadedDataset(
            dataframe=dataframe,
            path=file_path,
            separator=resolved_separator,
            encoding=resolved_encoding,
        )

    def detect_encoding(self, path: str | Path) -> str:
        """Wykrywa kodowanie pliku, próbując kolejnych kandydatów.

        Plik z BOM UTF-8 jest odczytywany jako ``utf-8-sig``. Gdy żadne
        kodowanie nie pasuje, zwracany jest ``latin-1`` (nigdy nie zawodzi),
        a ewentualny błąd ujawni się podczas parsowania.
        """
        file_path = self._resolve_path(path)
        raw = file_path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            return "utf-8-sig"
        for candidate in self.encodings:
            try:
                raw.decode(candidate)
            except (UnicodeDecodeError, LookupError):
                continue
            return candidate
        return "latin-1"

    def detect_separator(self, text_sample: str) -> str:
        """Wykrywa separator na podstawie próbki tekstu.

        Najpierw używany jest :class:`csv.Sniffer`, a w razie niepowodzenia
        zliczane są wystąpienia kandydatów w pierwszej linii.
        """
        sample = text_sample.strip()
        if not sample:
            return ","
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=CANDIDATE_SEPARATORS)
            return dialect.delimiter
        except csv.Error:
            first_line = sample.splitlines()[0]
            counts = {sep: first_line.count(sep) for sep in CANDIDATE_SEPARATORS}
            best = max(counts, key=counts.get)
            return best if counts[best] > 0 else ","

    # ------------------------------------------------------------------
    # Pomocnicze
    # ------------------------------------------------------------------
    def _resolve_path(self, path: str | Path) -> Path:
        file_path = Path(path).expanduser()
        if not file_path.exists():
            raise MissingFileError(f"Plik „{file_path}” nie istnieje.")
        if not file_path.is_file():
            raise MissingFileError(f"Ścieżka „{file_path}” nie wskazuje na plik.")
        return file_path

    def _verify_encoding(self, path: Path, encoding: str) -> None:
        try:
            path.read_text(encoding=encoding)
        except LookupError as exc:
            raise DataLoadError(f"Nieznane kodowanie znaków: „{encoding}”.") from exc
        except UnicodeDecodeError as exc:
            raise DataLoadError(
                f"Plik nie jest zapisany w kodowaniu „{encoding}”. "
                "Wybierz inne kodowanie znaków."
            ) from exc
        except OSError as exc:
            raise DataLoadError(
                "Nie można odczytać pliku. Sprawdź uprawnienia dostępu."
            ) from exc

    @staticmethod
    def _read_text(path: Path, encoding: str) -> str:
        return path.read_text(encoding=encoding)

    @staticmethod
    def _normalize_columns(dataframe: pd.DataFrame) -> pd.DataFrame:
        """Usuwa BOM i białe znaki z nazw kolumn."""
        dataframe = dataframe.copy()
        dataframe.columns = [
            str(column).replace("\ufeff", "").strip() or f"kolumna_{index + 1}"
            for index, column in enumerate(dataframe.columns)
        ]
        return dataframe

    @staticmethod
    def _deduplicate_columns(dataframe: pd.DataFrame) -> pd.DataFrame:
        """Nadaje unikalne nazwy powielonym kolumnom."""
        dataframe = dataframe.copy()
        seen: dict[str, int] = {}
        new_columns: list[str] = []
        for column in dataframe.columns:
            if column in seen:
                seen[column] += 1
                new_columns.append(f"{column}_{seen[column]}")
            else:
                seen[column] = 0
                new_columns.append(column)
        dataframe.columns = new_columns
        return dataframe


def load_csv(
    path: str | Path,
    separator: str | None = None,
    encoding: str | None = None,
) -> LoadedDataset:
    """Funkcja pomocnicza wczytująca CSV domyślnym loaderem."""
    return CsvLoader().load(path, separator=separator, encoding=encoding)


__all__ = ["CsvLoader", "load_csv", "DEFAULT_ENCODING"]
