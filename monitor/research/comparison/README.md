# Czy odczyt rozwarcia szczęk poprawia pierwszy alarm?

Zbadaliśmy filtr pierwszego alarmu monitora kamery. W chwili alarmu filtr porównuje medianę trzech najnowszych odczytów enkodera szczęk z największym **dotychczas** zmierzonym rozwarciem w tym samym epizodzie. Zachowuje rekomendację przy co najmniej 80% i przy użytecznym zakresie pomiaru. W pozostałych przypadkach wskazanie trafia do weryfikacji (REVIEW), a ślad pierwotnego alarmu pozostaje dostępny. Hipoteza dotyczy rozpoznawania fazy ruchu. Rozwarcie szczęk nie identyfikuje obiektu.

## Wyniki

| Miara | 29 znanych, kamera | 29 znanych, kamera + enkoder | 20 nowych, kamera | 20 nowych, kamera + enkoder |
|---|---:|---:|---:|---:|
| Rekomendacje ostrzeżenia we wszystkich próbach | 15 | 10 | 10 | 8 |
| Wskazania skierowane do REVIEW | 0 | 5 | 0 | 2 |
| Rekomendacje wśród poprawnych finałów | 3/14 | 1/14 | 1/10 | 0/10 |
| Rekomendacje wśród błędnych finałów, niezależnie od trafności nazwy | 10/12 | 8/12 | 9/10 | 8/10 |
| Właściwa nazwa i odpowiednie podejście kwalifikujące się do oceny czasu przed pierwszym kontaktem | 7/12 | 7/12 | 6/10 | 5/10 |
| Potwierdzone okno 500 ms | 1/12 | 1/12 | 0/10 | 0/10 |
| Dodatkowe przypadki, w których 500 ms mogło wystarczyć | 6/12 | 6/12 | 5/10 | 4/10 |

W 533 alarm dotyczył rzeczywistego, przejściowego błędu, choć finał był poprawny. Wśród 13 pozostałych poprawnych zakończeń rekomendacje spadły z 2 do 1. W 538 filtr wycofał rekomendację dotyczącą długopisu, gdy ramię zajmowało się jeszcze puszką. W 541 pozostało spóźnione ostrzeżenie. Na nowych scenach filtr skierował do REVIEW epizod 578 z poprawnym końcowym przeniesieniem oraz epizod 579 z rzeczywistym błędnym wyborem. Pierwszy alarm w 561, 571 i 573 wskazywał inny obiekt niż ostatecznie błędnie przeniesiony. W 577 nie padł alarm, mimo przeniesienia błędnego przedmiotu.

Jeśli REVIEW zatrzymuje pracę do wyjaśnienia, liczba prób z jakąkolwiek przerwą pozostaje taka sama. Dane nie mierzą czasu obsługi przez operatora ani rzeczywistych ukończeń **po** interwencji. Przy dopuszczonych przez filtr ostrzeżeniach metody mają wspólny podzbiór 10/29 i 8/20, identyczne chwile oraz nazwy. Prosty regulator z tymi samymi wejściami i warunkiem świeżego odrębnego źródła wydał te same decyzje w 49/49 epizodach. Dodatkowy enkoder służy do opisu fazy i ewentualnego skierowania do weryfikacji. Z uwagi na stratę alarmu w 579 praktycznym wyborem jest pozostawienie oryginalnego ostrzeżenia operatorowi.

**Wrażliwość.** Wyłączenie spornej próby 570 (zapis źródłowy „Success”, obie kamery pokazują zielony klocek przy dyspozycji przeniesienia niebieskiego) daje na 9 błędnych próbach 0 potwierdzonych okien 500 ms w obu wariantach oraz odpowiednio 4 i 3 możliwe. Przy sztucznym dodaniu 3 klatek opóźnienia do enkodera liczba rekomendacji w bloku nowych zadań spada z 8 do 7. Mianowniki są małe, epizody dzielą ustawienia scen i sprzęt. Czas fizycznego zatrzymania oraz rzeczywiste zapobieżenie kontaktowi pozostają niezmierzone.

## Kontrola danych i kosztu

Parametry i regułę grupowania zamrożono przed obliczeniami w PROTOKOL.md. Nowy zestaw obejmuje cały blok 560–579 z tego samego urządzenia (inne układy, rodzina zadań z klockami). Współrzędne kandydatów ręcznie wskazano tylko na pierwszej klatce i sprawdzono graficznie przed pierwszą detekcją. W 575 czerwona temperówka występuje w metadanych, ale nie da się ustalić jej początkowych współrzędnych, więc nie dopisano fikcyjnego punktu. Mandaty w tej ocenie pochodzą z zapisów autorów danych, bez ponownego trenowania tłumaczenia języka. Odrębna osoba przygotowała referencje i okna kontaktu bez znajomości detekcji. Plik inputs.csv zawierający czasy pierwszych alarmów i dane wejściowe reguły był gotowy przed ukończeniem ręcznych referencji. Weryfikacja zgodności fazy oraz przedziały oparte na obrazach są opisane w sąsiednim katalogu holdout. Adnotacje kontaktu mogą być szerokie. Nie oznaczają pomiaru z czujnika siły. Służą do klasyfikacji czasowej po zamrożeniu predykcji.

Na obu grupach każdy wariant rozpatrywał odpowiednio 7099 i 3745 próbek kamery. W 15 i 10 epizodach z pierwszym alarmem do decyzji filtra dochodziły trzy ostatnie próbki rzeczywistej pozycji oraz maksimum z dotychczasowego strumienia (można je utrzymywać jednym aktualizowanym stanem). Jedna kontrolowana kopia wskazówki i brak czujnika dały 15/15 oraz 10/10 przekazań do REVIEW. Naiwne zaufanie takiej kopii zachowało wszystkie 25 ostrzeżeń. To manipulacja logiczna w odtwarzaniu. Pochodzenie prawdziwego odczytu ustala połączenie z właściwym źródłem oraz referencja epizodu, a nie sam napis na dostarczonej próbce. Odczyty i kamery dzielą system akwizycji. Niezależność dotyczy wybranego zjawiska fizycznego i sposobu jego obserwacji.

Koszt samego predykatu ze skalarami w pamięci oraz wynik równoinformatywnego regulatora zapisano w cost.json. Powtórzenie na innym komputerze da inny czas. Pomiar nie obejmuje pozyskania sygnału, dekodowania obrazu, publikacji zdarzenia ani reakcji urządzenia.

## Odtworzenie

Polecenia z bieżącego katalogu dla Pythona 3.11+. Powtórzenie oceny korzysta z dołączonych śladów, bez pobierania filmów.

~~~sh
sha256sum --quiet -c FROZEN.sha256
sha256sum --quiet -c FROZEN_PREDICTIONS.sha256
python3 -m unittest test_comparison
python3 evaluate.py
python3 benchmark.py
~~~

Do ponownej ekstrakcji potrzebne są przypięte źródła (middle27.mp4 oraz data19.parquet dla nowej grupy), FFmpeg i biblioteki Python numpy, scipy, pillow, duckdb. Poprzedni [pakiet detektora i śladu regresyjnego](../../../badania/pakiety/SO101_przed_chwytem_kod_i_pomiary.zip) rozpakuj do `pregrasp`. Przykładowe polecenia zakładają, że sześć przypiętych plików źródłowych zapisano w katalogu `monitor/source` zgodnie z [instrukcją uruchomienia](../../README.md). Skrypt sprawdzi SHA-256 źródeł, wyliczy lokalizacje szczęk z obrazu nowego bloku i odczyta pozycje z oryginalnego Parquet dla wszystkich 49. Dotychczasowy ślad 29 można ponownie wyliczyć z filmów według instrukcji pakietu SO-101. Polecenie wymaga ścieżek odpowiadających instalacji.

~~~sh
python3 -m zipfile -e ../../../badania/pakiety/SO101_przed_chwytem_kod_i_pomiary.zip pregrasp
python3 extract.py pregrasp ../../source --out moje-porownanie
python3 evaluate.py --inputs moje-porownanie/inputs.csv --out moje-porownanie
~~~

Plik comparison.csv podaje decyzje indywidualne dla sześciu wariantów i trzech opóźnień sygnału. metrics.json zawiera obie granice dla każdego budżetu; pole możliwych przypadków obejmuje potwierdzone. W sensitivity_without_570.json sprawdzisz wpływ rozbieżności etykiety źródłowej.
