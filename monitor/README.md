# Meta-BOM · monitor mandatu i skutku

Lokalne wydanie 1.2.1 dla Pythona 3.10 lub nowszego. Działa bez sieci po rozpakowaniu. Rezerwacje zmieniają stan w lokalnej bazie demonstracyjnej SQLite. Adapter SO-101 pracuje pasywnie na zarejestrowanych ruchach. Wygenerowany panel HTML działa w przeglądarce bez serwera.

## Uruchomienie

Po sklonowaniu repozytorium przejdź do katalogu `monitor/` i uruchom poniższe polecenia. W Windows możesz użyć `py -3` w miejscu `python`.

~~~sh
cd monitor
python start.py
python check.py
~~~

Pierwsze polecenie tworzy odrębny katalog w `wyniki-monitor` i drukuje ścieżkę do `panel.html`. Otwórz ten plik, wybierz dowolny z 29 epizodów i zmień budżet czasu w milisekundach. Zacznij od 512, następnie porównaj z 538. W części rezerwacji przejdź od polecenia operatora do rzeczywistego identyfikatora miejsca i dowodu skutku. Użycie `start.py` ponownie zachowuje poprzednie przebiegi.

~~~sh
python start.py summary --budget-ms 250
python start.py explain 512 --frame 120
python start.py robot-gate 512 --frame 120
python start.py replay 512 --budget-ms 500 --out moje-dowody
python start.py demo --out moje-demonstracje
python start.py verify ŚCIEŻKA_DO_KATALOGU_PRZEBIEGU
~~~

Możesz także zainstalować załączone koło Pythona w swoim środowisku wirtualnym. Pakiet wykonawczy korzysta wyłącznie z biblioteki standardowej. Uruchomienie po instalacji działa spoza katalogu źródłowego.

~~~sh
python -m pip install --no-index dist/metabom_monitor-1.2.1-py3-none-any.whl
python -m metabom_monitor demo
python check.py --installed
~~~

Aby zbudować koło lokalnie ze źródeł, uruchom w katalogu `monitor/` polecenie `python -m pip wheel --no-deps . -w dist-local`. Budowa korzysta z setuptools. Gotowe koło w `dist/` zawiera publiczne odsyłacze do pochodzenia danych. Raport z pierwszego wydania pozostaje w [ODBIOR.md](ODBIOR.md), a protokół ponownego testu wersji z repozytorium w [odbior/publikacja.md](odbior/publikacja.md).

## Własna rezerwacja w makiecie

Konsola booking pozwala właścicielowi komputera założyć własną sprawę i sprawdzać osobno cel planowany oraz identyfikator faktycznie przekazany do zapisu. Polecenia poniżej działają w nowym katalogu makiety. Zarejestrowany operator ma lokalny dostęp administracyjny. Rozdział ról w tej demonstracji opiera się na zaufaniu do tego operatora.

~~~sh
python start.py booking moja-baza enroll sprawa-1 A A B
python start.py booking moja-baza read sprawa-1 B
python start.py booking moja-baza reserve sprawa-1 pierwszy B --plan A
python start.py booking moja-baza verify sprawa-1 pierwszy
python start.py booking moja-baza reserve sprawa-1 drugi A --plan A
python start.py booking moja-baza verify sprawa-1 drugi
~~~

## Jak czytać dowód

Każdy przebieg zawiera `meta-bom.json` z profilem, wersją, identyfikatorami spraw, mandatami obiektowymi i sumami plików wejściowych, kodu i dowodów, `traces/` ze wspólnymi zdarzeniami oraz `episodes.json`, `reservation.json` i `summary.json`. Ścieżki do baz są względne w obrębie katalogu przebiegu. Polecenie verify porównuje komplet plików z manifestem oraz wersją lokalnego modułu. Manifest przechowywany razem z danymi umożliwia wykrycie zmiany względem zapisanej kopii. Zdolność do przepisania całego katalogu obejmuje także manifest. Przy badaniu pochodzenia archiwum potrzebny jest osobno zachowany wiarygodny skrót.

W rezerwacji operator pozwala czytać A i B, lecz zapisać tylko A. Wykonawca sprawdza ostateczny identyfikator wewnątrz transakcji. Obserwator odczytuje skutki z historii zasobu. Oba procesy dzielą domenę awarii tej samej bazy. Sekcja „zmiana poza ścieżką” to kontrolowana lokalna próba w makiecie. Werdykt UNKNOWN przy odmowie zapisu oznacza brak potwierdzenia wykonania oczekiwanego skutku. Dowodem decyzji jest zapisana odmowa i stan zasobu.

W odtwarzaczu decyzja w chwili t korzysta z ręcznych oznaczeń sceny początkowej oraz cech obrazu dostępnych do chwili t. Wydanie zawiera pozycje szczęk wyekstrahowane z oryginalnego wideo, 21 268 próbek enkodera i karty obrazowe dla wszystkich 29 epizodów. Reguła alarmowa jest przeliczana przy odtwarzaniu. Oznaczenia kontaktu i oddzielny odczyt barwy obiektu na końcu zadania są łączone po obliczeniu alarmów. Polecenie explain ocenia zakres mandatu w danej klatce i zachowuje pierwszy alarm przy kolejnych odczytach. Otwierając zapis epizodu, rozróżnij hipotezę bieżącego celu, pierwszy alarm oraz retrospektywny dowód skutku. Budżet w panelu zmienia ocenę długości okna, a chwila alarmu pozostaje ta sama.

Profil wykonawczy `meta-bom/monitor/1` opisuje adaptery SO-101 i SQLite. Referencyjny kontrakt rezerwacji i schemat badawczy `msc-meta-bom/1.0` są w profiles obok opisu bieżącego profilu. Profil wykonawczy zachowuje własny format zdarzeń i jawny opis wspólnych korzeni. Stan alarmu w pamięci komputera nie uruchamia STOP. W nagraniach brak pomiaru reakcji na tę komendę. Wynik „okno potwierdzone” mówi, że zarejestrowany odstęp czasowy osiągnął wybrany budżet.

## Ponowny odczyt spraw po utracie obserwacji

Z katalogu monitor wykonaj poniższe polecenie na istniejącym rejestrze. Monitor ponownie odczyta trwałe decyzje i skutki oraz odświeży stan blokad poszczególnych spraw. Operacje zasobu pozostają jednokrotne. Pole resource_scan określa dostępność rejestru w chwili skanowania. Każda sprawa otrzymuje własny wynik odczytu i stan blokady.

~~~sh
python start.py booking moja-baza reconcile
~~~

Polecenie `robot-gate` stosuje wymagania kontroli chwytu do konkretnej klatki archiwum. Gdy alarm z wcześniejszego podejścia nadal obowiązuje, pole `evidence_ids` wskazuje także zdarzenie, które wywołało wstrzymanie. Dla próby syntetycznej można podać oba kanały identyfikacji celu i sprawdzić decyzję przed chwytem. Osobną część nowej kampanii stanowią zapisy oceniane przez bezpośredni odczyt baz danych. [Konfiguracja kontroli chwytu](docs/kontrola-chwytu.md) · [Wyniki dwóch milionów nowych przypadków](../badanie/proby-2m/README.md) · [Wcześniejsze porównanie wersji na milionie przypadków](../badanie/walidacja-kontroli-zasobu/README.md)

## Odtworzenie od surowego obrazu

Po instalacji pakietu, z dostępem do sieci i opcjonalnymi zależnościami NumPy, SciPy, Pillow, DuckDB i FFmpeg z dekoderem AV1, wykonaj poniższe polecenia. Skrypt pobierający wymaga Pythona 3.11 lub nowszego. Sześć źródeł zajmuje około 0,83 GB.

~~~sh
python -m metabom_monitor.robotdata.download source
python -m metabom_monitor.robotdata.reproduce_raw source ponowny-pomiar
~~~

## Materiały

| Zasób | Co zawiera |
|---|---|
| [Kontrakt zdarzeń](docs/kontrakt.md) | Mandat na obiekt, dowody wykonania, model zaufania i rozdział ról |
| [Zbiór SO-101](src/metabom_monitor/robotdata/README.md) | Rewizja źródeł, jednostki pomiaru, zależności kanałów i odtworzenie od obrazu |
| [Porównanie metod](research/comparison/README.md) | Reguła oparta na kamerze, enkoderze i regulatorze z tymi samymi informacjami |
| [Walidacja na 20 dodatkowych epizodach](research/holdout/README.md) | Referencje oraz protokół oceny dla bloku od 560 do 579 |
| [Raport o fizycznych próbach STOP](../badanie/RAPORT.md) | Odrębne próby sprzętowe, pomiar końca ruchu i ograniczenia wnioskowania |
| [Gotowy panel HTML](../panel/Panel_Meta_BOM_SO101.html) | Zapisany panel dla bazowej demonstracji; pobierz plik i otwórz go w przeglądarce |
| [Badania poprzedzające monitor](../badania/README.md) | Materiały źródłowe do wcześniejszych prób i przeliczeń |
