# Dokumentacja projektu — indeks

**Data Quality & Visualization Studio** to desktopowa aplikacja w Pythonie do
wczytywania, profilowania, walidacji, czyszczenia i wizualizacji danych CSV.
Interfejs użytkownika zbudowano w CustomTkinter, a obliczenia wykonują pandas,
NumPy, Matplotlib i Seaborn.

## Szybki start

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python main.py
```

Testy:

```bash
python -m pytest
python -m pytest --cov=src/data_quality_studio --cov-report=term-missing
```

Przykładowe dane znajdują się w katalogu `test_data/`, a gotowe wyniki
(oczyszczony CSV, raport audytu, raport profilu i cztery wykresy) w `outputs/`.

## Mapa dokumentacji

| Dokument | Zawartość |
| --- | --- |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | warstwy aplikacji, przepływ danych, odpowiedzialności modułów, wątki i obsługa błędów |
| [`USER_GUIDE.md`](USER_GUIDE.md) | instalacja, uruchomienie i krok po kroku obsługa wszystkich widoków |
| [`DATA_PROCESSING.md`](DATA_PROCESSING.md) | import CSV, wykrywanie separatora i kodowania, podgląd, profilowanie i ocena jakości |
| [`QUALITY_RULES.md`](QUALITY_RULES.md) | walidacja zakresu, duplikaty, metoda IQR, akcje na outlierach, konwersja typów |
| [`VISUALIZATIONS.md`](VISUALIZATIONS.md) | typy wykresów, wymagane kolumny, parametry, interpretacje i eksport |
| [`TESTING.md`](TESTING.md) | organizacja testów, fixtures, oczekiwane wyniki dla trzech zbiorów, pokrycie kodu |
| [`API_REFERENCE.md`](API_REFERENCE.md) | publiczne klasy, funkcje, sygnatury i wyjątki warstwy domenowej |
| [`DEVELOPMENT.md`](DEVELOPMENT.md) | lokalny rozwój bez repozytorium Git, konwencje, dodawanie funkcji, diagnostyka |
| [`LIMITATIONS.md`](LIMITATIONS.md) | świadome ograniczenia projektu i możliwe kierunki rozwoju |

Dokumentacja główna i instrukcja instalacji znajdują się także w
[`../README.md`](../README.md).

## Struktura katalogów

```text
.
├── main.py                  # uruchomienie aplikacji
├── src/data_quality_studio/ # kod źródłowy pakietu
├── tests/                   # 122 testy automatyczne
├── test_data/               # trzy przykładowe zbiory CSV
├── outputs/                 # przykładowe wyniki działania
├── docs/                    # niniejsza dokumentacja
├── scripts/                 # generator przykładów
├── requirements.txt
├── pytest.ini
├── LICENSE
└── README.md
```

## Stan projektu

- Wersja: **1.0.0**.
- Wymagany Python: **3.11+** (weryfikowano na 3.12.6).
- Testy: **122 passed**, pokrycie kodu **82%**.
- Interfejs i dokumentacja: **w języku polskim**; identyfikatory kodu
  pozostają w języku angielskim.
- Projekt nie wymaga repozytorium Git ani żadnego zdalnego serwisu.

## Wykorzystanie AI

Kod, testy i dokumentacja powstały przy wsparciu asystenta AI. Wszystkie
artefakty uruchomiono i zweryfikowano lokalnie. Autor projektu ponosi
odpowiedzialność za treść, poprawność i zgodność z wymaganiami uczelni.

## Autor

[Imię i nazwisko autora] — projekt zaliczeniowy z przedmiotu Programowanie V.
