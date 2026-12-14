# Architektura aplikacji

## Cel i zasady

Aplikacja realizuje klasyczny podział na warstwę prezentacji, logiki domenowej
i infrastruktury. Najważniejsze zasady:

1. **Warstwa `core` nie importuje CustomTkinter ani Matplotlib.** Dzięki temu
   profilowanie, czyszczenie i audyt można testować bez uruchamiania okna.
2. **Dane źródłowe są niemodyfikowalne.** `DataSession` przechowuje głębokie
   kopie zbioru oryginalnego i roboczego; każda operacja zwraca nową ramkę.
3. **Jedno źródło prawdy o stanie.** Okno główne (`MainWindow`) posiada sesję
   danych i udostępnia ją widokom przez wyraźne metody (`get_profile`,
   `dataset_changed`, `notify`, `confirm`).
4. **Błędy nie zamykają aplikacji.** Wyjątki domenowe są przechwytywane na
   granicy GUI i prezentowane jako komunikaty toast w języku polskim.
5. **Konfiguracja jest niemutowalna.** `config.py` zawiera wyłącznie stałe:
   paletę, rozmiary, limity i domyślne parametry.

## Warstwy

```text
┌─────────────────────────────────────────────────────────────┐
│ GUI (CustomTkinter)                                         │
│ main_window.py, components/, views/                         │
│  • nawigacja, formularze, tabele, wykresy, komunikaty       │
└───────────────────────────┬─────────────────────────────────┘
                            │ wywołania metod, obiekty wynikowe
┌───────────────────────────▼─────────────────────────────────┐
│ Logika aplikacji                                            │
│ app.py, core/session.py, core/cleaner.py,                   │
│ core/profiler.py, core/quality_rules.py,                    │
│ core/outlier_detector.py, core/audit_logger.py              │
└───────────────────────────┬─────────────────────────────────┘
                            │ pandas / NumPy
┌───────────────────────────▼─────────────────────────────────┐
│ Wizualizacja i eksport                                      │
│ visualization/chart_validator.py, chart_factory.py,         │
│ correlation.py; exporters/*.py                              │
└─────────────────────────────────────────────────────────────┘
```

## Odpowiedzialności modułów

| Moduł | Odpowiedzialność |
| --- | --- |
| `main.py` | dodaje `src/` do `sys.path` i uruchamia `run()` |
| `app.py` | konfiguracja logowania, `create_app`, `open_dataset`, pętla zdarzeń |
| `config.py` | nazwa, wersja, ścieżki, paleta, czcionki, limity, parametry wykresów |
| `core/data_loader.py` | wczytywanie CSV, wykrywanie separatora i kodowania, normalizacja nagłówków |
| `core/models.py` | `DatasetMetadata`, `LoadedDataset`, `CleaningResult` |
| `core/profiler.py` | profile kolumn i zbioru, ocena jakości, lista problemów |
| `core/cleaner.py` | braki, duplikaty, konwersja typów, obsługa outlierów |
| `core/quality_rules.py` | walidacja zakresu i wykrywanie duplikatów |
| `core/outlier_detector.py` | metoda IQR, oznaczanie, usuwanie i winsoryzacja |
| `core/audit_logger.py` | wpisy audytu oraz eksport JSON/CSV |
| `core/session.py` | oryginał, kopia robocza, reset, integracja z audytem |
| `visualization/chart_validator.py` | typy wykresów, `ChartSpec`, walidacja parametrów |
| `visualization/chart_factory.py` | rysowanie figur Matplotlib/Seaborn i interpretacje |
| `visualization/correlation.py` | macierz korelacji, pary istotne, opisy siły |
| `exporters/csv_exporter.py` | zapis CSV w UTF-8 z wybranym separatorem |
| `exporters/chart_exporter.py` | zapis wykresów do PNG, PDF i SVG |
| `exporters/report_exporter.py` | raporty audytu JSON/CSV i raport profilu TXT |
| `gui/main_window.py` | okno, nawigacja, sesja, cache profilu, wczytywanie w tle |
| `gui/components/*` | sidebar, nagłówek, karta statystyki, tabela, canvas wykresu, toast |
| `gui/views/*` | sześć widoków funkcjonalnych |
| `utils/validators.py` | wspólne sprawdzenia typów, kolumn i zakresów |
| `utils/exceptions.py` | hierarchia wyjątków `DataQualityError` |

## Przepływ danych przy imporcie

1. Użytkownik wybiera plik w oknie dialogowym albo wpisuje ścieżkę.
2. `MainWindow.load_file` uruchamia wątek roboczy (domyślnie nieblokująco).
3. `CsvLoader().load`:
   - sprawdza istnienie i niepustość pliku,
   - ustala kodowanie (BOM → `utf-8-sig`, inaczej pierwsze działające z listy),
   - wykrywa separator przez `csv.Sniffer` z prostym mechanizmem zapasowym,
   - czyta dane przez `pandas.read_csv`,
   - normalizuje nazwy kolumn (BOM, białe znaki, duplikaty),
   - odrzuca pliki bez wierszy danych.
4. Wynik `LoadedDataset` wraca do wątku GUI przez `after(0, ...)`.
5. `MainWindow` tworzy `DataSession`, czyści cache, odświeża nagłówek i widoki
   oraz przełącza się na „Dane i profil”.

Wczytanie w tle zapobiega zamarznięciu interfejsu. Flaga `_loading` blokuje
uruchomienie drugiego importu w tym samym czasie.

## Cykl życia sesji

```text
CSV ──► LoadedDataset ──► DataSession
                              ├── _original  (kopia niemodyfikowalna)
                              ├── _working   (kopia robocza)
                              ├── metadata
                              └── audit (AuditLogger)
```

- `session.apply(result)` zapisuje nową ramkę roboczą i dodaje wpis audytu.
- `session.reset()` przywraca `_original` i również tworzy wpis `reset_dataset`.
- `session.working`, `session.original` i `session.dataframe` zwracają głębokie
  kopie, więc widok nie może przypadkowo zmienić stanu sesji.
- Historia operacji nie jest czyszczona przez reset — pozostaje pełnym śladem
  pracy użytkownika.

## Warstwa GUI

`MainWindow` dziedziczy po `ctk.CTk` i buduje układ:

```text
┌──────────────┬──────────────────────────────────────────────┐
│ Sidebar      │ Header: tytuł, nazwa pliku, status, akcje    │
│ (nawigacja)  ├──────────────────────────────────────────────┤
│              │ aktywny widok (jeden z sześciu)              │
└──────────────┴──────────────────────────────────────────────┘
```

Widoki dziedziczą po `BaseView`, który zapewnia nagłówek, karty, walidację
obecności danych i wspólną obsługę błędów. `MainWindow.refresh_all()` odświeża
wszystkie widoki w izolacji: wyjątek jednego widoku jest logowany i nie
przerywa odświeżania pozostałych.

Wykresy są tworzone jako `matplotlib.figure.Figure` (bez `pyplot`) i osadzane
przez `FigureCanvasTkAgg` w `ChartCanvas`. Dzięki temu aplikacja nie otwiera
osobnych okien Matplotlib.

## Motyw i wygląd

- Tryb ciemny CustomTkinter (`dark`), motyw `blue`.
- Tło `#0B1120`, panele `#111827`, karty `#1E293B`.
- Akcent `#3B82F6`, akcent pomocniczy `#06B6D4`.
- Statusy: sukces `#22C55E`, ostrzeżenie `#F59E0B`, błąd `#EF4444`.
- Tekst `#F8FAFC`, tekst pomocniczy `#94A3B8`.
- Tabele `ttk.Treeview` stylizowane ręcznie (`Studio.Treeview`) na ciemno.
- Czcionka interfejsu: Arial, rozmiary z `config.py`.

## Obsługa błędów

Hierarchia wyjątków:

```text
DataQualityError
├── DataLoadError
│   ├── MissingFileError
│   └── EmptyDatasetError
├── DataValidationError
├── CleaningError
├── OutlierDetectionError
├── VisualizationError
└── ExportError
```

- Warstwa domenowa rzuca wyjątki z czytelnym polskim komunikatem.
- `MainWindow.show_error` prezentuje błąd jako toast, bez modalnego okna i bez
  zamykania aplikacji.
- Operacje destrukcyjne (usunięcie wierszy, reset) wymagają potwierdzenia
  `messagebox.askyesno`.
- Błędy nieoczekiwane są logowane przez moduł `logging`; w GUI użytkownik
  otrzymuje ogólny komunikat.

## Wydajność

- Tabela podglądu pokazuje maksymalnie 500 wierszy na stronę, domyślnie 100.
- Długie komórki są skracane do 60 znaków.
- Profil liczy statystyki dla wszystkich kolumn, ale wyświetla je w tabeli
  przewijanej.
- Wczytanie pliku odbywa się w osobnym wątku; obliczenia profilu są cache'owane
  w `MainWindow` i unieważniane po każdej zmianie danych.

## Dalszy rozwój

Nowe operacje należy dodawać w warstwie `core` (jako metody zwracające
`CleaningResult`), a następnie podłączać w widoku. Nowe wykresy wymagają wpisu
w `ChartType`, walidacji w `ChartValidator` i metody rysującej w
`ChartFactory`. Szczegóły w [`DEVELOPMENT.md`](DEVELOPMENT.md).
