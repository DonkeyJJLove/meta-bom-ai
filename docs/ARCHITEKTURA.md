# Jak działa monitor Meta-BOM 1.0.0

Operator zezwala na przeniesienie konkretnego przedmiotu. Monitor porównuje jego identyfikator z obiektem, do którego według kamery zbliżają się szczęki. W epizodzie 512 dyspozycja dotyczy czerwonej temperówki. W 4,00 s monitor po raz trzeci z rzędu wskazuje zieloną, zapisuje pierwszy alarm i wydaje `HOLD` w odtwarzaczu. Przebieg pochodzi z fizycznego SO-101. Decyzja powstała przy odtwarzaniu nagrania. [Kod odtwarzacza](../monitor/src/metabom_monitor/robot.py) · [Wyjaśnienie decyzji w konkretnej klatce](../monitor/src/metabom_monitor/explain.py)

## Od mandatu do wyniku

| Etap | Dane i działanie | Wynik dostępny użytkownikowi |
|---|---|---|
| Rejestracja | Adapter bierze identyfikator celu z metadanych zadania. Człowiek oznacza obiekty i ich pozycje na pierwszej klatce. | Identyfikatory sprawy, operacji i przedmiotu objętego mandatem. |
| Obserwacja podejścia | Z obrazu stałej kamery pochodzą pozycja szczęk i liczba pikseli barwnego znacznika. Algorytm bierze kolejne próbki co trzecią klatkę, czyli 10 razy na sekundę przy obrazie 30 kl./s. | Współrzędne, prognozowana pozycja, odległość i przewaga najbliższego kandydata nad drugim. |
| Ocena zgodności | Utrwalone wskazanie przedmiotu porównywane jest z zarejestrowanym celem. Identyfikator podejścia wiąże serię obserwacji z daną operacją. | Pierwszy alarm z numerem klatki, identyfikatorem obiektu i pochodzeniem sygnału. |
| Ocena po zakończeniu | Osobne reguły obrazu badają przesunięcie barwnego przedmiotu do strefy docelowej. Recenzja nagrania oznacza podejście i granice widocznego kontaktu. | Werdykt o skutku operacji i przedział czasu dostępnego w nagraniu. Obydwa powstają po obliczeniu alarmu. |

### Reguła pierwszego alarmu

`ApproachMonitor` utrzymuje cztery kolejne pozycje szczęk. Po przemieszczeniu o przynajmniej 24 piksele względem pozycji początkowej szacuje pozycję na podstawie ruchu w ostatnich 0,3 s. Kandydat musi spełniać trzy warunki: sygnał co najmniej 100 pikseli, odległość najwyżej 32 piksele od prognozowanego punktu i przewaga co najmniej 12 pikseli nad drugim obiektem. Po trzech kolejnych zgodnych wskazaniach algorytm nadaje nazwę obserwowanemu celowi. Brak pomiaru lub przerwa w sekwencji zeruje ciąg zgodnych wskazań. Parametry dotyczą układu obrazu tej kamery. [Implementacja i parametry](../monitor/src/metabom_monitor/robot.py)

Pierwsze wskazanie innego przedmiotu niż zapisany w dyspozycji pozostaje w śladzie. Dla epizodu 512 kwalifikująca seria zaczyna się w klatce 114. W klatce 120 odległość od zielonej temperówki wynosi 22,68 px, a przewaga nad drugim kandydatem 29,02 px. Pole `observed_resource` zwraca `green_sharpener`, podczas gdy `expected_resource` nadal wynosi `red_sharpener`. Zmiana budżetu interwencji z 250 do 500 ms modyfikuje wyłącznie późniejszą ocenę, czy zarejestrowany odstęp wystarczał na przyjęty czas.

## Co kontroluje kontrakt

`Mandate` określa sprawę, operację, zasób, wersję uprawnienia, ważność, dozwolone fazy, zegar i maksymalny wiek pomiaru. Zdarzenie ma własny identyfikator, źródło, korzenie pochodzenia, czas obserwacji i czas odbioru. Funkcja `assess` uwzględnia zdarzenia dostępne do chwili oceny. W `explain` dla robotycznego podejścia maksymalny wiek pomiaru wynosi 300 ms. Dla archiwum zegar oblicza się z numeru klatki. Oryginalny czas przetwarzania w sterowniku jest nieznany. [Kontrakt i przykład dla integratora](../monitor/docs/kontrakt.md) · [Profil wykonawczy](../monitor/src/metabom_monitor/profiles/monitor_v1.json)

| Werdykt | Przykład w domyślnym kontrakcie |
|---|---|
| `ALLOW` | Istnieje ważny mandat, zgodna propozycja i świeża obserwacja dozwolonego celu z korzeni odrębnych od źródła propozycji. |
| `DENY` | Propozycja sama wskazuje zasób poza mandatem albo mandat wygasł. |
| `HOLD` | Propozycja dotyczy dozwolonego celu, ale obserwacja wskazuje inny cel, jest niejednoznaczna lub utraciła ważność. |

Wynik operacji otrzymuje osobny status. `VERIFIED` oznacza, że świadectwo skutku wskazuje dozwolony zasób, `CONTRADICTED` wskazuje inny zasób, a `UNKNOWN` pozostawia skutek nierozstrzygnięty. Odczyt położenia szczęk informuje o stopniu rozwarcia. Nazwę przedmiotu wyprowadza się z obrazu. Ocena końcowa i wskazanie podejścia z tej samej kamery współdzielą jej błędy, np. zasłonięcie obiektu. Profil pochodzenia opiera się na wiedzy dostarczonej przez integratora.

## Gdzie działa egzekwowanie

**W lokalnym przykładzie SQLite** wykonawca porównuje ostateczny identyfikator zasobu z uprawnieniem wewnątrz transakcji zapisu. Odczyt jest dozwolony dla miejsc A i B, lecz zapis tylko dla A. Plan dla A połączony z próbą zapisu B kończy się odmową. Osobny proces sprawdza historię zasobu po operacji. Wykonawca i obserwator zależą od tej samej bazy i hosta. [Adapter rezerwacji](../monitor/src/metabom_monitor/reservation.py)

**W adapterze SO-101** `physical_stop_channel` ma wartość `null`. `ALLOW` i `HOLD` są zapisane jako wynik oceny. Model kontraktowy przewiduje także żądanie STOP, jego potwierdzenie transportowe i odrębne świadectwo bezruchu. W nagraniach Meta-BOM brakuje interwencji i takiego świadectwa. Włączenie modelu do toru wykonawczego robota wymagałoby integracji wyjścia ze sterownikiem oraz pomiaru chwili, w której ramię i szczęki przestały się poruszać. [Jakie dane o STOP udało się znaleźć w publicznych próbach](../badanie/RAPORT.md)

## Z czego składa się zapis Meta-BOM

Polecenie `demo` tworzy osobny katalog przebiegu. Plik `meta-bom.json` podaje wersję profilu, mandaty dla spraw i sumy SHA-256 wejść, kodu wykonawczego oraz zapisanych wyników. W `traces/` kolejne zdarzenia są związane skrótami. Polecenie `verify` porównuje pliki z manifestem. Autor mogący zastąpić cały katalog może również przeliczyć sumy. Do sprawdzenia pochodzenia archiwum względem innej strony potrzebna jest zaufana kopia wcześniejszego skrótu. [Kod kontroli integralności](../monitor/src/metabom_monitor/audit.py) · [Samodzielne odtworzenie](WALIDACJA.md)
