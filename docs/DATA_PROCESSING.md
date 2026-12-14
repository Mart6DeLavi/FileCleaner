# Przetwarzanie danych: import, podgląd i profilowanie

## 1. Wczytywanie CSV

Za import odpowiada klasa `CsvLoader` z modułu
`data_quality_studio.core.data_loader`. Publiczna metoda:

```python
CsvLoader().load(path, separator=None, encoding=None) -> LoadedDataset
```

Parametry:

- `path` — ścieżka do pliku CSV lub TXT,
- `separator` — `None` oznacza automatyczne wykrywanie; dozwolone są przecinek,
  średnik, tabulator i pionowa kreska,
- `encoding` — `None` oznacza automatyczne wykrywanie; można wymusić jedno z
  kodowań obsługiwanych przez aplikację.

Wynik `LoadedDataset` zawiera:

| Pole | Znaczenie |
| --- | --- |
| `dataframe` | wczytane dane pandas |
| `path` | ścieżka pliku |
| `separator` | faktycznie użyty separator |
| `encoding` | faktycznie użyte kodowanie |
| `metadata` | `DatasetMetadata` z nazwą, rozmiarem i czasem wczytania |

### 1.1. Sprawdzenia wstępne

Przed odczytem aplikacja:

1. sprawdza, czy ścieżka istnieje — w przeciwnym razie zgłasza
   `MissingFileError` z komunikatem „Plik … nie istnieje”,
2. sprawdza, czy plik nie jest pusty,
3. próbuje odczytać tekst, aby zweryfikować kodowanie,
4. odrzuca plik zawierający tylko nagłówek (`EmptyDatasetError`).

Wszystkie komunikaty są w języku polskim i nie zawierają surowych wyjątków
bibliotecznych.

### 1.2. Wykrywanie kodowania

Kolejność automatycznego wykrywania:

1. **BOM UTF-8** — jeśli plik zaczyna się od bajtów `EF BB BF`, używane jest
   `utf-8-sig`, a BOM jest usuwany z nazwy pierwszej kolumny.
2. **UTF-8** — próba ścisłego dekodowania.
3. **Windows-1250** (`cp1250`) — typowe kodowanie polskich plików z Windows.
4. **ISO-8859-2** (`iso-8859-2`) — kodowanie środkowoeuropejskie.
5. **Latin-1** (`latin-1`) — ostatnia możliwość, ponieważ dekoduje każdy bajt.

Jeśli użytkownik wskaże kodowanie ręcznie i odczyt się nie powiedzie,
aplikacja zgłasza `DataLoadError` z sugestią wybrania innego kodowania. Nie
przechodzi wtedy po cichu na inne kodowanie.

### 1.3. Wykrywanie separatora

Domyślnie używany jest `csv.Sniffer` z ograniczonym zestawem kandydatów:
przecinek, średnik, tabulator i pionowa kreska. Gdy Sniffer nie potrafi podjąć
decyzji, aplikacja liczy wystąpienia znaków w pierwszych liniach i wybiera
najbardziej prawdopodobny separator. Mechanizm zapasowy zapobiega błędnemu
traktowaniu całej linii jako jednej kolumny.

Separator można wymusić w widoku importu. Jest to przydatne dla plików z
nietypowymi danymi tekstowymi, które mylą automatykę.

### 1.4. Normalizacja nagłówków

Po odczycie aplikacja:

- usuwa znak BOM z pierwszej nazwy,
- usuwa białe znaki z początku i końca nazw,
- zamienia puste nazwy na `kolumna_<n>`,
- rozwiązuje konflikty duplikatów przez dodanie sufiksu `_2`, `_3` itd.

Dzięki temu dalsze operacje mogą bezpiecznie odwoływać się do nazw kolumn.

### 1.5. Typy danych

pandas wnioskuje typy automatycznie. Kolumna może pozostać tekstowa, jeśli
zawiera choć jedną wartość niebędącą liczbą (np. `dwadzieścia`). Taka kolumna
nie jest traktowana jako numeryczna, dopóki użytkownik nie wykona konwersji w
widoku czyszczenia.

W podglądzie i profilu rozróżniane są rodzaje:

- **numeryczna** — typy całkowite i zmiennoprzecinkowe, z wyłączeniem `bool`,
- **kategoryczna** — tekst, `string`, `category` i wartości logiczne,
- **logiczna** — kolumny `bool`,
- **data** — kolumny daty/czasu,
- **inna** — pozostałe typy.

## 2. Podgląd danych

Widok **Dane i profil → Podgląd danych**:

- wyświetla tabelę `ttk.Treeview` z nagłówkami zawierającymi nazwę i typ,
- numeruje wiersze w kolumnie `Lp.`,
- dzieli dane na strony (50, 100, 250 lub 500 wierszy),
- pokazuje numer strony i łączną liczbę wierszy,
- zastępuje braki znakiem `—`,
- skraca wartości dłuższe niż 60 znaków,
- przewija zawartość w obu kierunkach.

Podgląd jest tylko do odczytu. Operacje zmieniające dane są dostępne w
widokach **Jakość danych** i **Czyszczenie**.

## 3. Profilowanie

Klasa `DatasetProfiler` buduje `DatasetProfile` oraz listę profili kolumn
`ColumnProfile`.

### 3.1. Metryki pojedynczej kolumny

Dla każdej kolumny obliczane są:

| Metryka | Opis |
| --- | --- |
| `dtype` | typ pandas, np. `int64`, `float64`, `object` |
| `kind` | rodzaj: numeryczna, kategoryczna, logiczna, data, inna |
| `non_null` | liczba niebrakujących wartości |
| `missing` | liczba braków |
| `missing_pct` | udział braków w procentach |
| `unique` | liczba unikalnych wartości (bez braków) |
| `mean`, `median`, `std` | statystyki tylko dla kolumn numerycznych |
| `minimum`, `maximum` | zakres tylko dla kolumn numerycznych |
| `q25`, `q50`, `q75` | kwartyle tylko dla kolumn numerycznych |
| `mode` | dominanta (najczęstsza wartość) |
| `mode_frequency` | liczba wystąpień dominanty |
| `mode_pct` | udział dominanty w procentach |

Statystyki numeryczne są liczone po odrzuceniu braków. Gdy kolumna nie ma
żadnej wartości, statystyki pozostają puste (`None`), a aplikacja nie zgłasza
błędu.

### 3.2. Metryki całego zbioru

`DatasetProfile` zawiera:

- `rows`, `columns`, `total_cells`,
- `total_missing` i `missing_pct`,
- `duplicate_rows` i `duplicate_pct`,
- listy kolumn numerycznych i kategorycznych,
- `outlier_count` i `outlier_details` (liczba outlierów per kolumna),
- `quality_score` i `quality_label`,
- listę `column_profiles`.

`duplicate_rows` oznacza liczbę powtórzeń bez pierwszego wystąpienia, zgodnie
z `pandas.DataFrame.duplicated(keep="first")`.

### 3.3. Ocena jakości

Ocena jest heurystyczna i mieści się w przedziale 0–100:

```text
score = 100
        - 55 × udział_braków
        - 25 × udział_duplikatów
        - 20 × udział_outlierów_w_komórkach_numerycznych
```

Udziały są ograniczone do zakresu 0–1, a wynik końcowy do 0–100 i zaokrąglony
do dwóch miejsc po przecinku.

Progi etykiet:

| Wynik | Etykieta |
| --- | --- |
| ≥ 90 | Bardzo dobra |
| ≥ 75 | Dobra |
| ≥ 55 | Przeciętna |
| ≥ 35 | Słaba |
| < 35 | Krytyczna |

Ocena służy do szybkiej orientacji, a nie do formalnej certyfikacji jakości.
Nie uwzględnia poprawności merytorycznej wartości, tylko kompletność,
powtarzalność i statystyczną nietypowość.

### 3.4. Wykrywanie problemów

`DatasetProfiler.detect_issues` zwraca listę tekstów po polsku. Wykrywane są:

- braki w każdej kolumnie (liczba i procent),
- pełne duplikaty wierszy,
- wartości odstające IQR w kolumnach numerycznych z co najmniej czterema
  wartościami i niezerową zmiennością,
- kolumny tekstowe, które wyglądają na liczby, ale nie zostały rozpoznane
  jako numeryczne.

Dla czystego zbioru zwracana jest jedna pozycja:
`Nie wykryto istotnych problemów jakościowych.`

## 4. Wydajność i limity

- Profil obejmuje wszystkie kolumny, ale tabela GUI jest przewijana.
- Podgląd nie ładuje całego zbioru do widżetu — tylko jedną stronę.
- `PROFILE_MAX_ROWS` rezerwuje limit dla przyszłego próbkowania; obecna wersja
  profiluje cały zbiór.
- Wszystkie dane są przetwarzane w pamięci. Dla bardzo dużych plików zalecany
  jest wcześniejszy podział lub próbkowanie poza aplikacją.

## 5. Przykładowe dane

| Plik | Wiersze | Kolumny | Separator | Najważniejsze cechy |
| --- | ---: | ---: | --- | --- |
| `sample_basic.csv` | 20 | 6 | `,` | brak braków, duplikatów i outlierów |
| `sample_missing_values.csv` | 12 | 5 | `;` | 9 braków w czterech kolumnach |
| `sample_quality_issues.csv` | 15 | 5 | `,` | 2 braki, 2 duplikaty, 4 outliery, 2 błędne wartości wieku |

Dokładne wartości oczekiwane znajdują się w [`TESTING.md`](TESTING.md).
