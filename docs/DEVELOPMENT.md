# Rozwój lokalny

## 1. Zasady pracy

Projekt jest kompletnym katalogiem lokalnym. **Nie wymaga repozytorium Git,
commitów, gałęzi ani zdalnego serwera.** Wszystkie zmiany wykonuje się na
plikach w katalogu projektu, a weryfikacja polega na uruchomieniu testów i
aplikacji.

Zalecenia:

- pracuj w jednym katalogu i regularnie uruchamiaj testy,
- nie usuwaj katalogu `test_data/` — testy i dokumentacja zależą od jego
  zawartości,
- pliki wynikowe zapisuj w `outputs/`, nie nadpisuj danych źródłowych,
- przed większą zmianą wykonaj kopię katalogu (np. archiwum ZIP).

## 2. Środowisko

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Weryfikacja:

```bash
python -c "import customtkinter, pandas, numpy, matplotlib, seaborn; print('OK')"
python main.py
python -m pytest -q
```

## 3. Układ kodu

```text
src/data_quality_studio/
├── app.py
├── config.py
├── core/           # logika bez GUI
├── visualization/  # wykresy i korelacje
├── exporters/      # zapis plików
├── gui/            # okno, komponenty, widoki
└── utils/          # wyjątki i walidatory
```

Zależności powinny płynąć w jedną stronę:

```text
gui → core / visualization / exporters → utils
```

Moduły `core` nie mogą importować `gui`. Warstwa `visualization` może korzystać
z `core` i `utils`, ale nie z widoków. `exporters` nie powinny znać GUI.

## 4. Konwencje

- **Język kodu:** identyfikatory po angielsku, komunikaty i docstringi po
  polsku.
- **Typowanie:** adnotacje typów w sygnaturach, `from __future__ import
  annotations` w plikach.
- **Docstringi:** klasa i metody publiczne opisane po polsku; format zbliżony
  do Google.
- **PEP 8:** maksymalnie 88–100 znaków w linii, czytelne nazwy, brak
  nieużywanych importów.
- **Ścieżki:** wyłącznie `pathlib.Path`, bez ręcznego składania stringów.
- **Logowanie:** `logging.getLogger(__name__)`; bez `print` w kodzie
  produkcyjnym (poza skryptem generującym przykłady).
- **Stan globalny:** brak mutowalnych zmiennych globalnych; konfiguracja to
  niemutowalne stałe, stan aplikacji żyje w `MainWindow` i `DataSession`.
- **Dane:** każda operacja zwraca nową ramkę; wejście nie jest modyfikowane.
- **Błędy:** wyjątki z hierarchii `DataQualityError` z polskim komunikatem.

## 5. Dodawanie operacji czyszczenia

1. Dodaj metodę do `DataCleaner` w `core/cleaner.py`.
2. Przyjmij `pd.DataFrame` i parametry, zwróć `CleaningResult`.
3. Użyj walidatorów z `utils/validators.py`.
4. Wypełnij `operation`, `parameters`, `affected_rows`, `affected_values` i
   `description` — te pola zasilają audyt.
5. Nie modyfikuj wejściowej ramki; użyj `copy(deep=True)`.
6. Dodaj testy w `tests/test_cleaner.py`, w tym przypadki błędne.
7. Podłącz operację w `gui/views/cleaning_view.py` przez `_apply_result`.
8. Zaktualizuj [`QUALITY_RULES.md`](QUALITY_RULES.md) i
   [`API_REFERENCE.md`](API_REFERENCE.md).

Przykładowy szkielet:

```python
def drop_column(self, dataframe: pd.DataFrame, column: str) -> CleaningResult:
    require_dataframe(dataframe)
    require_column(dataframe, column)
    new_dataframe = dataframe.drop(columns=[column]).copy(deep=True)
    return CleaningResult(
        dataframe=new_dataframe,
        rows_before=len(dataframe),
        rows_after=len(new_dataframe),
        affected_columns=[column],
        description=f"Usunięto kolumnę „{column}”.",
        operation="drop_column",
        parameters={"column": column},
    )
```

## 6. Dodawanie typu wykresu

1. Dodaj wartość do `ChartType` i etykietę w `label`.
2. Rozszerz `ChartSpec`, jeśli potrzebne są nowe parametry.
3. Dodaj walidację w `ChartValidator.validate`.
4. Dodaj metodę rysującą i wpis w słowniku `create` w `ChartFactory`.
5. Dodaj interpretację w `describe`.
6. Rozszerz formularz `VisualizationView` i mapę etykiet.
7. Dodaj testy w `tests/test_visualization.py` oraz eksport w
   `tests/test_exporters.py`.
8. Zaktualizuj [`VISUALIZATIONS.md`](VISUALIZATIONS.md).

Wykres musi być budowany na `matplotlib.figure.Figure` przekazanej do metody;
nie używaj `pyplot.show()` ani globalnego stanu.

## 7. Dodawanie widoku

1. Utwórz klasę w `gui/views/` dziedziczącą po `BaseView`.
2. Ustaw `view_key`, `view_title`, `view_subtitle`.
3. Zbuduj ciało w `_build_body`, używając `make_card`.
4. Zaimplementuj `refresh` i `on_show`.
5. Dodaj import w `gui/views/__init__.py`.
6. Dopisz widok do `view_classes` w `MainWindow._build_layout`.
7. Dodaj pozycję w `NAV_ITEMS` w `gui/components/sidebar.py`.
8. Sprawdź, czy `refresh_all` i test `test_all_views_refresh_with_dataset`
   obejmują nowy widok.

## 8. Testowanie zmian

```bash
python -m pytest -q
python -m pytest tests/test_cleaner.py -q
python -m pytest -k "outlier" -q
python -m pytest --cov=src/data_quality_studio --cov-report=term-missing
```

Zasady:

- nowa funkcja wymaga testu pozytywnego i co najmniej jednego testu błędu,
- testy nie mogą zależeć od kolejności uruchamiania,
- testy GUI oznaczaj markerem `gui`,
- nie otwieraj modalnych okien w testach; podmieniaj `confirm`,
- nie modyfikuj plików w `test_data/` bez aktualizacji dokumentacji i
  oczekiwanych wartości.

## 9. Generowanie przykładów

```bash
python scripts/generate_examples.py
```

Skrypt nadpisuje pliki w `outputs/` i wypisuje ścieżki oraz końcową ocenę
jakości. Jest przydatny po zmianie logiki czyszczenia lub wyglądu wykresów.

## 10. Diagnostyka

| Problem | Rozwiązanie |
| --- | --- |
| `ModuleNotFoundError: data_quality_studio` | uruchamiaj przez `python main.py` lub ustaw `PYTHONPATH=src` |
| Brak Tk | zainstaluj Tkinter (`python3-tk` na Linuksie) |
| Testy GUI pomijane | brak wyświetlacza; uruchom w środowisku graficznym |
| Wykresy nie zapisują się | sprawdź uprawnienia katalogu `outputs/` |
| Błędne polskie znaki | wskaż kodowanie ręcznie lub sprawdź źródło pliku |
| Dziwne typy kolumn | użyj konwersji wartości w widoku czyszczenia |

Logi trafiają do konsoli. Przy błędzie warto uruchomić `python main.py` z
terminala i zachować pełny komunikat.

## 11. Czyszczenie środowiska

Jeśli projekt jest przekazywany dalej, można usunąć wyłącznie artefakty
lokalne:

- `.venv/`,
- `__pycache__/`, `.pytest_cache/`, `.coverage`,
- pliki tymczasowe w `outputs/` poza przykładami.

Nie usuwaj `outputs/.gitkeep`, `test_data/`, `docs/` ani `requirements.txt`.
Projekt nie zawiera etapu publikacji ani wdrażania — uruchomienie lokalne jest
jedynym wymaganym trybem pracy.
