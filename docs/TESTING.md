# Testy

## 1. Uruchamianie

```bash
python -m pytest
python -m pytest --cov=src/data_quality_studio --cov-report=term-missing
```

Konfiguracja znajduje się w `pytest.ini`:

```ini
[pytest]
pythonpath = . src
testpaths = tests
addopts = -ra --strict-markers
markers =
    gui: testy wymagające środowiska graficznego Tk
filterwarnings =
    ignore::DeprecationWarning
    ignore::PendingDeprecationWarning
```

`pythonpath` pozwala importować pakiet bez instalowania go w trybie edytowalnym.
Testy nie wymagają Git ani żadnego serwera.

## 2. Wynik bieżący

```text
122 passed
Pokrycie kodu: 82%
```

Liczba testów według plików:

| Plik | Testy | Zakres |
| --- | ---: | --- |
| `test_data_loader.py` | 12 | import, separator, kodowanie, BOM, błędy, normalizacja kolumn |
| `test_profiler.py` | 10 | profil kolumn i zbioru, ocena jakości, problemy |
| `test_cleaner.py` | 24 | braki, duplikaty, konwersja, outliery, walidacja parametrów |
| `test_quality_rules.py` | 13 | zakres, duplikaty, wiersze niepoprawne i poprawne |
| `test_outlier_detector.py` | 12 | IQR, przypadki szczególne, oznaczenie, usunięcie, klip |
| `test_audit_logger.py` | 10 | wpisy, tabela, eksport JSON/CSV, sesja i reset |
| `test_visualization.py` | 18 | walidacja wykresów, korelacje, fabryka, interpretacje |
| `test_exporters.py` | 14 | CSV, PNG/PDF/SVG, raporty audytu i profilu |
| `test_gui.py` | 9 | nawigacja, wczytanie, reset, canvas, komunikaty |
| **Razem** | **122** | |

## 3. Fixtures

Plik `tests/conftest.py` udostępnia:

| Fixture | Opis |
| --- | --- |
| `project_root` | katalog główny projektu |
| `test_data_dir` | katalog `test_data/` |
| `basic_path`, `missing_path`, `quality_path` | ścieżki do trzech plików CSV |
| `basic_dataframe` | dane `sample_basic.csv` |
| `missing_dataframe` | dane `sample_missing_values.csv` |
| `quality_dataframe` | dane `sample_quality_issues.csv` |
| `basic_session` | sesja z danymi podstawowymi |
| `gui_app` | okno aplikacji bez danych |
| `gui_app_with_data` | okno z danymi podstawowymi |

Fixture'y GUI są pomijane (`pytest.skip`), jeśli Tk nie może utworzyć okna.
Dzięki temu testy logiki działają także w środowisku bez wyświetlacza.

## 4. Oczekiwane wyniki — `sample_basic.csv`

| Metryka | Wartość |
| --- | --- |
| Wiersze × kolumny | 20 × 6 |
| Separator | `,` |
| Braki | 0 |
| Duplikaty | 0 |
| Outliery | 0 |
| Ocena jakości | 100,00 |
| Etykieta | Bardzo dobra |
| Problemy | `Nie wykryto istotnych problemów jakościowych.` |

Testy sprawdzają też statystyki kolumny `age` względem pandas oraz brak
modyfikacji danych przy walidacji.

## 5. Oczekiwane wyniki — `sample_missing_values.csv`

| Metryka | Wartość |
| --- | --- |
| Wiersze × kolumny | 12 × 5 |
| Separator | `;` |
| Braki łącznie | 9 |
| Braki `age` | 3 |
| Braki `income` | 3 |
| Braki `city` | 2 |
| Braki `education` | 1 |
| Wiersze z jakimkolwiek brakiem | 9 |
| Procent braków | 15,00% |

Statystyki po odrzuceniu braków:

- `age`: 9 wartości, suma 332, średnia ≈ 36,889, mediana 36,
- `income`: 9 wartości, suma 58000, średnia ≈ 6444,44, mediana 6200,
- `city`: dominanta Warszawa, 5 wystąpień, 50%,
- `education`: dominanta wyższe, 7 wystąpień.

Po usunięciu wierszy z brakami pozostają 3 wiersze. Po usunięciu kolumn z
brakiem progu 0,20 usuwane są `age` i `income`.

## 6. Oczekiwane wyniki — `sample_quality_issues.csv`

| Metryka | Wartość |
| --- | --- |
| Wiersze × kolumny | 15 × 5 |
| Separator | `,` |
| Braki | 2 (`income`, `city`) |
| Duplikaty | 2 |
| Wszystkie wystąpienia duplikatów | 4 |
| Outliery `income` | 2 |
| Outliery `score` | 2 |
| Outliery łącznie | 4 |
| Ocena jakości | 93,38 |
| Etykieta | Bardzo dobra |

Walidacja zakresu `score` ∈ [0, 100]:

| Pole | Wartość |
| --- | ---: |
| Wiersze | 15 |
| Poprawne | 13 |
| Niepoprawne | 2 |
| Poniżej minimum | 1 |
| Powyżej maksimum | 1 |
| Braki pominięte | 0 |
| Wartości niepoprawne | -10, 120 |

IQR dla `income` (14 wartości, bez jednego braku):

| Pole | Wartość |
| --- | ---: |
| Q1 | 5525 |
| Q3 | 8400 |
| IQR | 2875 |
| Dolna granica | 1212,5 |
| Górna granica | 12712,5 |
| Outliery | 250000, 300000 |

IQR dla `score` daje outliery `-10` i `120`. Współczynnik 200 eliminuje
wszystkie outliery `income`, co również jest testowane.

Konwersja `age` do liczb z polityką `to_nan` daje 2 braki. Polityka `keep`
zostawia teksty `dwadzieścia` i `brak`. Po usunięciu duplikatów zostaje 13
wierszy. Po przytnięciu `income` maksimum wynosi 12712,5.

## 7. Testy GUI

Testy GUI mają marker `gui` i sprawdzają:

- tworzenie okna bez danych i z danymi,
- obecność sześciu widoków,
- przełączanie widoków i odporność na nieznany klucz,
- odświeżanie wszystkich widoków,
- wczytanie pliku w trybie blokującym,
- brak awarii po błędzie wczytania,
- reset po podmianie funkcji potwierdzenia,
- osadzenie i wyczyszczenie figury w `ChartCanvas`,
- wyświetlanie powiadomień i błędów.

Testy nie otwierają modalnych okien dialogowych. Operacje wymagające
potwierdzenia są testowane przez podmianę `app.confirm` na funkcję zwracającą
`True`.

## 8. Pokrycie kodu

Bieżący pomiar:

```text
TOTAL   3081 stmts   566 miss   82%
```

Najlepiej pokryte moduły: `config`, `utils.exceptions`, `audit_logger`,
`outlier_detector`, `quality_rules`, `session`, `stat_card`, `theme`.
Niższe pokrycie dotyczy gałęzi GUI związanych z oknami dialogowymi oraz
rzadkich ścieżek błędów zapisu plików — są one trudne do wywołania w testach
jednostkowych bez interakcji użytkownika.

Pokrycie nie jest celem samym w sobie. Priorytetem są testy reguł domenowych,
przypadków brzegowych i integralności danych.

## 9. Testy ręczne

Po zmianach warto wykonać krótką listę kontrolną:

1. `python main.py` — okno startowe bez danych.
2. Wczytaj `test_data/sample_basic.csv` — pulpit pokazuje 20 × 6 i jakość 100.
3. Wczytaj `sample_missing_values.csv` — sprawdź 9 braków i separator `;`.
4. Wczytaj `sample_quality_issues.csv` — sprawdź 2 duplikaty i 4 outliery.
5. Wykonaj walidację `score` 0–100 — 2 niepoprawne.
6. Wypełnij braki, usuń duplikaty, przytnij outliery.
7. Wygeneruj wszystkie pięć typów wykresów i zapisz po jednym w każdym formacie.
8. Wyeksportuj CSV i wczytaj go ponownie.
9. Wyeksportuj historię JSON i CSV.
10. Wykonaj reset i sprawdź, czy dane wróciły do stanu początkowego.

## 10. Generowanie przykładów

```bash
python scripts/generate_examples.py
```

Skrypt tworzy w `outputs/`:

- `example_cleaned.csv`,
- `example_audit_report.json`,
- `example_audit_report.csv`,
- `example_profile_report.txt`,
- cztery wykresy (PNG, SVG, PDF).

Skrypt jest deterministyczny w zakresie operacji; znaczniki czasu w audycie
zależą od chwili uruchomienia.

## 11. Znane ograniczenia testów

- Testy GUI wymagają działającego Tk; w środowisku bez wyświetlacza są
  pomijane, więc pełny wynik 122 dotyczy środowiska z Tk.
- Nie są testowane rzeczywiste okna dialogowe systemu.
- Nie jest mierzona wydajność na zbiorach milionów wierszy.
- Testy nie sprawdzają wyglądu piksel po pikselu; weryfikują logikę i stan
  widgetów.
