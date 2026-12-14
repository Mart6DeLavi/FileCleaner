"""Główne okno aplikacji i koordynacja widoków."""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from ..config import (
    APP_NAME,
    COLORS,
    OUTPUTS_DIR,
    TEST_DATA_DIR,
    WINDOW_HEIGHT,
    WINDOW_MIN_HEIGHT,
    WINDOW_MIN_WIDTH,
    WINDOW_WIDTH,
)
from ..core.data_loader import CsvLoader
from ..core.models import DatasetMetadata, LoadedDataset
from ..core.profiler import DatasetProfile, DatasetProfiler
from ..core.session import DataSession
from ..exporters.csv_exporter import CsvExporter
from .components.header import Header
from .components.sidebar import Sidebar
from .components.toast import Toast
from .views import (
    CleaningView,
    DashboardView,
    DataView,
    HistoryView,
    QualityView,
    VisualizationView,
)
from ..utils.exceptions import DataQualityError

logger = logging.getLogger(__name__)


class MainWindow(ctk.CTk):
    """Okno główne: nawigacja, nagłówek, widoki i obsługa sesji danych."""

    def __init__(self, session: DataSession | None = None) -> None:
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        super().__init__()
        self.title(APP_NAME)
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.configure(fg_color=COLORS["background"])

        self.session: DataSession | None = session
        self.last_operation_message: str | None = None
        self._profile_cache: DatasetProfile | None = None
        self._issues_cache: list[str] | None = None
        self._loading = False
        self.current_view_key: str | None = None

        self._build_layout()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.refresh_all()
        self.show_view("dashboard")

    # ------------------------------------------------------------------
    # Układ
    # ------------------------------------------------------------------
    def _build_layout(self) -> None:
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.sidebar = Sidebar(self, on_select=self.show_view)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsw")

        self.header = Header(
            self,
            on_load=self.open_dataset_dialog,
            on_reset=self.reset_dataset,
            on_export=self.export_current_csv,
        )
        self.header.grid(row=0, column=1, sticky="ew")

        self._container = ctk.CTkFrame(self, fg_color="transparent")
        self._container.grid(
            row=1, column=1, sticky="nsew", padx=22, pady=(2, 18)
        )
        self._container.grid_rowconfigure(0, weight=1)
        self._container.grid_columnconfigure(0, weight=1)

        self.views: dict[str, object] = {}
        view_classes = (
            ("dashboard", DashboardView),
            ("data", DataView),
            ("quality", QualityView),
            ("cleaning", CleaningView),
            ("visualization", VisualizationView),
            ("history", HistoryView),
        )
        for key, view_class in view_classes:
            view = view_class(self._container, self)
            view.grid(row=0, column=0, sticky="nsew")
            view.grid_remove()
            self.views[key] = view

        self._toast = Toast(self)

    # ------------------------------------------------------------------
    # Nawigacja
    # ------------------------------------------------------------------
    def show_view(self, key: str) -> None:
        """Przełącza widok i podświetla pozycję nawigacji."""
        view = self.views.get(key)
        if view is None:
            return
        for other in self.views.values():
            other.grid_remove()  # type: ignore[attr-defined]
        view.grid()  # type: ignore[attr-defined]
        view.tkraise()  # type: ignore[attr-defined]
        self.sidebar.set_active(key)
        self.current_view_key = key
        try:
            view.on_show()  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - widok nie może zatrzymać aplikacji
            logger.exception("Błąd w on_show widoku %s", key)

    # ------------------------------------------------------------------
    # Dane
    # ------------------------------------------------------------------
    @property
    def has_dataset(self) -> bool:
        """Czy w sesji znajduje się zbiór danych."""
        return self.session is not None

    @property
    def dataframe(self):
        """Kopia robocza danych lub ``None``."""
        return self.session.dataframe if self.session is not None else None

    def get_profile(self) -> DatasetProfile | None:
        """Profil zbioru roboczego (z pamięcią podręczną)."""
        if self.session is None:
            return None
        if self._profile_cache is None:
            self._profile_cache = DatasetProfiler().profile(self.session.dataframe)
        return self._profile_cache

    def get_issues(self) -> list[str]:
        """Lista wykrytych problemów jakościowych (z pamięcią podręczną)."""
        if self.session is None:
            return []
        if self._issues_cache is None:
            self._issues_cache = DatasetProfiler().detect_issues(
                self.session.dataframe
            )
        return list(self._issues_cache)

    def _invalidate_cache(self) -> None:
        self._profile_cache = None
        self._issues_cache = None

    def dataset_changed(self) -> None:
        """Unieważnia cache i odświeża wszystkie widoki."""
        self._invalidate_cache()
        self.refresh_all()

    def refresh_all(self) -> None:
        """Odświeża nagłówek i każdy widok, izolując błędy pojedynczych widoków."""
        self._invalidate_cache()
        metadata: DatasetMetadata | None = (
            self.session.metadata if self.session is not None else None
        )
        self.header.update_dataset(
            metadata,
            rows=self.session.rows if self.session else 0,
            columns=self.session.columns if self.session else 0,
            modified=self.session.is_modified if self.session else False,
        )
        for key, view in self.views.items():
            try:
                view.refresh()  # type: ignore[attr-defined]
            except Exception:  # noqa: BLE001 - jeden widok nie może zepsuć całości
                logger.exception("Nie udało się odświeżyć widoku %s", key)

    # ------------------------------------------------------------------
    # Wczytywanie
    # ------------------------------------------------------------------
    def open_dataset_dialog(self) -> None:
        """Otwiera okno wyboru pliku CSV."""
        initial = TEST_DATA_DIR if TEST_DATA_DIR.exists() else Path.cwd()
        path = filedialog.askopenfilename(
            parent=self,
            title="Wybierz plik CSV",
            initialdir=str(initial),
            filetypes=[
                ("Pliki CSV", "*.csv"),
                ("Pliki tekstowe", "*.txt"),
                ("Wszystkie pliki", "*.*"),
            ],
        )
        if path:
            self.load_file(path)

    def load_file(
        self,
        path: str | Path,
        separator: str | None = None,
        encoding: str | None = None,
        blocking: bool = False,
    ) -> None:
        """Wczytuje plik CSV w tle i aktualizuje sesję."""
        if self._loading:
            self.notify("Trwa już wczytywanie pliku.", "warning")
            return
        path_text = str(path)
        if not path_text.strip():
            self.notify("Nie wskazano pliku do wczytania.", "warning")
            return
        self._loading = True
        self.header.set_loading(True)
        self.notify("Wczytywanie pliku CSV…", "info")
        if blocking:
            self._load_inline(path_text, separator, encoding)
            return

        def worker() -> None:
            try:
                loaded = CsvLoader().load(path_text, separator, encoding)
            except Exception as error:  # noqa: BLE001 - przekazywane do GUI
                self.after(0, lambda exc=error: self._on_load_error(exc))
                return
            self.after(0, lambda data=loaded: self._on_load_success(data))

        threading.Thread(target=worker, daemon=True, name="csv-loader").start()

    def _load_inline(
        self, path: str, separator: str | None, encoding: str | None
    ) -> None:
        try:
            loaded = CsvLoader().load(path, separator, encoding)
        except Exception as error:  # noqa: BLE001
            self._on_load_error(error)
            return
        self._on_load_success(loaded)

    def _on_load_success(self, loaded: LoadedDataset) -> None:
        self._loading = False
        self.header.set_loading(False)
        self.session = DataSession(loaded.dataframe, loaded.metadata)
        self.last_operation_message = None
        self._invalidate_cache()
        self.refresh_all()
        self.show_view("data")
        self.notify(
            f"Wczytano plik {loaded.metadata.file_name}: "
            f"{loaded.metadata.rows} wierszy × {loaded.metadata.columns} kolumn.",
            "success",
        )

    def _on_load_error(self, error: Exception) -> None:
        self._loading = False
        self.header.set_loading(False)
        message = (
            str(error)
            if isinstance(error, DataQualityError)
            else f"Nie udało się wczytać pliku: {error}"
        )
        logger.warning("Błąd wczytywania CSV: %s", error)
        self.show_error(message)

    # ------------------------------------------------------------------
    # Eksport i reset
    # ------------------------------------------------------------------
    def export_current_csv(self) -> None:
        """Eksportuje zbiór roboczy do pliku CSV."""
        if self.session is None:
            self.notify("Najpierw wczytaj zbiór danych.", "warning")
            return
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        metadata = self.session.metadata
        stem = Path(metadata.file_name).stem if metadata.file_name else "dane"
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Eksport zbioru danych",
            initialdir=str(OUTPUTS_DIR),
            initialfile=f"{stem}_cleaned.csv",
            defaultextension=".csv",
            filetypes=[("Plik CSV", "*.csv"), ("Wszystkie pliki", "*.*")],
        )
        if not path:
            return
        try:
            saved = CsvExporter().export(self.session.working, path)
        except DataQualityError as error:
            self.show_error(str(error))
            return
        except Exception as error:  # noqa: BLE001
            logger.exception("Nieoczekiwany błąd eksportu CSV")
            self.show_error(f"Nie udało się zapisać pliku CSV: {error}")
            return
        self.notify(f"Zapisano zbiór danych: {saved}", "success")

    def reset_dataset(self) -> None:
        """Przywraca dane źródłowe po potwierdzeniu użytkownika."""
        if self.session is None:
            self.notify("Brak zbioru danych do przywrócenia.", "warning")
            return
        if not self.confirm(
            "Przywracanie danych źródłowych",
            "Przywrócić pierwotny zbiór danych? Wszystkie zmiany robocze "
            "zostaną odrzucone. Historia operacji pozostanie zapisana.",
        ):
            return
        self.session.reset()
        self.last_operation_message = (
            "Przywrócono dane źródłowe. Zmiany robocze zostały odrzucone."
        )
        self._invalidate_cache()
        self.refresh_all()
        self.notify("Przywrócono dane źródłowe.", "success")

    # ------------------------------------------------------------------
    # Komunikaty
    # ------------------------------------------------------------------
    def notify(self, message: str, kind: str = "info") -> None:
        """Wyświetla powiadomienie typu toast."""
        if kind == "error":
            logger.error("Komunikat błędu: %s", message)
        self._toast.show(message, kind=kind)

    def show_error(self, message: str | Exception) -> None:
        """Prezentuje błąd użytkownikowi bez przerywania działania aplikacji."""
        text = str(message)
        self.notify(text, "error")

    def confirm(self, title: str, message: str) -> bool:
        """Prosi użytkownika o potwierdzenie operacji destrukcyjnej."""
        return bool(
            messagebox.askyesno(title, message, parent=self, icon="warning")
        )

    # ------------------------------------------------------------------
    # Zamknięcie
    # ------------------------------------------------------------------
    def _on_close(self) -> None:
        self.destroy()


__all__ = ["MainWindow"]
