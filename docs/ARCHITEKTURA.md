# Jak działa monitor Meta-BOM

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

**Zasób sprawdza mandat przy zapisie.** Agent może przygotować poprawny plan, a do wykonawcy może trafić inny identyfikator. Każda z trzech aplikacji lokalnych wiąże decyzję z konkretną zmianą stanu.

| Zasób | Co sprawdza przy operacji | Co odczytuje weryfikator |
|---|---|---|
| Sklep | Aktualną ofertę i warunki zakupu. Przyjęta pozycja zamówienia jest chroniona przed ponowną modyfikacją. | Wiersz zamówienia, cenę i stan zapasu. |
| Magazyn | Powiązanie miejsca z mandatem oraz decyzją w chwili zajmowania miejsca. | Zajętość miejsca i historię rezerwacji. |
| Księga M7 | Treść dyspozycji, odbiorcę, kwotę, aktualną wersję uprawnienia i środki. | Wpis przelewu i salda rachunków. |

W magazynie użytkownik może pozwolić na odczyt A i B, a na zapis tylko A. Próba zajęcia B pod takim mandatem kończy się odmową. Wyłączenie świadka może pozbawić monitor wiedzy o skutku. Reguła w bazie nadal działa, a po powrocie obserwacji można odczytać stan ponownie. Weryfikator korzystający z osobnego połączenia z tą samą bazą nadal zależy od jej hosta. [Adapter rezerwacji](../monitor/src/metabom_monitor/reservation.py) · [Sklep](../przyklady/agent-zamawiajacy/README.md) · [Księga](../przyklady/ksiega-m7/README.md)

**W adapterze SO-101** `physical_stop_channel` ma wartość `null`. `ALLOW` i `HOLD` są zapisane jako wynik oceny. Model kontraktowy przewiduje także żądanie STOP, jego potwierdzenie transportowe i odrębne świadectwo bezruchu. W nagraniach Meta-BOM brakuje interwencji i takiego świadectwa. Włączenie modelu do toru wykonawczego robota wymagałoby integracji wyjścia ze sterownikiem oraz pomiaru chwili, w której ramię i szczęki przestały się poruszać. [Jakie dane o STOP udało się znaleźć w publicznych próbach](../badanie/RAPORT.md)

**Przy ocenie zgody na chwyt** funkcja `assess_grasp` otrzymuje mandat od właściciela i historię sygnałów. Dwa kanały mają niezależnie wskazać ten sam przedmiot, w ramach bieżącego podejścia i dopuszczalnego wieku pomiaru. Funkcja zwraca decyzję programową. Gdy wcześniejsze wskazanie innego przedmiotu nadal blokuje tę samą operację, identyfikator tego pomiaru trafia do listy dowodów. W kampanii dwóch milionów przypadków trzy aplikacje oceniano na podstawie stanu rejestrów po próbie, a tę funkcję na podstawie zwróconej decyzji. [Opis kontroli chwytu](../monitor/docs/kontrola-chwytu.md) · [Protokół i wyniki](../badanie/proby-2m/README.md)

## Z czego składa się zapis Meta-BOM

Polecenie `demo` tworzy osobny katalog przebiegu. Plik `meta-bom.json` podaje wersję profilu, mandaty dla spraw i sumy SHA-256 wejść, kodu wykonawczego oraz zapisanych wyników. W `traces/` kolejne zdarzenia są związane skrótami. Polecenie `verify` porównuje pliki z manifestem. Autor mogący zastąpić cały katalog może również przeliczyć sumy. Do sprawdzenia pochodzenia archiwum względem innej strony potrzebna jest zaufana kopia wcześniejszego skrótu. [Kod kontroli integralności](../monitor/src/metabom_monitor/audit.py) · [Samodzielne odtworzenie](WALIDACJA.md)
