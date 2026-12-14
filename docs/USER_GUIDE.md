# Instrukcja użytkownika

## 1. Instalacja

Wymagany jest Python 3.11 lub nowszy oraz biblioteka Tkinter. Na macOS i
Windows Tkinter jest zwykle częścią instalacji Pythona. W systemie Linux może
być potrzebny pakiet `python3-tk`.

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 2. Uruchomienie

```bash
python main.py
```

Otworzy się ciemne okno aplikacji z pustym pulpitem i komunikatem o braku
danych. Aplikację zamyka się standardowym przyciskiem okna; trwające operacje
są przerywane wraz z procesem.

## 3. Wczytanie pliku CSV

Dostępne są dwa miejsca uruchomienia importu:

- przycisk **Wczytaj CSV** w nagłówku (zawsze widoczny),
- przycisk **Wczytaj plik CSV** na pustym pulpicie.

W widoku **Dane i profil** można dodatkowo:

1. wpisać ścieżkę do pliku w polu tekstowym,
2. wybrać separator: **Automatycznie**, przecinek, średnik, tabulator lub
   pionową kreskę,
3. wybrać kodowanie: **Automatycznie**, UTF-8, UTF-8 z BOM, Windows-1250,
   ISO-8859-2 lub Latin-1,
4. kliknąć **Wczytaj**.

Po poprawnym imporcie:

- nagłówek pokazuje nazwę pliku, liczbę wierszy i kolumn oraz znacznik
  „dane zmodyfikowane” (jeśli wykonano operacje),
- aplikacja przełącza się na widok **Dane i profil**,
- pojawia się zielony komunikat potwierdzający.

Jeśli plik jest uszkodzony, nie istnieje lub nie da się go odczytać w wybranym
kodowaniu, użytkownik widzi czerwony komunikat po polsku, a aplikacja działa
dalej. Nie jest wymagane ponowne uruchomienie.

## 4. Pulpit

Widok **Pulpit** pokazuje osiem kart:

| Karta | Znaczenie |
| --- | --- |
| Wiersze | liczba wierszy zbioru roboczego |
| Kolumny | liczba kolumn |
| Braki | łączna liczba pustych komórek |
| Duplikaty | liczba powtórzonych wierszy (bez pierwszego wystąpienia) |
| Outliery | suma wartości odstających wykrytych metodą IQR |
| Jakość | ocena 0–100 i słowny opis |
| Kolumny numeryczne | liczba kolumn z liczbami |
| Kolumny kategoryczne | liczba kolumn tekstowych/logicznych |

Pod kartami znajduje się pasek oceny jakości, krótkie podsumowanie zbioru oraz
lista wykrytych problemów. Lista może zawierać informacje o brakach,
duplikatach, wartościach odstających i kolumnach tekstowych z liczbami, które
nie zostały rozpoznane jako numeryczne.

## 5. Dane i profil

Widok ma dwie zakładki.

### Podgląd danych

- Tabela pokazuje dane z numeracją wierszy.
- Rozmiar strony wybiera się z listy: 50, 100, 250 lub 500 wierszy.
- Przyciski **Poprzednia** i **Następna** zmieniają stronę.
- Nagłówek tabeli zawiera nazwy kolumn i ich typy.
- Braki są prezentowane jako `—`, długie wartości są skracane.
- Tabela przewija się w obu kierunkach.

Podgląd nie modyfikuje danych. Zmiany są widoczne dopiero po operacji
czyszczenia i odświeżeniu widoku.

### Profilowanie

Tabela profilu zawiera dla każdej kolumny:

- nazwę, typ pandas i rodzaj (numeryczna, kategoryczna, logiczna, data, inna),
- liczbę kompletnych i brakujących wartości oraz procent braków,
- liczbę unikalnych wartości,
- dla kolumn numerycznych: średnią, medianę, odchylenie standardowe, minimum,
  maksimum, kwartyle Q25, Q50 i Q75,
- dla kolumn kategorycznych: dominantę, jej częstość i udział procentowy.

Nad tabelą wyświetlane jest podsumowanie: liczba wierszy, kolumn, komórek,
braków, duplikatów, kolumn numerycznych i kategorycznych oraz ocena jakości.

## 6. Jakość danych

Widok ma dwie niezależne karty.

### Walidacja zakresu

1. Wybierz kolumnę numeryczną.
2. Wpisz minimum i maksimum (pola są wstępnie wypełniane zakresem danych).
3. Kliknij **Waliduj zakres**.

Wynik pokazuje:

- liczbę wartości poprawnych,
- liczbę wartości niepoprawnych,
- liczbę wartości poniżej minimum i powyżej maksimum,
- liczbę pominiętych braków,
- tabelę wierszy naruszających regułę.

Walidacja **nie modyfikuje** danych. Braki nie są traktowane jako błędy — są
raportowane osobno.

### Wartości odstające (IQR)

1. Wybierz kolumnę numeryczną.
2. Opcjonalnie zmień współczynnik IQR (domyślnie 1,5).
3. Kliknij **Wykryj outliery**.

Aplikacja pokazuje Q1, Q3, IQR, dolną i górną granicę oraz liczbę wartości
odstających. Dostępne akcje:

- **Oznacz outlierów** — dodaje kolumnę `is_outlier` z wartościami logicznymi,
- **Usuń wiersze** — usuwa wiersze z outlierami (wymaga potwierdzenia),
- **Przytnij wartości** — zamienia outliery na najbliższą granicę (winsoryzacja,
  wymaga potwierdzenia),
- **Pozostaw bez zmian** — czyści panel wyniku bez modyfikacji danych.

## 7. Czyszczenie

Widok przewijany zawiera pięć sekcji.

### Ostatnia operacja

Pokazuje opis ostatniej wykonanej operacji oraz łączną liczbę wpisów w
historii. Po wczytaniu nowego pliku opis jest czyszczony.

### Braki danych

1. Wybierz kolumnę.
2. Wybierz działanie:
   - **Wypełnij średnią** — tylko kolumny numeryczne,
   - **Wypełnij medianą** — tylko kolumny numeryczne,
   - **Wypełnij dominantą** — dowolna kolumna,
   - **Wypełnij stałą** — wartość wpisuje się w polu obok,
   - **Usuń wiersze z brakami** — usuwa wiersze z brakiem w wybranej kolumnie,
   - **Usuń kolumny z brakami** — usuwa wszystkie kolumny zawierające braki.
3. Kliknij **Wykonaj**.

Dla kolumny numerycznej stała musi być liczbą; akceptowany jest przecinek
dziesiętny. Usuwanie wymaga potwierdzenia.

### Duplikaty

Sekcja automatycznie pokazuje liczbę pełnych duplikatów i tabelę wszystkich
wystąpień (maksymalnie 100 wierszy). Przycisk **Usuń duplikaty** usuwa
powtórzenia, zostawiając pierwsze wystąpienie, po potwierdzeniu.

### Konwersja wartości

1. Wybierz kolumnę (także tekstową).
2. Wybierz politykę:
   - **Zamień niepoprawne na braki** — wartości niebędące liczbami stają się
     `NaN`,
   - **Pozostaw niepoprawne bez zmian** — wartości konwertowalne stają się
     liczbami, pozostałe teksty zostają.
3. Kliknij **Konwertuj**.

Po konwersji można ponownie obliczyć profil i wykryć outliery.

### Outliery

Sekcja pozwala wykonać na wybranej kolumnie numerycznej operację **Oznacz**,
**Usuń** lub **Przytnij** bez przechodzenia do widoku jakości. Obowiązuje ten
sam współczynnik IQR i te same potwierdzenia.

### Reset

Przycisk **Przywróć dane źródłowe** odrzuca wszystkie zmiany robocze po
potwierdzeniu. Historia operacji pozostaje zapisana; dodawany jest wpis
`reset_dataset`.

## 8. Wizualizacja

1. Wybierz typ wykresu:
   - **Histogram**,
   - **Wykres punktowy**,
   - **Wykres pudełkowy**,
   - **Wykres słupkowy**,
   - **Macierz korelacji**.
2. Uzupełnij pola wymagane dla danego typu (lista pokazuje tylko właściwe
   kolumny).
3. Dostosuj parametry: liczbę przedziałów, agregację, top-N, tytuł i etykiety osi.
4. Kliknij **Generuj wykres**.

Wykres pojawia się po prawej stronie razem z krótką interpretacją po polsku.
Dla macierzy korelacji zawsze wyświetlane jest ostrzeżenie:
**„Korelacja nie oznacza przyczynowości.”**

Przyciski **PNG**, **PDF** i **SVG** zapisują wykres w katalogu `outputs/` lub
w miejscu wskazanym przez użytkownika. Domyślna nazwa nawiązuje do typu
wykresu. Zapis nie zamyka wykresu w aplikacji.

## 9. Historia operacji

Tabela historii zawiera:

- numer wpisu,
- nazwę operacji,
- czas,
- kolumnę,
- liczbę wierszy przed i po,
- liczbę zmienionych wierszy i wartości,
- opis.

Kliknięcie wiersza pokazuje szczegóły, w tym parametry operacji w formacie JSON.
Przyciski **Eksport JSON** i **Eksport CSV** zapisują pełny dziennik. Przyciski
są nieaktywne, gdy historia jest pusta.

## 10. Eksport danych

Przycisk **Eksport CSV** w nagłówku zapisuje aktualny zbiór roboczy:

- kodowanie UTF-8,
- separator przecinka,
- bez indeksu wierszy,
- domyślna nazwa `<nazwa_pliku>_cleaned.csv`.

Plik można ponownie wczytać do aplikacji bez utraty polskich znaków.

## 11. Najczęstsze problemy

| Objaw | Przyczyna i rozwiązanie |
| --- | --- |
| „Nie można odczytać pliku w wybranym kodowaniu” | wybierz inne kodowanie lub **Automatycznie** |
| Kolumna liczb jest tekstowa | użyj konwersji wartości w widoku czyszczenia |
| Wykres nie może zostać utworzony | sprawdź, czy wybrano właściwy typ kolumny i czy zbiór nie jest pusty |
| Brak przycisków eksportu historii | historia jest pusta — wykonaj operację czyszczenia |
| Reset nie usuwa historii | to zamierzone: reset jest kolejnym wpisem audytu |
| Aplikacja nie startuje na Linuksie | zainstaluj `python3-tk` i sprawdź zmienną `DISPLAY` |

Błędy są logowane w konsoli. W razie problemu warto uruchomić aplikację z
terminala i skopiować pełny komunikat.
