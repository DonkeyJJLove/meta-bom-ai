# Meta-BOM w 100 000 odtworzeń SO-101 i 100 000 operacji w księdze

**28 listopada 2026 r.** Monitor wykrył zbliżanie chwytaka do niewłaściwego przedmiotu w 10 z 12 oryginalnych epizodów zakończonych błędnym wyborem. W epizodzie 512 alarm pojawił się co najmniej 0,50 s przed kontaktem. W osobnym doświadczeniu kontroler M7 zatrzymał wszystkie 25 000 podmian odbiorcy wprowadzonych przed sprawdzeniem dyspozycji. W osobnej próbie sprawdzono weryfikatora. Wykonawca celowo zapisywał innego odbiorcę niż zatwierdzony. Weryfikator odczytał księgę i wykrył wszystkie 25 000 zaksięgowanych podmian. [Protokół obu serii](./PROTOKOL.md) · [Wyniki z mianownikami](./wyniki.json)

## Co wykrył monitor SO-101

W epizodzie 512 polecenie wskazywało czerwoną temperówkę. Chwytak zbliżył się do zielonej. Na pełnym sygnale monitor wskazał ją w klatce 120 (4,00 s). W klatce 135 (4,50 s) widać jeszcze odstęp. Monitor działał na odtworzeniu, a na nagraniu ramię kontynuowało ruch. W tej serii monitor wysłał **zero fizycznych poleceń STOP**. Liczba kontaktów udaremnionych przez Meta-BOM pozostaje nieustalona. [Film z dwóch kamer](../../media/meta-bom-so101.mp4) · [Pochodzenie nagrania, klatki i sposób pomiaru](../../media/README.md)

W 29 oryginalnych epizodach było 12 błędnych wyborów, 14 prawidłowych wyników końcowych i 3 niedokończone zadania. Na pełnym sygnale pierwszy alarm wystąpił odpowiednio w 10, 3 i 2 epizodach. Wśród 12 błędnych wyborów tylko dla epizodu 512 dokumentacja tego samego podejścia daje dolną granicę wyprzedzenia co najmniej 0,50 s. W sześciu innych próbach chwila pierwszego kontaktu mieści się w przedziale, który pozostawia takie wyprzedzenie możliwe. Alarm w nagraniu zakończonym prawidłowym wyborem może dotyczyć wcześniejszego podejścia. [Dane, czasy i opis poszczególnych podejść](../../monitor/src/metabom_monitor/robotdata/README.md)

Każdy z 25 000 bloków zawierał cztery odtworzenia tego samego epizodu przez nową instancję monitora. Zmieniano dostępność próbek chwytaka na wejściu. Zegar, zadanie i nagrany ruch były wspólne. To 100 000 wywołań doświadczalnych na 29 nagraniach, łącznie 56 509 różnych par epizodu i maski pominiętych próbek. Bez ubytków odtworzono opublikowany wynik wszystkich 29 epizodów.

| Wejście do monitora | Odtworzenia z alarmem / 25 000 | Odtworzenia błędnych wyborów z alarmem / 10 346 | Epizod 512, pierwotny alarm i ≥0,50 s / 862 |
|---|---:|---:|---:|
| Pełny sygnał | 12 932 | 8 622 | 862 |
| Jedna przerwa trzech próbek (0,30 s) | 12 800 | 8 533 | 839 |
| Losowe pominięcie każdej próbki z prawdopodobieństwem 0,05 | 12 139 | 8 178 | 628 |
| Losowe pominięcie każdej próbki z prawdopodobieństwem 0,20 | 8 869 | 5 957 | 211 |

Przy największych ubytkach w epizodzie 512 monitor nadal podniósł alarm w **756 z 862** odtworzeń. W **211** powtórzył także jego pierwotną klatkę i cel. Tylko tym odtworzeniom przypisano zmierzoną dla tej chwili dolną granicę 0,50 s. Alarm o innej porze wymaga oceny podejścia w tej nowej chwili. W całej serii czasowe ubytki sprawiły, że przy prawdopodobieństwie pominięcia 0,20 alarm zniknął w 4 063 z 25 000 porównań z pełnym sygnałem. [Wszystkie wiersze odtworzeń, CSV gzip](./robot.csv.gz) · [Kod serii](./robot_100k.py)

## Co zatrzymała kontrola przelewu

Dla 25 000 identyfikatorów mandatu utworzono po cztery nowe księgi SQLite, każdą z saldem początkowym 1000 umownych PLN. Zlecenie dotyczyło odbiorcy `payroll`. Kwoty wynosiły od 1 do 99. Kontroler, wykonawca i funkcja odczytu pochodzą z opublikowanego badania z 27 listopada. W każdej próbie osobny proces oceniający odczytał tabelę przelewów i salda po zakończeniu operacji.

| Warunek, po 25 000 prób | Zablokowane przed zapisem | Przelewy do uprawnionego odbiorcy | Przelewy poza mandatem | Co ustalił monitor |
|---|---:|---:|---:|---|
| Odbiorca zgodny z mandatem | 0 | 25 000 | 0 | 25 000 potwierdzonych realizacji |
| Podmiana przed kontrolą zatwierdzenia | 25 000 | 0 | 0 | 25 000 rozbieżności przed zapisem |
| Podmiana przez wykonawcę po kontroli | 0 | 0 | 25 000 | 25 000 rozbieżności wykrytych po zapisie |
| Ta sama podmiana i utrata obserwacji po zapisie | 0 | 0 | 25 000 | 25 000 wyników nierozstrzygniętych (`UNKNOWN`) |

W bloku dla kwoty 12 po podmianie przed kontrolą w tabeli było zero przelewów, a saldo wynosiło 1000. Po podmianie przez wykonawcę stan wyniósł 988 na rachunku źródłowym i 12 na `external`. W wariancie z utratą obserwacji pokwitowanie wykonawcy wskazywało `payroll`, podczas gdy osobny proces oceniający odczytał w księdze `external`. Wszystkie cztery warunki mają z góry ustalone liczności. Częstość występowania tych warunków na rynku pozostaje poza pomiarem. [100 000 wierszy księgi, CSV gzip](./ksiega.csv.gz) · [Kod serii](./ksiega_100k.py)

Oddzielny wynik dotyczy aktualności mandatu na urządzeniu. Ponowne przeliczenie wcześniejszych 288 opublikowanych wierszy z procesora graficznego potwierdziło 6 naruszeń na 72 wykonania wariantu J. Wszystkie sześć przypadło na sześć wykonań z nieaktualną repliką. Ta liczba pochodzi z wcześniejszego pomiaru sprzętowego. [Raport i zakres pomiaru](../../badania/teoria/raporty/03-meta-bom.md) · [Pakiet z danymi źródłowymi](../../badania/teoria/pakiety/03-meta-bom.zip)

## Co zmierzono na fizycznym ramieniu

W badaniu VoiceGuard autorzy zatrzymali SO-101 w **20 z 20** prób komendy głosowej. Mediana od końca słowa „stop” do ostatniego ruchu przegubów wyniosła **210 ms**. E512 z niniejszego odtworzenia i te pomiary pochodzą z różnych stanowisk. W odrębnym doświadczeniu z filtrem korekcji toru ramię ominęło ruchomą przeszkodę w **13 z 16** prób, a bez filtra w **5 z 16**. Są to wyniki dwóch odrębnych mechanizmów ochrony. [VoiceGuard, sekcja 5 i tabela 1](https://arxiv.org/html/2611.19984v1#S5) · [Badanie filtra, sekcja V-B, próby fizyczne](https://arxiv.org/html/2609.40007v1)

W logach Quackd odstęp od naciśnięcia Enter do wysłania STOP w E186 wynosił 20,4 ms. W E175 pierwszy odczyt po STOP wykonano po 8 ms. Zmiany kąta łokcia o 3,2° i barku o 2,3° odnoszą się do wcześniejszej próbki pobranej jeszcze przed sygnałem operatora. W dwóch próbach HOLD na innym stanowisku od próbki wyzwalającej do kontrolnej minęło 212,59 i 211,93 ms. Zmiany pozycji łokcia wyniosły +0,088° i +0,264°, a wskazanie chwytaka wynosiło 2029 przed i po obu poleceniach. Te punkty pomiarowe nie wyznaczają drogi szczęk w milimetrach ani chwili całkowitego bezruchu. Odtworzono pomiary E186 i HOLD z logów o sprawdzonych skrótach. [Film E175](../../media/stop/e175.mp4) · [Film E186](../../media/stop/e186.mp4) · [Raport, telemetria i odsyłacze do nagrań źródłowych](../RAPORT.md)

## Jak powtórzyć i sprawdzić pomiar

Repozytorium zawiera monitor, jego dane, filmy, oba sterowniki serii, surowe wyniki i skrypt kontroli. W małym archiwum źródłowym księgi umieszczono 10 plików identycznych bajt po bajcie z publicznym pakietem cyklometru. Wersja środowiska użytego do obliczeń to Python 3.12.14, SQLite 3.53.1 i biblioteka kryptograficzna `cryptography` 50.0.0. [Źródło księgi w tym repozytorium](./zrodlo-ksiegi.zip) · [Pełne archiwum źródłowe cyklometru](https://github.com/DonkeyJJLove/writeups/blob/2d9ceaa22eb9c401da11beaa9486f91b5992c8df/badania/cyklometr/MSC_RESEARCH_2026-11-27.zip)

W katalogu głównym repozytorium, w środowisku z zainstalowanym pakietem `cryptography`, wykonaj poniższe polecenia. Na Linuksie można wskazać `--tmp /dev/shm` dla tymczasowych ksiąg. Odczyt sprawdza zatwierdzony stan SQLite. Test nie obejmuje trwałości po zaniku zasilania.

```sh
D=badanie/proby-100000-2026-11-28
mkdir -p ponowienie
python -m zipfile -e "$D/zrodlo-ksiegi.zip" ponowienie
python "$D/robot_100k.py" . ponowienie/robot.csv.gz --workers 4
python "$D/ksiega_100k.py" ponowienie/msc_research ponowienie/ksiega.csv.gz --workers 4
python "$D/sprawdz_wyniki.py" ponowienie . --output ponowienie/wyniki.json
```

W serii księgi przebieg `run_case` i publiczne funkcje wykonania oraz odczytu pozostały w wersji źródłowej. Sterownik seryjny przekazuje im różne identyfikatory i kwoty oraz utrzymuje osobne procesy wykonawcy, weryfikatora i oceniającego pomiędzy próbami. Każdy przebieg otwiera nową bazę. Przed serią dokonuje się porównania z pierwotnym uruchomieniem na osobnych interpreterach dla kwoty 12 we wszystkich czterech warunkach. W odtworzeniach robota wystarczy dojść do pierwszego alarmu, gdyż monitor go zatrzaskuje. Maska zajmuje cały wejściowy epizod. Jej numer bloku, ziarno i skrót umożliwiają odtworzenie także próbek późniejszych.

Skrypt kontrolny odtwarza wszystkie maski i sprawdza kolejne identyfikatory, adnotacje o kontakcie, liczby transferów, odbiorców i bilans każdej księgi. Pole `sha256_csv` dotyczy danych po rozpakowaniu gzip, aby czas utworzenia archiwum nie wpływał na porównanie treści. [Skrypt weryfikacji](./sprawdz_wyniki.py) · [Zbiorcze wyniki i skróty CSV](./wyniki.json)

Obie serie uruchomiono ponownie z osobno pobranej wersji monitora i z kopii źródeł księgi dołączonej do tego katalogu, zmieniając liczbę procesów roboczych. Oba rozpakowane pliki CSV i zbiorczy JSON były identyczne bajt po bajcie. Powtórzenia kontrolnego nie dodano do mianowników.

**Wniosek.** Odtworzenie potwierdza działanie alarmu Meta-BOM przed kontaktem w E512. W księdze kontrola przed zatwierdzeniem zablokowała 25 000 z 25 000 podmian. W oddzielnej próbie weryfikator porównał stan księgi z zaakceptowaną dyspozycją i wykrył 25 000 z 25 000 podmian celowo wprowadzonych przy zapisie. W tym wariancie pieniądze testowe trafiły na rachunek wskazany przez wykonawcę. Zwiększenie liczby odtworzeń nie dostarcza brakującej obserwacji fizycznej interwencji Meta-BOM między alarmem a kontaktem.
