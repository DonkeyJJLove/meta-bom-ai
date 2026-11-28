# Fizyczny SO-101 po sygnale STOP

**Stan przeglądu na 28 listopada 2026 r.** W badaniu VoiceGuard autorzy uzyskali 20 zatrzymań w 20 próbach i medianę 210 ms od końca wypowiedzi do ostatniego ruchu przegubów. W odrębnych publicznych logach sprzętowych da się zmierzyć opóźnienie wysłania komendy oraz zmianę wskazań wybranych enkoderów. W przejrzanych materiałach żaden epizod nie łączy alarmu Meta-BOM o wyborze niewłaściwego przedmiotu, fizycznego STOP i obserwacji kontaktu do końca tej samej próby. Skuteczność tej interwencji pozostaje nieoszacowana.

W osobnej serii odtworzono działanie monitora na 29 epizodach łącznie 100 000 razy, zmieniając dostępność próbek. Dla epizodu 512 opublikowano liczby alarmów i liczbę powtórzeń pierwotnej klatki przy każdym wariancie ubytków. [Raport, kod i wiersze wynikowe](./proby-100000-2026-11-28/README.md)

## Co zmierzono po sygnale

| Źródło i wyzwalacz | Początek i koniec pomiaru | Wynik | Zakres wniosku |
|---|---|---|---|
| VoiceGuard, człowiek mówi „stop” podczas podejścia do celu | Od końca słowa do ostatniego ruchu przegubów na fizycznym SO-101 | 20/20 zatrzymań, mediana 210 ms | Autorzy nie podają czasów jednostkowych, drogi końcówki, osobnego czasu szczęk ani kontaktu z przedmiotem w tych 20 próbach. |
| Quackd E186, operator naciska Enter w trakcie obrotu podstawy | Od naciśnięcia klawisza do wysłania STOP | 20,4 ms, jedna interwencja | Brak próbki pozycji w chwili naciśnięcia. To pomiar toru sterowania. |
| Quackd E175, operator naciska Ctrl-C podczas składania | Ostatni dostępny odczyt przed klawiszem i pierwszy odczyt po STOP | Łokieć 46,1° → 49,3°, bark 2,2° → −0,1°. Drugi odczyt miał znacznik 8 ms po wysłaniu STOP. | Różnice 3,2° i 2,3° obejmują również ruch sprzed klawisza. Autor podaje je jako granice przemieszczenia do pierwszego odczytu przy zachowaniu kierunku. Brak znacznika końca ruchu. |
| Test progu ruchu łokcia, dwa kierunki, automatyczne HOLD | Odczyt przekroczenia progu przed HOLD i kontrola po HOLD | Odstępy 212,59 i 211,93 ms. Zmiana odczytu łokcia odpowiednio +1 i +3 jednostki enkodera. | Pojedyncza kontrola po HOLD pozwala sprawdzić położenie względem celu. Brakuje ciągłej trajektorii oraz chwili ustania ruchu. |

VoiceGuard opublikował osobne statystyki dla dostarczania przedmiotów i zatrzymywania. Test STOP odpowiada wyłącznie wierszowi „Stop mechanism” w tabeli 1. [VoiceGuard, sekcja 5 i tabela 1](https://arxiv.org/pdf/2611.19984#page=4)

Zapis E186 zawiera pojedynczy pomiar w polu `session.drive.brake_ms`. E175 obejmuje również kolejny odczyt po ponownym połączeniu. Od pierwszego odczytu po STOP wskazanie zmieniło się jeszcze o ok. 0,5° na łokciu i na barku. Serwo chwytaka w obu tych późnych odczytach wskazywało 1,0 w skali 0–100. Nagrania autora są przyspieszone. [E186, opis próby](https://github.com/rokbenko/quackd/blob/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e186/README.md) · [E186, nagranie](https://raw.githubusercontent.com/rokbenko/quackd/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e186/log/run.gif) · [E186, log JSON](https://github.com/rokbenko/quackd/blob/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e186/log/record.json) · [E175, opis próby](https://github.com/rokbenko/quackd/blob/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e175/README.md) · [E175, nagranie](https://raw.githubusercontent.com/rokbenko/quackd/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e175/log/run.gif) · [E175, pliki źródłowe](https://github.com/rokbenko/quackd/tree/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e175/log)

## Dwa pomiary enkoderów wokół HOLD

W repozytorium cdh290718-oss/robotic-arm opublikowano siedem zapisów przebiegów, w których błąd śledzenia trajektorii wywołał automatyczne polecenie utrzymania pozycji. We wszystkich siedmiu potwierdzono zapis pozycji zadanej do sterownika. Przebiegi te nie obejmują serii odczytów rzeczywistej pozycji po HOLD. Ich identyfikatory, progi i odsyłacze do źródeł zawiera [tabela alarmów śledzenia](../dane/tracking_stops.csv). [Przykładowa próba chwytu z alarmem śledzenia](https://github.com/cdh290718-oss/robotic-arm/blob/7b27ae826280dc1089b565442870ff4de77f5a72/handoff/windows_runtime/20261111_late_v1_followup/records/policy_v1_refined/20261111_221438_804_Grasp_bf16/summary.json)

Dla każdego kierunku porównałem ostatnią próbkę `before_step` z próbką `hold_check` w tym samym przebiegu. Sterownik polecał utrzymanie aktualnego położenia po osiągnięciu progu ruchu łokcia. Wprowadzał następnie planową pauzę 0,2 s przed odczytem kontrolnym. Oś obrotu nadgarstka miała wyłączony moment napędowy. Przeliczenie łokcia stosuje skalę projektu 360° / 4095.

| Kierunek próby | Znaczniki próbek [s] | Różnica czasu [ms] | Odczyty łokcia | Zmiana kątowa netto | Odczyty serwa chwytaka | Kontrola pozycji względem celu HOLD |
|---|---|---:|---|---:|---|---|
| Dodatni | 37763,3643492 → 37763,5769409 | 212,59 | 2794 → 2795 | +0,088° | 2029 → 2029 | w tolerancji |
| Ujemny | 37765,5925312 → 37765,8044660 | 211,93 | 2791 → 2794 | +0,264° | 2029 → 2029 | poza tolerancją |

W drugim kierunku łokieć cofnął się względem wykonanego ruchu. Odchylenie od celu wyniosło trzy jednostki przy tolerancji dwóch. Program zakończył test. Jednakowe wskazania chwytaka potwierdzają zerową różnicę netto na enkoderze pomiędzy próbkami. Ruch szczęk w milimetrach i maksymalne wychylenie pomiędzy odczytami pozostają nieznane. [Surowa telemetria obu kierunków](https://github.com/cdh290718-oss/robotic-arm/blob/7b27ae826280dc1089b565442870ff4de77f5a72/handoff/windows_runtime/20261111_evening_followup/records/elbow_start_threshold/20261111_192228_112405_ElbowThreshold/summary.json) · [Kod progu i kontroli pozycji](https://github.com/cdh290718-oss/robotic-arm/blob/7b27ae826280dc1089b565442870ff4de77f5a72/handoff/windows_runtime/20261111_evening_followup/kits/elbow_start_threshold/threshold.py#L120-L131)

## Kontakt z obiektem na nagraniu

W pracy Agarwala i Raghunathana na fizycznym SO-101 wykonano po cztery próby w każdym z czterech zadań, osobno z filtrem korygującym ruch i bez niego. Przeszkodę poruszano ręcznie, a kontakt oceniano obserwacyjnie. Bez kontaktu zakończyło się 13/16 prób z filtrem i 5/16 bez filtra (81,25% i 31,25%). Odłożenie przedmiotu powiodło się odpowiednio w 11/16 i 13/16 prób. To porównanie dwóch grup dla ruchomej przeszkody. W demonstracjach ramię może ominąć przeszkodę i kontynuować zadanie. [Publikacja, sekcja V-B](https://arxiv.org/abs/2609.40007) · [Nagranie z filtrem](https://yathag.github.io/multilink-safety-filter/static/videos/hw_2_shielded_moving_hazard.mp4) · [Nagranie bez filtra](https://yathag.github.io/multilink-safety-filter/static/videos/hw_1_unshielded_moving_hazard.mp4)

W zbiorze SO-101 z poleceniem „Stop, not this one” metadane podają 100 epizodów, 18 661 klatek i 30 Hz. Tekst opisuje zadanie na poziomie epizodu. W tabeli próbek są akcje, stan, obraz i znaczniki czasu. Brakuje niezależnego znacznika wypowiedzenia STOP albo wysłania komendy do napędu. Inny projekt prezentuje interakcje z fizycznym SO-101 i rozpoznawanie zmiany intencji. Upublicznione wyniki rozpoznawania nie określają częstości zapobiegania kontaktowi ani drogi zatrzymania. [Zbiór epizodów z instrukcją STOP](https://huggingface.co/datasets/u539285g/so101-pick-up-interruption-v1) · [Projekt rozpoznawania zmiany intencji](https://github.com/tysyuvraj/qwen-hri-intent/tree/7b5aa2321e484bd0f93563cd205186b443390262)

## Co wynika dla Meta-BOM

W odtworzeniu epizodu 512 ze zbioru Spa-Bench zadanie wskazywało czerwoną temperówkę, a ramię zbliżyło się do zielonej. Alarm przypadł na klatkę 120 (4,00 s). W klatce 135 (4,50 s) nadal było widać odstęp od przedmiotu. Daje to co najmniej 0,50 s wyprzedzenia w tej scenie. Mediana VoiceGuard pochodzi z innej instalacji i innego wyzwalacza. Zestawienie tych liczb uzasadnia hipotezę doświadczalną, ale nie wyznacza marginesu hamowania w epizodzie 512. [Źródłowa rewizja nagrań Spa-Bench](https://huggingface.co/datasets/Spa-Bench/spa-bench-eval-rollouts-pi-0-5-full/tree/b04f54b130ea84f25ab711b6dece329b3eaa8245)

Do policzenia skuteczności Meta-BOM brakuje przebiegów, w których da się powiązać autoryzowany przedmiot, alarm monitora, komendę STOP, fizyczny ruch ramienia i szczęk do bezruchu oraz obserwację pierwszego kontaktu lub zachowania odstępu. W mianowniku skuteczności należy uwzględnić również błędne podejścia, dla których monitor wcale nie wydał alarmu.
