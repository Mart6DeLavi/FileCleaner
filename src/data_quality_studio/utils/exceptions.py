"""Hierarchia wyjątków aplikacji.

Wszystkie błędy, które użytkownik może spowodować (zły plik, zła kolumna,
niepoprawny zakres), są reprezentowane przez podklasy :class:`DataQualityError`.
Interfejs graficzny przechwytuje ten typ i prezentuje komunikat po polsku,
dzięki czemu oczekiwany błąd nigdy nie kończy pracy aplikacji.
"""

from __future__ import annotations


class DataQualityError(Exception):
    """Bazowy wyjątek aplikacji."""

    default_message = "Wystąpił nieoczekiwany błąd aplikacji."

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.default_message)
        self.message = message or self.default_message

    def __str__(self) -> str:  # pragma: no cover - trywialne
        return self.message


class DataLoadError(DataQualityError):
    """Błąd podczas wczytywania pliku CSV."""

    default_message = "Nie udało się wczytać pliku CSV."


class MissingFileError(DataLoadError):
    """Wskazany plik nie istnieje."""

    default_message = "Wskazany plik nie istnieje."


class EmptyDatasetError(DataLoadError):
    """Plik nie zawiera żadnych wierszy danych."""

    default_message = "Zbiór danych jest pusty."


class DataValidationError(DataQualityError):
    """Niepoprawne parametry operacji lub niezgodny typ kolumny."""

    default_message = "Niepoprawne parametry operacji."


class CleaningError(DataQualityError):
    """Błąd operacji czyszczenia danych."""

    default_message = "Nie udało się wykonać operacji czyszczenia."


class OutlierDetectionError(DataQualityError):
    """Błąd detekcji lub obsługi wartości odstających."""

    default_message = "Nie udało się wykryć wartości odstających."


class VisualizationError(DataQualityError):
    """Błąd generowania wykresu."""

    default_message = "Nie udało się wygenerować wykresu."


class ExportError(DataQualityError):
    """Błąd eksportu danych, wykresu lub raportu."""

    default_message = "Nie udało się wyeksportować danych."
