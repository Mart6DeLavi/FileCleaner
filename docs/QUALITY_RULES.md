# Reguły jakości danych

Dokument opisuje walidację zakresu, wykrywanie duplikatów, metodę IQR oraz
operacje naprawcze dostępne w aplikacji. Wszystkie obliczenia wykonuje warstwa
`core`, niezależnie od interfejsu graficznego.

## 1. Walidacja zakresu

Klasa `RangeValidator` sprawdza, czy wartości kolumny numerycznej mieszczą się
w przedziale domkniętym `[minimum, maximum]`.

```python
validator = RangeValidator()
result = validator.validate(dataframe, "score", 0, 100)
```

### 1.1. Zasady

- Kolumna musi istnieć i mieć typ numeryczny (bez `bool`).
- Granice muszą być liczbami; `minimum <= maximum`.
- Wartości równe granicom są **poprawne**.
- Wartości `NaN` nie są błędne — trafiają do `missing_count`.
- Walidacja **nie modyfikuje** zbioru danych.
- Wiersze naruszające regułę można pobrać przez `invalid_rows`,
  a spełniające przez `valid_rows`.

### 1.2. Wynik

`RangeValidationResult` zawiera:

| Pole | Znaczenie |
| --- | --- |
| `total_rows` | liczba wszystkich wierszy |
| `valid_count` | wartości w zakresie |
| `invalid_count` | wartości poza zakresem |
| `missing_count` | wartości brakujące (pominięte) |
| `below_count` | wartości mniejsze od minimum |
| `above_count` | wartości większe od maksimum |
| `invalid_indices` | indeksy wierszy niepoprawnych |
| `invalid_values` | wartości niepoprawne |
| `all_valid` | czy brak wartości niepoprawnych |

Zachodzi zależność:

```text
total_rows = valid_count + invalid_count + missing_count
invalid_count = below_count + above_count
```

### 1.3. Błędy

- brak kolumny → `DataValidationError`,
- kolumna tekstowa → `DataValidationError`,
- minimum > maximum → `DataValidationError` z komunikatem po polsku,
- granica nieliczbowa lub `NaN` → `DataValidationError`.

## 2. Duplikaty

Klasa `DuplicateDetector` oferuje trzy operacje:

| Metoda | Wynik |
| --- | --- |
| `count(df, subset=None)` | liczba duplikatów bez pierwszego wystąpienia |
| `find_duplicates(df, subset=None)` | kopia wierszy będących duplikatami |
| `find_all_occurrences(df, subset=None)` | wszystkie wystąpienia, także pierwsze |

Domyślnie porównywane są wszystkie kolumny. Można podać listę kolumn klucza.
Pojedynczy tekst zamiast listy jest błędem, podobnie jak nieistniejąca kolumna.

Usuwanie duplikatów (`DataCleaner.remove_duplicates`) zostawia pierwsze
wystąpienie i raportuje liczbę usuniętych wierszy w `affected_rows`.

## 3. Wartości odstające — metoda IQR

Klasa `IQRDetector` stosuje rozstęp międzykwartylowy:

```text
IQR = Q3 - Q1
dolna granica = Q1 - k × IQR
górna granica = Q3 + k × IQR
```

Domyślny współczynnik `k = 1.5`. Użytkownik może go zmienić w GUI; musi być
liczbą dodatnią. Wartości poza granicami są outlierami.

### 3.1. Przypadki szczególne

- **Kolumna stała** (`IQR = 0`) — nie ma outlierów; wynik ma
  `is_constant=True`, a granice są równe wartości stałej.
- **Kolumna bez wartości numerycznych** — `OutlierDetectionError`.
- **Kolumna tekstowa** — `DataValidationError`.
- **Współczynnik ≤ 0** — `DataValidationError`.
- Braki są pomijane przy liczeniu kwartyli i nie są outlierami.

### 3.2. Wynik

`IQRResult` zawiera:

- `column`, `q1`, `q3`, `iqr`,
- `lower_bound`, `upper_bound`,
- `outlier_count`, `total_values`, `outlier_pct`,
- `outlier_indices`, `outlier_values`,
- `is_constant`, `factor`.

Kwartyle liczone są metodą domyślną pandas (`linear`), tak samo jak w profilu.
Dzięki temu liczby w widoku jakości i na pulpicie są spójne.

### 3.3. Akcje

| Akcja | Metoda | Efekt | Potwierdzenie |
| --- | --- | --- | --- |
| Oznacz | `OutlierHandler.mark` | dodaje kolumnę `is_outlier` (bool) | nie |
| Usuń | `OutlierHandler.remove` | usuwa wiersze z outlierami | tak |
| Przytnij | `OutlierHandler.clip` | zamienia outliery na bliższą granicę (winsoryzacja) | tak |

Oznaczenie nie zmienia wartości. Usunięcie zmienia liczbę wierszy. Przytnięcie
zachowuje liczbę wierszy, ale zmienia wartości skrajne. Wszystkie akcje
tworzą wpis w dzienniku audytu.

## 4. Czyszczenie braków

`DataCleaner` udostępnia:

| Metoda | Działanie | Wymagania |
| --- | --- | --- |
| `remove_missing_rows` | usuwa wiersze z brakami | opcjonalny podzbiór kolumn |
| `remove_missing_columns` | usuwa kolumny, których udział braków przekracza próg | próg 0–1; nie można usunąć wszystkich kolumn |
| `fill_missing(..., "mean")` | wypełnia średnią | kolumna numeryczna |
| `fill_missing(..., "median")` | wypełnia medianą | kolumna numeryczna |
| `fill_missing(..., "mode")` | wypełnia dominantą | co najmniej jedna wartość |
| `fill_missing(..., "constant")` | wypełnia stałą | stała niepusta; dla kolumny numerycznej musi być liczbą |
| `fill_missing_constant` | skrót dla stałej | jak wyżej |

Wypełnianie nie zmienia typu kolumny na tekst: dla kolumny numerycznej
wstawiana jest liczba. Przecinek dziesiętny w stałej jest akceptowany.

Jeśli kolumna nie ma braków, operacja jest poprawna i zwraca
`affected_values=0` — nie jest to błąd.

## 5. Konwersja wartości na liczby

`DataCleaner.convert_to_numeric(df, column, invalid_policy)` obsługuje:

- `"to_nan"` — każda niekonwertowalna wartość staje się `NaN`,
- `"keep"` — wartości konwertowalne stają się liczbami, a niepoprawne teksty
  pozostają bez zmian.

Liczba zmienionych wartości jest raportowana w `affected_values`. Jeśli
kolumna jest już numeryczna, operacja nie zmienia danych i zwraca opis
„Kolumna … już zawiera wartości numeryczne”.

## 6. Oczekiwane wyniki dla danych przykładowych

### 6.1. `sample_basic.csv`

- 20 wierszy × 6 kolumn,
- 0 braków, 0 duplikatów, 0 outlierów,
- ocena jakości 100, etykieta **Bardzo dobra**.

### 6.2. `sample_missing_values.csv`

- 12 wierszy × 5 kolumn, separator `;`,
- 9 braków: `age` 3, `income` 3, `city` 2, `education` 1,
- 9 wierszy zawiera co najmniej jeden brak,
- średnia wieku (9 wartości) ≈ 36,889, mediana 36,
- średnia dochodu ≈ 6444,44, mediana 6200,
- dominanta miasta: Warszawa (5 wystąpień, 50%),
- dominanta wykształcenia: wyższe (7 wystąpień).

### 6.3. `sample_quality_issues.csv`

- 15 wierszy × 5 kolumn, separator `,`,
- 2 braki: `income` (wiersz 10) i `city` (wiersz 12),
- 2 pełne duplikaty (wiersze o `id` 2 i 7),
- `age` jest tekstowa z powodu wartości `dwadzieścia` i `brak` (2 niepoprawne),
- `score` zawiera 2 wartości poza zakresem 0–100: `-10` i `120`,
- zakres `score` 0–100: 13 poprawnych, 2 niepoprawne, 1 poniżej, 1 powyżej,
  0 braków,
- `income` IQR: Q1 = 5525, Q3 = 8400, IQR = 2875,
  granice = 1212,5–12712,5, outliery = 2 (250000 i 300000),
- `score` IQR: outliery = 2 (-10 i 120),
- łącznie 4 outliery; ocena jakości ≈ 93,38, etykieta **Bardzo dobra**.

Po konwersji `age` do liczb z polityką `to_nan` powstają 2 braki. Po usunięciu
duplikatów pozostaje 13 wierszy. Po przytnięciu outlierów `income` maksimum
wynosi 12712,5, a `score` mieści się w granicach IQR.

## 7. Zasady bezpieczeństwa

- Wszystkie operacje działają na kopiach; oryginał jest zawsze dostępny.
- Operacje usuwające dane wymagają potwierdzenia w GUI.
- Reset przywraca oryginał, ale nie usuwa historii audytu.
- Każda operacja dodaje wpis z parametrami, liczbą wierszy i opisem.
- Błąd jednej operacji nie zmienia stanu sesji.
