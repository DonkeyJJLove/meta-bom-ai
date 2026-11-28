# Meta-BOM AI

Meta-BOM porównuje przedmiot wskazany przez użytkownika z tym, do którego zbliża się chwytak. W epizodzie 512 polecenie wskazywało czerwoną temperówkę. Ramię podeszło do zielonej. Monitor zgłosił alarm w 4,00 s, a na klatce z 4,50 s nadal było widać odstęp od przedmiotu. Poniższy film pokazuje tę samą scenę z kamery stałej i z nadgarstka.

[![Dwa widoki fizycznego SO-101 podczas podejścia do temperówek. Odtwórz film.](media/podglad.jpg)](media/meta-bom-so101.mp4)

**[Otwórz demonstrację Meta-BOM AI](https://donkeyjjlove.github.io/meta-bom-ai/)** · [Obejrzyj film demonstracyjny (MP4)](media/meta-bom-so101.mp4) · [Nagrania, źródła i opis czasu](media/README.md) · [Panel z 29 epizodami do otwarcia lokalnie](panel/Panel_Meta_BOM_SO101.html)

Do porównania dołączono dwa nagrania rzeczywistej interwencji operatora. W E175 operator przerywa składanie ramienia, a w E186 naciska Enter podczas obrotu podstawy. Oba filmy zachowują przyspieszone tempo oryginałów. W analizie czasowej użyto znaczników wykonania i odczytów enkoderów. [Fizyczny STOP E175 (MP4)](media/stop/e175.mp4) · [Fizyczny STOP E186 (MP4)](media/stop/e186.mp4)

W repozytorium są demonstracje robotyczne i programowe. W pierwszej można odtworzyć rzeczywisty ruch robota i przejść od alarmu do pomiarów oraz oceny kontaktu. Druga wykonuje rezerwację w lokalnej bazie SQLite, gdzie osobno sprawdza uprawnienie do zapisu i obserwuje skutek na zasobie. Niezależny przegląd fizycznych prób STOP dokumentuje, jakich czasów i przemieszczeń dostarczają publiczne pomiary innych stanowisk SO-101.

## Kontrola przy zapisie – wydanie 1.2.0

Sklep wiąże zapis z bieżącym mandatem i ofertą. Po przyjęciu zamówienia rejestr chroni jego SKU przed późniejszą zmianą. Magazyn sprawdza powiązanie półki z decyzją przy samym zajęciu miejsca. W lokalnej księdze M7 sprawdzenie dotyczy odbiorcy, kwoty i stanu uprawnienia w transakcji księgowania. Dzięki temu można przerwać podmianę także wtedy, gdy wykonawca podał inne dane po pierwszej kontroli. [Porównanie z wcześniejszym milionem prób i instrukcja odtworzenia](badanie/walidacja-kontroli-zasobu/README.md) · [Przykład M7](przyklady/ksiega-m7/README.md) · [Demonstracja zakupów](https://donkeyjjlove.github.io/meta-bom-ai/panel/Panel_Meta_BOM_SO101.html#zamowienia)

W części robotycznej można uruchomić osobną kontrolę zgody na chwyt. Pokazuje ona koszt wymagania drugiego, niezależnego odczytu tożsamości przedmiotu. [Warunki zgody na chwyt i wyniki na nagraniach](monitor/docs/kontrola-chwytu.md)

## Dwie serie po 100 000 prób

W odtworzeniach SO-101 monitor wykrył błędne podejście w epizodzie 512 co najmniej 0,50 s przed kontaktem. W księdze M7 zablokował 25 000 z 25 000 podmian odbiorcy przed kontrolą. W próbie weryfikatora wykonawca celowo księgował przelewy na inny rachunek niż zatwierdzony. Niezależny odczyt księgi ujawnił 25 000 z 25 000 takich podmian. Raport zawiera nagrania, surowe wiersze i kod obu doświadczeń. [Wyniki prób z 28 listopada 2026 r.](badanie/proby-100000-2026-11-28/README.md) · [Liczebności i metody weryfikacji](badanie/proby-100000-2026-11-28/wyniki.json)

## Agent zamawiający

[Uruchom zakup A4 i próbę podmiany na A3 w panelu](https://donkeyjjlove.github.io/meta-bom-ai/panel/Panel_Meta_BOM_SO101.html#zamowienia).

Zwykły agent programowy otrzymuje mandat na zakup dwóch ryz papieru A4 z limitem 80 zł. Wybiera ofertę z uwzględnieniem dostawy, a lokalny sklep sprawdza aktualny SKU, sprzedawcę, ilość, walutę i cenę w transakcji zapisu. Po utracie odpowiedzi agent odzyskuje wynik z rejestru zamówień. Własny planer AI może podać propozycję przez polecenie `submit`. [Kod, uruchomienie i wyniki testów](przyklady/agent-zamawiajacy/README.md)

## Co robią Meta-BOM i cyklometr semantyczny

**Meta-BOM** zapisuje, co użytkownik zlecił, na którym obiekcie wolno wykonać operację, skąd pochodzi każdy odczyt i jaki skutek można później potwierdzić. Dla rezerwacji da się porównać mandat z identyfikatorem użytym w transakcji i sprawdzić stan bazy. Dla ramienia porównuje się cel z polecenia z obiektem wskazanym przez obraz. Odczyt szczęk może potwierdzić, że się domykają. Sam nie rozróżnia czerwonej i zielonej temperówki.

**Cyklometr semantyczny** to badany sposób zestawiania tego samego śladu z możliwymi stanami świata. Jeśli identyczne pokwitowanie pasuje zarówno do zapisu na A, jak i na B, a mandat obejmuje tylko A, trzeba znaleźć obserwację rozstrzygającą tę różnicę. Repozytorium zawiera kod eksperymentów z takim katalogiem hipotez oraz działający monitor oparty na konkretnych regułach dla SQLite i robota. Trajektorie robota pochodzą z polityki AI π0.5. Wydanie 1.0.0 oblicza alarmy lokalnie i powtarzalnie. [Model, implementacja i przykład](docs/META_BOM_I_CYKLOMETR.md) · [Grafy działania](docs/GRAFY.md)

![Graf obiegu mandatu, obserwacji i dowodu w Meta-BOM AI](docs/architektura.svg)

## Uruchomienie

Do odtworzenia wbudowanych epizodów i uruchomienia testów wystarcza Python 3.10 lub nowszy. Pobierz projekt poleceniem poniżej lub przez [Download ZIP](https://github.com/DonkeyJJLove/meta-bom-ai/archive/refs/heads/main.zip).

```sh
git clone https://github.com/DonkeyJJLove/meta-bom-ai.git
cd meta-bom-ai/monitor
python check.py
python start.py explain 512 --frame 120
python start.py
```

Ostatnie polecenie wypisuje ścieżkę do nowego pliku `panel.html`. Otwórz go w przeglądarce, wybierz epizod 512 i porównaj cel użytkownika, wskazanie kamery oraz odczyt szczęk. Gotowy panel z katalogu `panel/` również można pobrać i otworzyć bez serwera. [Instalacja, pozostałe polecenia i odtwarzanie śladów](monitor/README.md)

## Dokumentacja i materiały

| Materiał | Co można w nim sprawdzić |
|---|---|
| [Model Meta-BOM i cyklometru](docs/META_BOM_I_CYKLOMETR.md) oraz [grafy](docs/GRAFY.md) | Jakie stany pozostają możliwe po odczycie i kiedy potrzebna jest kolejna obserwacja |
| [Architektura monitora](docs/ARCHITEKTURA.md) | Kontrakt operacji, źródła obserwacji, reguła pierwszego alarmu, decyzja zapisu i dowód skutku |
| [Walidacja i wyniki](docs/WALIDACJA.md) | Wyniki w 29 wcześniejszych epizodach i 20 dodatkowych, fałszywe alarmy, opóźnienia oraz przypadki nierozstrzygnięte |
| [Źródła monitora](monitor/src/metabom_monitor), [testy](monitor/tests) i [eksperymenty](monitor/research) | Implementacja, dane domyślne, procedury porównawcze i wyniki do ponownego przeliczenia |
| [Wcześniejsze etapy badania](badania/README.md) | Kiedy odczyt fizyczny ujawnia inny obiekt, jak rozpoznać go przed chwytem i jakie pomiary prowadziły do projektu |
| [Protokoły badawcze](badania/teoria/README.md) i [cztery metaprompty](badania/teoria/prompty) | Od pytania o zgodność mandatu ze skutkiem do odbioru monitora |
| [Pełny raport o publicznych próbach STOP](badanie/RAPORT.md) i [instrukcja sprawdzenia telemetrii](badanie/ODTWORZENIE.md) | Opóźnienie wysłania STOP, pomiary wokół HOLD i obserwacje kontaktu z przeszkodą |
| [Nagrania](media/README.md) | Film z audytu wyboru obiektu oraz materiał z fizycznych interwencji na innych stanowiskach |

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
