"""Smoke testy interfejsu graficznego CustomTkinter."""

from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = pytest.mark.gui


def test_main_window_without_dataset(gui_app) -> None:
    """Okno startowe ma wszystkie widoki i nie zawiera danych."""
    assert gui_app.has_dataset is False
    assert gui_app.dataframe is None
    assert set(gui_app.views) == {
        "dashboard",
        "data",
        "quality",
        "cleaning",
        "visualization",
        "history",
    }
    assert gui_app.current_view_key == "dashboard"
    assert gui_app.get_profile() is None
    assert gui_app.get_issues() == []


def test_navigation_between_views(gui_app) -> None:
    """Każdy widok można pokazać bez błędu."""
    for key in gui_app.views:
        gui_app.show_view(key)
        assert gui_app.current_view_key == key
    gui_app.show_view("nieistniejący")
    assert gui_app.current_view_key == "history"


def test_main_window_with_dataset(gui_app_with_data) -> None:
    """Okno z danymi udostępnia profil i statystyki."""
    assert gui_app_with_data.has_dataset is True
    dataframe = gui_app_with_data.dataframe
    assert dataframe.shape == (20, 6)
    profile = gui_app_with_data.get_profile()
    assert profile.rows == 20
    assert profile.columns == 6
    assert profile.quality_label == "Bardzo dobra"
    assert gui_app_with_data.get_issues() == [
        "Nie wykryto istotnych problemów jakościowych."
    ]


def test_all_views_refresh_with_dataset(gui_app_with_data) -> None:
    """Wszystkie widoki odświeżają się przy wczytanych danych."""
    for key in gui_app_with_data.views:
        gui_app_with_data.show_view(key)
        gui_app_with_data.dataset_changed()
        assert gui_app_with_data.current_view_key == key


def test_load_file_blocking(gui_app, quality_path: Path) -> None:
    """Wczytanie pliku aktualizuje sesję i przełącza na widok danych."""
    gui_app.load_file(quality_path, blocking=True)
    assert gui_app.has_dataset
    assert gui_app.session.rows == 15
    assert gui_app.session.columns == 5
    assert gui_app.current_view_key == "data"
    assert gui_app.session.metadata.file_name == "sample_quality_issues.csv"


def test_load_missing_file_does_not_crash(gui_app, tmp_path: Path) -> None:
    """Błąd wczytywania jest prezentowany, ale aplikacja działa dalej."""
    gui_app.load_file(tmp_path / "nie_ma.csv", blocking=True)
    assert gui_app.has_dataset is False
    assert gui_app.current_view_key == "dashboard"


def test_reset_restores_original(gui_app_with_data) -> None:
    """Reset przywraca dane źródłowe (potwierdzenie jest podmieniane)."""
    session = gui_app_with_data.session
    session.replace_working_without_audit(session.working.iloc[:5])
    assert gui_app_with_data.session.rows == 5
    gui_app_with_data.confirm = lambda *args, **kwargs: True  # type: ignore[method-assign]
    gui_app_with_data.reset_dataset()
    assert gui_app_with_data.session.rows == 20
    assert gui_app_with_data.session.history[-1].operation == "reset_dataset"
    assert "Przywrócono" in gui_app_with_data.last_operation_message


def test_chart_canvas_embeds_figure(gui_app) -> None:
    """Canvas osadza figurę Matplotlib i potrafi ją wyczyścić."""
    from matplotlib.figure import Figure

    canvas = gui_app.views["visualization"]._chart_canvas
    assert canvas.has_figure is False
    figure = Figure(figsize=(4, 3))
    figure.add_subplot(111).plot([0, 1], [0, 1])
    canvas.show_figure(figure)
    assert canvas.has_figure is True
    assert canvas.figure is figure
    canvas.clear()
    assert canvas.has_figure is False


def test_notify_and_show_error(gui_app) -> None:
    """Powiadomienia i błędy nie przerywają działania aplikacji."""
    gui_app.notify("Gotowe.", "success")
    gui_app.show_error("Przykładowy błąd.")
    gui_app.show_error(RuntimeError("Wyjątek"))
