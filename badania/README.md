# Od obserwacji skutku do alarmu przed kontaktem

Oba eksperymenty wykorzystują te same 29 fizycznych epizodów SO-101 ze Spa-Bench. Pierwszy pyta, który przedmiot robot rzeczywiście przeniósł. Drugi pyta, w której klatce można już rozpoznać podejście do niewłaściwego przedmiotu. Próby STOP na innych stanowiskach opisuje [odrębny raport](../badanie/RAPORT.md). Historia modeli i protokołów, na których oparto monitor, jest w [dokumentacji badań teoretycznych](teoria/README.md).

| Etap | Co można sprawdzić |
|---|---|
| **Odczyt skutku** | Pierwsza wersja audytu zawierała 10 alarmów wśród 12 błędnych wyborów, 13 potwierdzonych poprawnych wyników i 6 przypadków nierozstrzygniętych w całej próbie. W późniejszej kontroli wyrównania czasu wynik epizodu 557 zmienił się z nierozstrzygniętego na poprawny. Po korekcie w tej samej grupie jest 10 alarmów, 14 potwierdzonych poprawnych wyników i 5 nierozstrzygniętych. Powtórne doręczenie tego samego odczytu nie podwajało alarmu. [Pierwotny audyt 29 epizodów](tabele/01_stan_koncowy_29.csv) |
| **Pierwszy alarm w danym podejściu** | Wśród 12 pomyłek w jednym przypadku odstęp od przedmiotu był widoczny po alarmie. W sześciu obraz dopuszczał taki odstęp, ale nie rozstrzygał chwili kontaktu. Dwa alarmy padły po kontakcie. Dwie pomyłki pozostały bez alarmu, a w jednej alarm dotyczył innego podejścia. [Ocena każdego z 29 epizodów](tabele/02_alarm_i_kontakt_29.csv) |
| **Czas dostępny na reakcję** | Dla budżetów 100, 250 i 500 ms odnotowano 1 potwierdzone okno i maksymalnie 7 możliwych, łącznie z potwierdzonym. Dla 1000 ms było to odpowiednio 0 i 4. W epizodzie 512 polecenie wskazywało czerwoną temperówkę, a chwytak zbliżał się do zielonej. Alarm padł w klatce 120 (4,00 s). W klatce 135 (4,50 s) nadal widać odstęp. [Budżety czasu i numery epizodów](tabele/02_okna_czasowe.csv) |

Wyniki pochodzą z retrospektywnej oceny wybranych scen jednej polityki. Dla części z nich znano wcześniej opis pomyłki. Obserwator optyczny porównuje ruch obiektu i położenie chwytaka z dyspozycją zapisaną osobno. Kamera może być wspólnym źródłem błędu obserwatora i sterownika. W tych nagraniach ramię wykonywało pierwotne zadania do końca. Rzeczywista droga hamowania i skutek wydania STOP nie są dla nich znane.

## Od obrazu robota do kontroli wykonania

Po badaniu obrazu powstał test, w którym sklep, magazyn i księga utrwalają decyzje w lokalnych bazach. Najpierw na milionie tych samych przypadków porównano dwa wydania. Następna kampania obejmuje dwa miliony nowych prób. Dla trzech aplikacji wynikiem jest stan zasobu. Dla kontroli chwytu wynikiem jest decyzja wydana przy syntetycznych sygnałach z czujników. Obserwację fizycznego STOP dokumentują oddzielne pomiary sprzętowe. [Porównanie wersji](../badanie/walidacja-kontroli-zasobu/README.md) · [Nowe próby](../badanie/proby-2m/README.md) · [Telemetria interwencji](../badanie/RAPORT.md)

## Pełne materiały obu eksperymentów

Pierwsze archiwum zawiera 55 plików, w tym kod obserwatora i adaptera, oryginalny audyt, dowody optyczne, oceny odniesienia i raport. Dołączono próby na danych o sortowaniu klocków i na pomiarach siły z UCI, z własnymi mianownikami i opisami źródeł. [Pomiar skutku, kod i wyniki](pakiety/Robot_SO101_pomiary_kod_i_wyniki.zip)

Drugie archiwum zawiera 81 plików. Obejmuje detektor i jego protokół, współrzędne celów, odczyty szczęk, dopasowanie zegarów, ślady predykcji, adnotacje kontaktu, korekty oraz raport. Test uciętych historii porównuje predykcje dla 145 fragmentów z predykcjami dla pełnych epizodów. W zapisanych 18 110 porównaniach klatkowych liczba rozbieżności wynosi zero. [Alarm przed chwytem, kod i pomiary](pakiety/SO101_przed_chwytem_kod_i_pomiary.zip)

## Jak odtworzyć oba wyniki

Poniższe polecenia działają z głównego katalogu repozytorium na systemie z Pythonem 3, poleceniem `unzip` i narzędziem `sha256sum`. Używają dołączonych obserwacji. Wszystkie wyjściowe tabele odtworzono tymi poleceniami i sprawdzono z wewnętrznymi sumami kontrolnymi obu oryginalnych archiwów.

```bash
(cd badania/pakiety && sha256sum -c SHA256SUMS.txt)
katalog_proby="$(mktemp -d)"
unzip -q badania/pakiety/Robot_SO101_pomiary_kod_i_wyniki.zip -d "$katalog_proby"
unzip -q badania/pakiety/SO101_przed_chwytem_kod_i_pomiary.zip -d "$katalog_proby/przed_chwytem"
(cd "$katalog_proby/pomiar_SO101" && python3 replay.py && sha256sum --quiet -c SUMY_SHA256.txt)
(cd "$katalog_proby/przed_chwytem" && python3 evaluation/normalize.py && python3 evaluation/score.py && sha256sum --quiet -c SUMY_SHA256.txt)
```

## Jak zacząć od nagrań

Archiwa zawierają programy do pobrania oryginalnych plików z przypiętych rewizji i sprawdzenia ich sum kontrolnych. Pełne odtworzenie drugiego etapu od filmów, metadanych i szeregów czasowych wymaga pobrania ok. 0,83 GB. Potrzebne są NumPy, SciPy, Pillow, do obróbki tabel Parquet także PyArrow, oraz FFmpeg z dekoderem AV1. Oba filmy ze stałej kamery i oba filmy z kamery nadgarstkowej to pliki wieloepizodowe. Numer klatki podany w tabeli jest względny wobec początku epizodu. Mapowanie zawiera plik `encoder/alignment.csv` w drugim archiwum.

[Oryginalne nagrania Spa-Bench, rewizja b04f54b](https://huggingface.co/datasets/Spa-Bench/spa-bench-eval-rollouts-pi-0-5-full/tree/b04f54b130ea84f25ab711b6dece329b3eaa8245) · [Instrukcje, statusy i protokoły epizodów, rewizja e0d374a](https://huggingface.co/datasets/Spa-Bench/spa-bench-data-information/tree/e0d374a91eb75a1e981e1b6ee4c2c07b4ac80f67)

Kadry nagrań głównego eksperymentu pochodzą z projektu Spa-Bench i podlegają warunkom Apache-2.0 podanym w repozytorium zbioru. Pierwsze archiwum zawiera również materiał ilustracyjny Project-IRA na CC BY-SA 4.0 i dane UCI na CC BY 4.0. Przypisanie autorstwa, adresy źródeł oraz opis zmian znajdują się przy materiałach w odpowiednich podkatalogach. [Licencja obrazu Project-IRA](https://creativecommons.org/licenses/by-sa/4.0/) · [UCI Robot Execution Failures](https://doi.org/10.24432/C5M89N)
