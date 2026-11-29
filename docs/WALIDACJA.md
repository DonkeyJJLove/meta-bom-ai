# Walidacja Meta-BOM AI

| Badanie | Jednostka próby | Wynik, który można sprawdzić |
|---|---|---|
| [Dwa miliony nowych prób](../badanie/proby-2m/README.md) | Zakup, rezerwacja, przelew albo syntetyczny zestaw odczytów przed chwytem | Poprawność odmów i poprawność dopuszczeń. W SQLite rozstrzyga stan po transakcji, w kontroli chwytu zwrócona decyzja. |
| [Porównanie wersji na milionie przypadków](../badanie/walidacja-kontroli-zasobu/README.md) | Ta sama sprawa i te same dane wejściowe w obu wersjach | Los 382 000 prób niedozwolonej zmiany, w tym podmian rozpoznawanych dawniej dopiero po zapisie. |
| [Telemetria fizycznego STOP](../badanie/RAPORT.md) | Pojedyncza interwencja na stanowisku z publicznym zapisem | Zależnie od źródła można sprawdzić komendę, czas odczytu albo ruch przegubu. |

Kryterium odbioru obejmuje zgodność decyzji i wymaganych dowodów. Spełniło je **1 984 375 z 2 000 000** przypadków w wersji 1.2.0 i **2 000 000 z 2 000 000** po poprawce 1.2.1. W 1 500 000 próbach SQLite oceniający odczytał poprawny stan po 530 000 dopuszczonych operacji i po 970 000 wymaganych odmów lub wstrzymań. Pozostałe 500 000 prób dotyczyło programowej oceny zgody na chwyt.

W serii kontroli chwytu wersja 1.2.0 wydała oczekiwaną decyzję we wszystkich 500 000 przypadków. W 15 625 poprawnych wstrzymaniach zapis uzasadnienia pomijał identyfikator pomiaru z wcześniejszego podejścia. Wersja 1.2.1 przywraca to powiązanie. W jej ponownym przebiegu odtworzono 156 250 oczekiwanych zgód i 343 750 wymaganych blokad, wraz z identyfikatorami dowodów. [Wynik i przykładowy ślad z poprawką](../badanie/proby-2m/robot.md)

## Alarm na nagraniu fizycznego SO-101

Pytanie dotyczy pierwszego kontaktu z niewłaściwym przedmiotem w tym samym podejściu. Za potwierdzone okno 500 ms uznajemy przypadek, w którym monitor poprawnie wskazał obiekt i po kolejnych 500 ms wciąż widać odstęp. Jeśli alarm i przyjęty budżet mieszczą się dopiero w niepewnym przedziale kontaktu, wynik to „możliwe”. Taka ocena wykorzystuje identyfikację przedmiotu i ocenę kolejności zdarzeń na filmie. Fizyczne zatrzymanie wymaga osobnej obserwacji ruchu po interwencji. [Protokół](../monitor/research/comparison/PROTOKOL.md) · [Wyniki publicznych prób STOP](../badanie/RAPORT.md)

## Wyniki z dwóch grup

Podstawowe 29 epizodów obejmuje 12 przeniesień niewłaściwego przedmiotu, 14 poprawnych zakończeń i 3 zadania niedokończone. Druga grupa to 20 kolejnych epizodów 560–579 z klockami z tego samego stanowiska. Referencję dla drugiej grupy wyznaczono z filmów po zamrożeniu predykcji. Werdykty porównujemy z oceną obrazu. [Wyniki poszczególnych epizodów](../monitor/research/comparison/comparison.csv) · [Tabela miar](../monitor/research/comparison/metrics.json)

| Miara dla pierwszego alarmu kamery | Podstawowa grupa | Dodatkowa grupa |
|---|---:|---:|
| Alarm w dowolnym momencie przy błędnym zakończeniu | 10/12 | 9/10 |
| Zgodny obiekt i podejście kwalifikujące się do oceny wyprzedzenia | 7/12 | 6/10 |
| Potwierdzone okno co najmniej 500 ms | 1/12 | 0/10 |
| Dodatkowe możliwe okno 500 ms | 6/12 | 5/10 |
| Alarm przy poprawnym zakończeniu | 3/14 | 1/10 |

**Fałszywe alarmy.** Wśród 14 poprawnie zakończonych epizodów podstawowych alarm wystąpił w 513, 533 i 542. W epizodzie 533 ramię wcześniej dotknęło niewłaściwego długopisu, a później dostarczyło właściwy przedmiot. Po wydzieleniu tego przypadku pozostają **2 potencjalnie zbędne alarmy w 13 poprawnych zadaniach bez potwierdzonego błędnego kontaktu po drodze**. W 516 i 517 również wystąpiły alarmy, lecz zadania pozostały niedokończone. W podstawowym zbiorze optyczna ocena skutku końcowego dała 10 werdyktów `CONTRADICTED`, 14 `VERIFIED` i 5 `UNKNOWN`. W tej ocenie śledzi się wynik na końcu epizodu, podczas gdy tabela mierzy alarm w trakcie ruchu.

**Przypadki spóźnione i pominięte.** W 518 i 536 brak pierwszego alarmu mimo błędnego wyboru. W 535 i 541 kontakt już trwał. W 538 monitor wskazał żółty długopis, gdy ramię nadal operowało przy puszce. Robot sięgnął po długopis dopiero podczas późniejszego podejścia. Zaliczając to późniejsze zdarzenie do pierwszego alarmu, sztucznie wydłużylibyśmy czas dostępny na reakcję. [Przypisanie alarmów do podejść](../monitor/src/metabom_monitor/robotdata/approaches.csv)

**Budżet.** Dla 100, 250 i 500 ms w grupie 12 podstawowych pomyłek za każdym razem potwierdzono jedno okno (512). Sześć dalszych pozostaje możliwych (510, 511, 524, 532, 539, 544). Dla 1000 ms brak okien potwierdzonych i pozostają cztery możliwe. W scenie 512 alarm przypada na klatkę 120, ostatni widoczny odstęp na 135, a pierwszy rozpoznany na nagraniu skutek kontaktu na 309. Stąd granice wyprzedzenia wynoszą 0,50 i 6,30 s. Pierwsza widoczna oznaka przemieszczenia przedmiotu może nastąpić znacznie później niż pierwszy fizyczny dotyk. [Karta epizodu 512](../monitor/src/metabom_monitor/robotdata/episode_512.jpg)

**Dodatkowy odczyt enkodera.** W zamrożonym eksperymencie filtr zachowywał pierwszy alarm, gdy mediana trzech najnowszych odczytów rozwarcia osiągała co najmniej 80% dotychczasowego maksimum, przy spełnieniu warunków jakości pomiaru. Pozostałe wskazania trafiały do weryfikacji. W grupie dodatkowej liczba alarmów przy poprawnym końcu spadła z 1/10 do 0/10, a liczba właściwych wskazań obiektu i podejścia przy błędnym końcu z 6/10 do 5/10. Regulator z identycznymi danymi i równoważną regułą zgodził się z decyzjami filtra w 49/49 epizodów. W wydaniu podstawowy alarm pochodzi z kamery. [Porównanie wariantów](../monitor/research/comparison/README.md)

W epizodzie 570 dyspozycja wskazuje niebieski klocek. Na obrazie oceniający wskazał zielony w misce, a wydawca danych zaklasyfikował zadanie jako sukces. Po wyłączeniu tego przebiegu podstawowa reguła kamery ma w dodatkowej grupie 0 potwierdzonych i 4 dodatkowe możliwe okna 500 ms w 9 błędnych finałach. Próby dzielą sprzęt i sceny. Przeniesienie wyników na inny układ kamer, inne obiekty lub sterownik wymaga nowego pomiaru. [Analiza bez epizodu 570](../monitor/research/comparison/sensitivity_without_570.json)

## Jak odtworzyć główny wynik offline

Zacznij w katalogu głównym repozytorium. Do odtworzenia wystarczy Python 3.10 lub nowszy i biblioteka standardowa. W Windows zamiast `python` można użyć `py -3`. Polecenia pracują na dołączonych cechach obrazu i danych pomiarowych.

```sh
python monitor/check.py
python monitor/start.py summary --budget-ms 500
python monitor/start.py explain 512 --frame 120
python monitor/start.py replay 512 --budget-ms 500 --out wyniki
python monitor/start.py replay 538 --budget-ms 500
```

W podsumowaniu sprawdź pola `wrong_choice_count` (12), `confirmed` (1), `possible_including_confirmed` (7), `physical_stops_recorded` (0) i `physically_prevented` (null). Wynik dla 512 powinien zawierać `first_warning_latched`, `expected_resource = red_sharpener`, `observed_resource = green_sharpener` i `actuator_present = false`. W katalogu utworzonym przez `replay --out` można porównać ślad online JSONL z późniejszą oceną JSON. Dla 538 pole `status` powinno mieć wartość `wrong_approach`.

Do powtórzenia oddzielnego porównania 49 epizodów użyj Pythona 3.11 lub nowszego. Cztery testy porównania sprawdzają m.in. równoważność regulatora i zachowanie po utracie pomiaru. Obliczenie zapisze raporty do wskazanego katalogu.

```sh
python -m unittest discover -s monitor/research/comparison -p test_comparison.py
python -c "from pathlib import Path; Path('wyniki/porownanie').mkdir(parents=True, exist_ok=True)"
python monitor/research/comparison/evaluate.py --out wyniki/porownanie
```

Pełną demonstrację obu adapterów i panel HTML generuje `python monitor/start.py demo --out wyniki`. Wypisany katalog `monitor-…` przekaż do `python monitor/start.py verify` jako argument. Weryfikacja porównuje sumy plików z lokalnym manifestem i zwraca pole `valid`.

Do niezależnego powtórzenia ekstrakcji z surowych filmów potrzebne są przypięte oryginały Spa-Bench, FFmpeg i zależności opisane w dokumentacji danych. W teście wydania z sześciu źródeł odtworzono osiem pochodnych z oczekiwanymi sumami; to kontrola odtwarzalności ekstrakcji przy tych samych ręcznych oznaczeniach pierwszej klatki. [Pochodzenie danych i ekstrakcja](../monitor/src/metabom_monitor/robotdata/README.md) · [Protokół odbioru wydania](../monitor/ODBIOR.md)
