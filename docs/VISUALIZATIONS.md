# Wizualizacje

## 1. Przegląd

Widok **Wizualizacja** pozwala zbudować pięć typów wykresów:

| Typ | Klasa `ChartType` | Wymagane kolumny | Opcjonalne |
| --- | --- | --- | --- |
| Histogram | `HISTOGRAM` | X — numeryczna | liczba przedziałów, tytuł, etykiety |
| Wykres punktowy | `SCATTER` | X i Y — dwie różne numeryczne | kolorowanie (`hue`) po kategorycznej |
| Wykres pudełkowy | `BOX` | X — numeryczna | grupowanie po kategorycznej |
| Wykres słupkowy | `BAR` | X — kategoryczna | Y i agregacja, top-N |
| Macierz korelacji | `CORRELATION` | co najmniej dwie numeryczne | — |

Wykresy są budowane jako `matplotlib.figure.Figure` i osadzane w oknie przez
`FigureCanvasTkAgg`. Nie otwiera się osobne okno Matplotlib.

## 2. Parametry i walidacja

Konfiguracja jest opisana klasą `ChartSpec`:

```python
ChartSpec(
    chart_type=ChartType.HISTOGRAM,
    x="age",
    y=None,
    hue=None,
    title="",
    x_label="",
    y_label="",
    bins=20,
    aggregation="count",
    top_n=12,
)
```

`ChartValidator` sprawdza:

- czy zbiór nie jest pusty,
- czy typ wykresu jest znany,
- czy wybrane kolumny istnieją i mają właściwy typ,
- czy X i Y w wykresie punktowym są różne,
- czy liczba przedziałów mieści się w zakresie **2–200**,
- czy agregacja należy do zbioru `count`, `mean`, `sum`, `median`,
- czy dla agregacji innej niż `count` wybrano numeryczną kolumnę Y,
- czy top-N mieści się w zakresie **1–50**,
- czy dla macierzy korelacji są co najmniej dwie kolumny numeryczne.

Niepoprawna konfiguracja kończy się `DataValidationError` z komunikatem po
polsku. Formularz pokazuje tylko kolumny właściwe dla danego typu wykresu.

## 3. Opis typów

### 3.1. Histogram

- Rysuje rozkład wartości numerycznych.
- Domyślnie 20 przedziałów.
- Pokazuje linię średniej (przerywana) i mediany (kropkowana) oraz legendę.
- Interpretacja podaje liczbę obserwacji, średnią, medianę, min, max i
  wskazówkę o skośności (porównanie średniej i mediany).

### 3.2. Wykres punktowy

- Wymaga dwóch różnych kolumn numerycznych.
- Opcjonalne kolorowanie po kolumnie kategorycznej (`hue`).
- Wiersze z brakami w X lub Y są pomijane.
- Interpretacja zawiera współczynnik korelacji Pearsona, słowny opis siły oraz
  zdanie: **„Korelacja nie oznacza przyczynowości.”**

### 3.3. Wykres pudełkowy

- Rysuje rozkład jednej kolumny numerycznej.
- Opcjonalnie dzieli dane na grupy według kolumny kategorycznej.
- Outliery są widoczne jako czerwone punkty.
- Interpretacja podaje Q1, medianę, Q3 i liczbę wartości poza wąsami (IQR).

### 3.4. Wykres słupkowy

- X musi być kolumną kategoryczną.
- Tryb `count` pokazuje liczebność kategorii.
- Tryby `mean`, `sum`, `median` wymagają numerycznej kolumny Y i agregują jej
  wartości w grupach.
- Top-N ogranicza liczbę kategorii (domyślnie 12, maksymalnie 50).
- Etykiety wartości są dopisywane nad słupkami.
- Długie etykiety są obracane o 35 stopni.

### 3.5. Macierz korelacji

- Liczona jest macierz Pearsona dla wszystkich kolumn numerycznych.
- Kolory od czerwonego (ujemna) do niebieskiego (dodatnia), zakres -1…1.
- Wartości są opisywane liczbowo, gdy kolumn jest nie więcej niż 12.
- Pod wykresem zawsze widnieje ostrzeżenie:
  **„Korelacja nie oznacza przyczynowości.”**
- Interpretacja wskazuje najsilniejszą parę i liczbę par o `|r| ≥ 0,5`.

## 4. Interpretacje

`ChartFactory.describe` zwraca krótki tekst po polsku dopasowany do typu
wykresu. Interpretacje są opisowe, nie diagnostyczne:

- histogram — rozkład i skośność,
- punktowy — korelacja liniowa i liczba obserwacji,
- pudełkowy — kwartyle i liczba outlierów,
- słupkowy — najczęstsza kategoria lub najwyższa agregacja,
- korelacja — najsilniejsza zależność i zastrzeżenie o przyczynowości.

Opisy nie zmieniają danych i nie zapisują się automatycznie do raportu.

## 5. Eksport

Klasa `ChartExporter` obsługuje:

- **PNG** — domyślny format, rozdzielczość 150 DPI,
- **PDF** — wektorowy, dobry do druku,
- **SVG** — wektorowy, edytowalny.

Zapis używa `bbox_inches="tight"` i tła figury, więc ciemny motyw jest
zachowany. Brak rozszerzenia oznacza PNG. Inne rozszerzenia są odrzucane z
`DataValidationError`.

W GUI przyciski **PNG**, **PDF** i **SVG** otwierają okno wyboru miejsca,
domyślnie w katalogu `outputs/`.

## 6. Przykładowe artefakty

W katalogu `outputs/` znajdują się:

| Plik | Typ |
| --- | --- |
| `example_histogram_age.png` | histogram wieku po czyszczeniu |
| `example_scatter_age_income.svg` | zależność wieku i dochodu z kolorem miasta |
| `example_correlation_heatmap.pdf` | macierz korelacji |
| `example_bar_city.png` | liczebność miast |

Pliki odtwarza skrypt:

```bash
python scripts/generate_examples.py
```

## 7. Styl wykresów

- Tło figury: `#111827`, tło osi: `#1E293B`.
- Akcent: `#3B82F6`, akcent pomocniczy: `#06B6D4`.
- Średnia: `#F59E0B`, mediana: `#22C55E`, outliery: `#EF4444`.
- Siatka: `#334155` z niską przezroczystością.
- Tytuł i etykiety: `#F8FAFC`, wartości osi: `#94A3B8`.
- Czcionka wykresu jest dobierana przez Matplotlib; interfejs używa Arial.

## 8. Ograniczenia wizualizacji

- Brak interaktywnego przybliżania i przesuwania.
- Brak wykresów 3D i animacji.
- Macierz korelacji pokazuje tylko Pearsona (brak Spearmana w GUI).
- Wykres punktowy nie rysuje linii regresji.
- Wykresy nie zapisują się w raporcie audytu — są osobnymi plikami.
- Kolumny dat nie są automatycznie używane jako osie czasu.
