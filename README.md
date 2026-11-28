# Jak zatrzymuje się fizyczny SO-101?

**W 20 próbach VoiceGuard ramię zatrzymało się 20 razy. Mediana czasu od końca słowa „stop” do ostatniego ruchu przegubów wyniosła 210 ms.** Co to mówi o robocie sięgającym po niewłaściwy przedmiot? Aby policzyć, ile takich kontaktów udało się powstrzymać, trzeba w tej samej próbie znać wskazany przedmiot, chwilę alarmu, reakcję ramienia i szczęk oraz wynik podejścia. Repozytorium zestawia publiczne dane z rzeczywistych prób SO-101 dostępne do 28 listopada 2026 r. [Pełny raport z nagraniami i źródłami](badanie/RAPORT.md)

## Co da się zmierzyć

| Doświadczenie na SO-101 | Co zarejestrowano | Wynik |
|---|---|---|
| VoiceGuard, głosowe „stop” przy zbliżaniu do celu | Koniec słowa i ostatni ruch przegubów | **20/20 zatrzymań**, mediana **210 ms**. Osobny czas szczęk i droga w milimetrach pozostają nieznane. |
| Quackd E186, przerwanie obrotu klawiszem Enter | Naciśnięcie klawisza i wysłanie STOP do ramienia | **20,4 ms** w jednej próbie. Dalszy czas do bezruchu pozostaje niezmierzony. |
| Quackd E175, przerwanie składania ramienia | Pozycja zmierzona przed naciśnięciem Ctrl-C i odczyt 8 ms po wysłaniu STOP | Między próbkami łokieć zmienił położenie o **3,2°**, a bark o **2,3°**. Przedział obejmuje również ruch sprzed naciśnięcia. |
| Automatyczne HOLD po osiągnięciu progu ruchu łokcia | Dwa odczyty dla każdego z dwóch kierunków ruchu | Po **212,59 ms** i **211,93 ms** zmiana położenia łokcia wyniosła odpowiednio **+0,088°** i **+0,264°**. W drugiej próbie przekroczyła tolerancję. Odczyt chwytaka wynosił 2029 przed i po HOLD w obu próbach. |
| Filtr korygujący trajektorię wokół ruchomej przeszkody | Obserwacja kontaktu z przeszkodą w czterech zadaniach | Bez kontaktu zakończyło się **13/16 prób z filtrem** i **5/16 bez filtra**. Filtr mógł skierować ramię obok przeszkody i kontynuować ruch. |

Porównanie dwóch odczytów enkodera daje zmianę położenia netto. Jednakowe wartości na początku i na końcu przedziału dopuszczają ruch pomiędzy próbkami. Wyznaczenie drogi końcówek szczęk i czasu ich fizycznego zatrzymania wymaga pomiaru trajektorii o wystarczającej rozdzielczości.

## Co wynika dla monitora Meta-BOM

W badanym zadaniu monitor Meta-BOM ma wykryć rozbieżność między przedmiotem wskazanym przez użytkownika a przedmiotem, do którego zbliża się chwytak. W archiwalnym epizodzie 512 monitor zgłosił alarm przy 4,00 s. Przy 4,50 s nadal widać było przerwę między chwytakiem a przedmiotem. Te dwie klatki potwierdzają **co najmniej 0,50 s wyprzedzenia w tej scenie**. W tym przebiegu nie wykonano sprzętowego STOP.

Wśród przejrzanych materiałów liczba prób łączących alarm Meta-BOM, rzeczywisty STOP i sprawdzony wynik kontaktu wynosi **zero**. Odsetek kontaktów z niewłaściwym przedmiotem udaremnionych przez monitor pozostaje nieustalony. Mediana 210 ms z VoiceGuard opisuje inne stanowisko i inny sposób wywołania STOP. Wyniki 13/16 i 5/16 dotyczą omijania przeszkody podczas ruchu.

## Jak sprawdzić dane

W tabeli z siedmioma interwencjami każdy wiersz identyfikuje przebieg, w którym przekroczenie progu błędu śledzenia trajektorii wywołało HOLD. Serwomechanizmy potwierdziły zapis pozycji zadanej we wszystkich siedmiu przypadkach. Druga tabela zawiera dwa kierunki odrębnej próby łokcia. Oba pliki podają adres źródłowego zapisu i jego sumę SHA-256.

| Materiał | Zawartość |
|---|---|
| [Raport badawczy](badanie/RAPORT.md) | Definicje mierzonych zdarzeń, rachunek na odczytach, granice wnioskowania oraz odsyłacze do nagrań i telemetrii |
| [Zatrzymania po błędzie śledzenia](dane/tracking_stops.csv) | 7 interwencji HOLD po przekroczeniu progu |
| [Odczyty łokcia i chwytaka](dane/elbow_hold_checks.csv) | 2 pomiary kontrolne, czas próbek, odchylenie od celu i wynik kontroli tolerancji |

**Źródła pierwotne**  
[VoiceGuard, sekcja 5 i tabela 1](https://arxiv.org/pdf/2611.19984#page=4) · [Quackd E186, nagranie i log](https://github.com/rokbenko/quackd/blob/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e186/README.md) · [Quackd E175, nagranie i log](https://github.com/rokbenko/quackd/blob/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e175/README.md) · [Dwie próby HOLD, surowa telemetria](https://github.com/cdh290718-oss/robotic-arm/blob/7b27ae826280dc1089b565442870ff4de77f5a72/handoff/windows_runtime/20261111_evening_followup/records/elbow_start_threshold/20261111_192228_112405_ElbowThreshold/summary.json) · [Badanie kontaktu z ruchomą przeszkodą](https://arxiv.org/abs/2609.40007)
