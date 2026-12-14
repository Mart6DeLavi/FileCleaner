# Ograniczenia projektu

Dokument opisuje świadome ograniczenia wersji 1.0.0. Nie są to błędy
nieznane autorowi, lecz decyzje wynikające z zakresu projektu zaliczeniowego.

## 1. Przetwarzanie w pamięci

- Cały zbiór jest ładowany do `pandas.DataFrame` w pamięci RAM.
- Brak strumieniowego przetwarzania i brak obsługi plików większych niż
  dostępna pamięć.
- Dla milionów wierszy profilowanie i rysowanie wykresów może być wolne.
- Interfejs dzieli podgląd na strony, ale obliczenia profilu obejmują cały
  zbiór.

Możliwe rozszerzenie: próbkowanie, `polars`/`duckdb`, kopiowanie do pliku
tymczasowego.

## 2. Tylko CSV

- Obsługiwane są pliki CSV/TXT z separatorem przecinka, średnika, tabulatora
  lub pionowej kreski.
- Brak importu XLSX, JSON, Parquet, baz danych i arkuszy wielosheetowych.
- Brak obsługi zagnieżdżonych struktur i kolumn listowych.
- Eksport danych odbywa się wyłącznie do CSV (UTF-8, przecinek).
- Wykresy eksportowane są do PNG, PDF i SVG.

## 3. Wykrywanie formatu

- Automatyczne wykrywanie kodowania opiera się na próbie dekodowania całego
  pliku w kolejności: UTF-8 z BOM, UTF-8, cp1250, ISO-8859-2, Latin-1.
- Latin-1 dekoduje każdy bajt, więc w rzadkich przypadkach może „ukryć” złe
  kodowanie zamiast zgłosić błąd.
- Wykrywanie separatora używa `csv.Sniffer` i mechanizmu zliczania znaków.
  Pliki z nietypowymi danymi tekstowymi mogą wymagać ręcznego wyboru separatora.
- Brak obsługi komentarzy, wielolinijkowych pól w specyficznych dialektach i
  ręcznego definiowania `quotechar`.

## 4. Profilowanie i ocena jakości

- Ocena jakości jest heurystyką opartą na brakach, duplikatach i outlierach.
  Nie wykrywa błędów merytorycznych, sprzeczności biznesowych ani błędnych
  jednostek.
- Wzór i progi etykiet są stałe; nie można ich skonfigurować w GUI.
- Duplikaty są liczone jako pełne powtórzenia wierszy; brak zaawansowanego
  dopasowania rozmytego.
- Tryb dominującej wartości nie rozstrzyga remisów w sposób biznesowy — brana
  jest pierwsza wartość zwrócona przez pandas.
- Brak analizy wzorców braków (MCAR/MAR/MNAR) i brak testów statystycznych.
- Data i godzina nie są automatycznie parsowane; kolumna daty może być
  raportowana jako tekstowa.

## 5. Walidacja zakresu

- Obsługiwane są wyłącznie przedziały liczbowe domknięte.
- Brak reguł tekstowych (regex, listy dozwolonych wartości), reguł dat i reguł
  zależnych od wielu kolumn.
- Reguły nie są zapisywane między uruchomieniami.
- Walidacja nie modyfikuje danych; użytkownik sam decyduje o dalszych krokach.

## 6. Wartości odstające

- Stosowana jest wyłącznie metoda IQR z współczynnikiem domyślnym 1,5.
- Brak metod Z-score, MAD, isolation forest i modeli wielowymiarowych.
- IQR jest wrażliwy na rozkłady silnie skośne i małe próby.
- Kolumna stała jest specjalnie traktowana jako pozbawiona outlierów.
- Winsoryzacja przycina do granic IQR, co zmienia wartości i może wpływać na
  późniejsze statystyki.
- Oznaczenie dodaje kolumnę `is_outlier`, ale nie zapisuje powodów ani progu
  przy każdym wierszu (parametry są w audycie).

## 7. Wizualizacja

- Pięć typów wykresów: histogram, punktowy, pudełkowy, słupkowy, macierz
  korelacji.
- Brak wykresów liniowych, warstwowych, kołowych, 3D, map i animacji.
- Brak interaktywnego zoomu i podpowiedzi; wykres jest statyczną figurą.
- Macierz korelacji używa Pearsona; brak Spearmana i Kendalla w GUI.
- Wykres punktowy nie zawiera linii regresji ani przedziałów ufności.
- Wykresy nie są zapisywane w raporcie audytu; stanowią osobne pliki.
- Długie etykiety kategorii mogą być przycinane lub nachodzić na siebie mimo
  obrotu.

## 8. Interfejs i UX

- Brak cofania pojedynczej operacji (undo); dostępny jest reset całego zbioru.
- Brak zapisu sesji i możliwości wznowienia pracy po zamknięciu aplikacji.
- Brak eksportu wielu wykresów jednocześnie i brak szablonów raportów.
- Brak trybu jasnego i przełącznika języka — interfejs jest ciemny i polski.
- Brak skrótów klawiaturowych i pełnej obsługi dostępności (ARIA, nawigacja
  klawiaturą po wszystkich kontrolkach).
- Tabele `ttk.Treeview` mają ograniczoną wirtualizację; bardzo szerokie zbiory
  mogą przewijać się wolno.
- Komunikaty są toastami; historia błędów nie jest zapisywana w pliku.

## 9. Trwałość i bezpieczeństwo

- Aplikacja nie zapisuje konfiguracji użytkownika ani historii sesji.
- Wszystkie pliki są przetwarzane lokalnie; brak chmury i telemetrii.
- Brak szyfrowania i brak redakcji danych osobowych.
- Eksport CSV nie neutralizuje formuł arkusza kalkulacyjnego. Otwierając plik
  w Excelu, należy zachować ostrożność, jeśli dane pochodzą z niezaufanego
  źródła (ryzyko CSV injection).
- Brak limitu rozmiaru pliku; zbyt duży plik może wyczerpać pamięć.
- Błędy zapisu są zgłaszane, ale aplikacja nie ponawia operacji automatycznie.

## 10. Testy i środowisko

- Testy GUI wymagają działającego Tk; w środowisku bez wyświetlacza są
  pomijane.
- Pokrycie kodu wynosi 82%; najsłabiej pokryte są gałęzie dialogów i rzadkie
  błędy wejścia/wyjścia.
- Brak testów wydajnościowych i testów na bardzo dużych zbiorach.
- Rozwój i testy prowadzono na macOS z Pythonem 3.12.6; Windows i Linux nie
  były w pełni weryfikowane, choć kod nie używa funkcji specyficznych dla
  platformy poza Tkinterem.
- Projekt nie ma pipeline'u CI i nie jest publikowany w PyPI.

## 11. Brak workflow Git

Projekt celowo nie zakłada repozytorium Git. Nie ma etapów commitowania,
tworzenia gałęzi, scalania ani publikacji. Wersjonowanie odbywa się przez
kopie katalogu i opis wersji w `config.py`. Instrukcja pracy lokalnej znajduje
się w [`DEVELOPMENT.md`](DEVELOPMENT.md).

## 12. Możliwe kierunki rozwoju

1. Import XLSX/JSON i wielu arkuszy.
2. Przepływy pracy z zapisywanymi regułami jakości.
3. Cofanie operacji i zapis sesji.
4. Więcej metod wykrywania outlierów i testów statystycznych.
5. Raport HTML/PDF z wykresami i tabelami.
6. Tryb jasny i wielojęzyczny.
7. Obsługa większych zbiorów przez próbkowanie lub silnik kolumnowy.
8. Testy na Windows i Linuksie w środowisku CI.
