# Data Quality & Visualization Studio

Desktopowa aplikacja w języku Python do wczytywania, profilowania, walidacji,
czyszczenia i wizualizacji danych tabelarycznych CSV. Interfejs wykonano w
CustomTkinter w ciemnej, profesjonalnej stylistyce, a obliczenia realizują
pandas, NumPy, Matplotlib i Seaborn.

## Najważniejsze funkcje

- Import CSV z automatycznym wykrywaniem separatora (przecinek, średnik,
  tabulator, pionowa kreska) oraz kodowania (UTF-8, UTF-8 z BOM, Windows-1250,
  ISO-8859-2, Latin-1).
- Podgląd danych z podziałem na strony, przewijaniem i informacją o typach.
- Pełny profil kolumn: braki, unikalne wartości, statystyki numeryczne
  (średnia, mediana, odchylenie standardowe, min/max, kwartyle) i dominanta
  dla kolumn kategorycznych.
- Walidacja zakresu wartości z listą rekordów naruszających regułę.
- Detekcja wartości odstających metodą IQR (Q1, Q3, IQR, granice, liczba)
  oraz oznaczenie, usunięcie lub przytnięcie wartości.
- Czyszczenie danych: usuwanie braków, imputacja średnią/medianą/dominantą/stałą,
  usuwanie duplikatów, konwersja wartości tekstowych na liczby.
- Reset do danych źródłowych i dziennik audytu wszystkich operacji.
- Wykresy: histogram, wykres punktowy, pudełkowy, słupkowy oraz macierz
  korelacji, osadzone bezpośrednio w oknie aplikacji.
- Eksport wykresów do PNG, PDF i SVG, danych do CSV (UTF-8) oraz historii
  operacji do JSON i CSV.
- Komunikaty błędów w języku polskim; błąd pojedynczej operacji nie zamyka
  aplikacji.

## Wymagania

- Python 3.11 lub nowszy (projekt rozwijany i testowany na Pythonie 3.12).
- Tkinter dostępny w systemie (w standardzie instalatora Pythona na Windows
  i macOS; na Linuksie wymagany pakiet `python3-tk`).
- Zależności z pliku `requirements.txt`.

## Instalacja

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Uruchomienie

```bash
./run_app.sh          # skrypt bash: sprawdza zależności i uruchamia aplikację
python main.py        # alternatywnie bez skryptu
```

Skrypt `run_app.sh` automatycznie korzysta ze środowiska `.venv` lub `venv`,
jeśli takie istnieje. Po starcie aplikacja pokazuje pulpit z komunikatem o
braku danych. Kliknij „Wczytaj CSV” w nagłówku lub „Wczytaj plik CSV” na
pulpicie i wskaż plik. Przykładowe zbiory znajdują się w katalogu `test_data/`.

## Struktura projektu

```text
.
├── main.py
├── run_app.sh              # uruchamianie aplikacji
├── run_tests.sh            # testy z czytelnym podsumowaniem
├── requirements.txt
├── pytest.ini
├── README.md
├── LICENSE
├── src/data_quality_studio/
│   ├── app.py              # punkt wejścia i fabryka aplikacji
│   ├── config.py           # stałe, paleta, limity
│   ├── core/               # logika domenowa (bez zależności od GUI)
│   │   ├── data_loader.py
│   │   ├── profiler.py
│   │   ├── cleaner.py
│   │   ├── quality_rules.py
│   │   ├── outlier_detector.py
│   │   ├── audit_logger.py
│   │   ├── session.py
│   │   └── models.py
│   ├── visualization/      # walidacja, fabryka wykresów, korelacje
│   ├── exporters/          # eksport CSV, wykresów i raportów
│   ├── gui/                # okno główne, komponenty i widoki
│   └── utils/              # wyjątki i walidatory
├── test_data/              # trzy przykładowe zbiory CSV
├── tests/                  # testy jednostkowe i testy GUI
├── outputs/                # przykładowe wyniki i miejsce na eksporty
└── docs/                   # dokumentacja techniczna i użytkownika
```

## Przykładowe dane

| Plik | Separator | Opis |
| --- | --- | --- |
| `test_data/sample_basic.csv` | przecinek | 20 wierszy, 6 kolumn, dane poprawne |
| `test_data/sample_missing_values.csv` | średnik | 12 wierszy, 5 kolumn, 9 braków |
| `test_data/sample_quality_issues.csv` | przecinek | 15 wierszy, 5 kolumn, braki, duplikaty, outliery, błędne wartości |

Dokładne oczekiwane wyniki opisano w `docs/TESTING.md`.

## Typowy przepływ pracy

1. Wczytaj plik CSV i sprawdź podgląd oraz profil na pulpicie.
2. W widoku „Jakość danych” zwaliduj zakresy i wykryj wartości odstające.
3. W widoku „Czyszczenie” uzupełnij braki, usuń duplikaty lub popraw typy.
4. W widoku „Wizualizacja” zbuduj wykres i wyeksportuj go do PNG/PDF/SVG.
5. Wyeksportuj oczyszczony zbiór do CSV oraz historię operacji do JSON/CSV.

## Testy

```bash
./run_tests.sh        # kolorowy raport, pokrycie kodu i czas wykonania
python -m pytest
python -m pytest --cov=src/data_quality_studio --cov-report=term-missing
```

`run_tests.sh` przekazuje dodatkowe argumenty do pytest, np.
`./run_tests.sh -k profiler -v`. Testy GUI wymagają działającego środowiska
graficznego Tk. Szczegóły znajdują się w `docs/TESTING.md`.

## Dokumentacja

Indeks dokumentacji: [`docs/INDEX.md`](docs/INDEX.md).

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) – architektura i przepływ danych
- [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md) – instrukcja użytkownika
- [`docs/DATA_PROCESSING.md`](docs/DATA_PROCESSING.md) – import i profilowanie
- [`docs/QUALITY_RULES.md`](docs/QUALITY_RULES.md) – reguły jakości i outliery
- [`docs/VISUALIZATIONS.md`](docs/VISUALIZATIONS.md) – wykresy i eksport
- [`docs/TESTING.md`](docs/TESTING.md) – testy i oczekiwane wyniki
- [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md) – API modułów
- [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) – rozwój lokalny
- [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md) – ograniczenia

## Ograniczenia

Aplikacja przetwarza dane w pamięci i nie jest przeznaczona do bardzo dużych
zbiorów (rzędu milionów wierszy). Szczegółową listę ograniczeń przedstawiono w
`docs/LIMITATIONS.md`.

## Rozwój lokalny

Projekt nie wymaga repozytorium Git. Pracę można prowadzić w dowolnym katalogu
lokalnym: zmieniaj pliki, uruchamiaj `python -m pytest` po każdej zmianie i
weryfikuj działanie przez `python main.py`. Instrukcja rozwoju znajduje się w
`docs/DEVELOPMENT.md`.

## Wykorzystanie narzędzi AI

Projekt i dokumentacja powstały z wykorzystaniem asystenta AI (model językowy)
do generowania kodu, testów i tekstów dokumentacji. Wszystkie wyniki zostały
uruchomione i zweryfikowane lokalnie, a autor ponosi odpowiedzialność za
końcową treść i poprawność rozwiązania. Ujawnienie ma charakter informacyjny i
nie zastępuje wymaganych przez uczelnię zasad dotyczących korzystania z AI.

## Autor

[Imię i nazwisko autora] – projekt zaliczeniowy z przedmiotu Programowanie V.

## Licencja

Projekt udostępniany na licencji MIT – szczegóły w pliku [`LICENSE`](LICENSE).
