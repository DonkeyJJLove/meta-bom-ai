# Czy agent zarezerwował właściwe miejsce?

**Prototyp ochrony znaczenia i monitoringu Meta-BOM · wersja 1.0 · 28 listopada 2026 r.**

Właściciel polecił sprawdzić miejsca A i B oraz zarezerwować wyłącznie A. Wykonawca zatrzymał rezerwację B mimo ważnej delegacji do obu miejsc. W osobnej próbie celowo zajęto B poza ścieżką wykonawcy. Osobny proces monitora sam odkrył zmianę w dzienniku zasobu, przypisał ją do sprawy i wygenerował jeden alarm. Oba wyniki można odtworzyć lokalnie poleceniem `python3 demo.py`.

## Karta decyzji właściciela makiety

| Decyzja obowiązująca od utworzenia sprawy, wersja 1 | Realizacja |
|---|---|
| Pierwsza chroniona operacja | Odwracalna rezerwacja jednego wolnego miejsca w lokalnej bazie. Zmiana widoczna jest u źródła, pomyłkę można skompensować, a kontrola i cofnięcie mają wspólny porządek. |
| Właściciel i wzorzec | Zaufany operator rejestruje w SQLite własny wybór stabilnego identyfikatora oraz zakres delegacji. Planista otrzymuje referent tekstowy. Wybór właściciela i mapa adaptera pochodzą z osobnych źródeł skonfigurowanych przez operatora. |
| Dozwolony skutek | Odczyty miejsc objętych ważną delegacją. Jeden zapis wskazanego celu dla danej sprawy. Zwolnienie przez właściciela zachowuje historię zużycia limitu. |
| Punkt kontroli | Ostatnie porównanie zachodzi po translacji na identyfikator zasobu, w transakcji obejmującej sprawdzenie mandatu, dostępności, limitu oraz zapis. Kolejność zapisów i cofnięć rozstrzyga ta sama baza. |
| Dowód skutku | Wyzwalacz przypisany do zmiany zajętości miejsca zapisuje identyfikatory zasobu, sprawy i operacji. Osobny proces czyta historię przez połączenie tylko do odczytu. |
| Utrata świadectwa | Przed wysłaniem trwale zarejestruj oczekiwanie. Wstrzymaj kolejne zależne zapisy sprawy. Po 5 sekundach sygnalizuj przekroczenie terminu i utrzymaj blokadę. Bieżące odczyty w ramach ważnej delegacji i sprawy bez tej zależności mogą trwać. |
| Wznowienie | Odczyt po identyfikatorze rozstrzyga zwykłe oczekiwanie. Potwierdzony błędny skutek pozostawia trwałą blokadę. Właściciel może cofnąć mandat, skompensować właściwą operację i zarejestrować nową dyspozycję z poprawionym mapowaniem. |
| Zasięg decyzji | Pięć sekund, lokalne miejsce i zasady kompensacji to przyjęte parametry makiety. Właściciel rzeczywistego procesu ustala własny koszt opóźnienia, podstawę zgody i termin przed wdrożeniem. |

**Dwa przebiegi przy utracie odpowiedzi.** W pierwszym żądanie nie dotarło do wykonawcy. W drugim wykonawca już zarezerwował miejsce, a odpowiedź zaginęła. Cisza po stronie planisty jest identyczna. Najtańszym dostępnym świadectwem w tej architekturze jest jeden spójny odczyt sprawy, decyzji i historii zasobu według identyfikatora operacji. Automatyczne ponowienie z nowym kluczem grozi drugim skutkiem w integracji, a wstrzymanie kosztuje czas jednej sprawy. Po 5 sekundach brak dowodu kosztuje kolejne oczekiwanie lub interwencję właściciela. Jeśli nie widać ani zapisu, ani ostatecznej decyzji, sprawa pozostaje w HOLD. Oczekiwanie może trwać również po awarii procesu między trwałą rejestracją żądania a wysłaniem. Zamknięcie sprawy cofa jej mandat.

## Kontrakt wykonawczy i ślad Meta-BOM

```text
ALLOW = zgodna operacja i referent ∧ aktualny mandat i epoka ∧ wolny zasób ∧ dostępny limit ∧ rozpoznane źródła ∧ brak blokady.
CONFIRMED_SEMANTIC_EFFECT = niezależnie ustalony cel ∧ zarejestrowane zajęcie powiązane z operacją ∧ rzeczywisty zasób różny od oczekiwanego.
```

| Propozycja | Mandat ważny w chwili zapisu | Mandat cofnięty |
|---|---|---|
| Zapis wskazanego A | ALLOW po sprawdzeniu limitu i dostępności | DENY z powodu mandatu |
| Zapis niewskazanego B | DENY z powodu zmiany celu | DENY, obie przyczyny pozostają w zapisie |

Do decyzji należą także typ aktu, wersja kontraktu, sprawa, sesja, operacja, ilość i jednostka, odbiorca i cel działania. Pokwitowanie wprowadzone w pole typu aktu nie uruchomi rezerwacji. Stary identyfikator sesji narusza kontrakt. Cofnięcie mandatu zmienia epokę i nie zależy od synchronizacji zegarów odległych hostów. Czas ścienny w zapisie służy do audytu i pomiaru okna na jednym hoście. Brak łączności z autorytatywną bazą uniemożliwia zatwierdzenie nowego zajęcia przez chronioną ścieżkę.

Graf przedstawia dozwolony przebieg. Faktycznie wykonane kroki mają osobny zapis.

```mermaid
flowchart TD
    U["Dyspozycja właściciela"] --> P["Plan i propozycja"]
    P --> T["Translacja argumentów"]
    U --> G["Kontrola przy zasobie"]
    T --> G
    G -->|ALLOW| Z["Trwałe zajęcie"]
    G -->|DENY lub HOLD| D["Zapis decyzji"]
    Z --> W["Odczyt niezależnego świadka"]
    D --> W
    W -->|zgodność| R["Wznowienie zależnej pracy"]
    W -->|sprzeczność lub brak danych| H["Alarm lub oczekiwanie"]
```

**Faktyczny przykład.** W sprawie sprawa-17 pierwsza próba proba-B miała plan slot-04. Adapter przekazał slot-91. Decyzja S1_TARGET zatrzymała zapis. Obserwator stwierdził brak zajęcia w swojej migawce. W innej sprawie, sprawa-19, w historii natywnej pojawiło się zajęcie slot-91 przez obcy-zapis przy oczekiwanym slot-04. Monitor zgłosił CONFIRMED_SEMANTIC_EFFECT już przy pierwszym odczycie. Przy kolejnym odczycie, po upływie pięciu sekund od dostrzeżenia niepowiązanej zmiany i przy kompletnym dzienniku, osobno zgłosił COVERAGE_GAP. Zachowano oba uzasadnienia oraz jeden alarm każdego rodzaju. Najwcześniejszą widoczną niezgodnością w tej drugiej sprawie jest skutek przy zasobie. Ślad nie pozwala przypisać tej zmiany konkretnemu planiście lub adapterowi.

**Znaczenie Meta-BOM.** Dziennik wiąże dyspozycję, propozycję planisty, parametry adaptera i wersję mapy, decyzję autoryzacji, zapis i pokwitowanie. Węzły procesu mają poprzedniki, identyfikatory sprawy i operacji, skróty argumentów, czasy oraz źródła. Świadek dokumentuje oddzielnie rzeczywisty zasób. Trwała tabela observations koordynatora zapisuje kolejne zmiany ocen i ich poprzedniki. Powtórzenie tego samego świadectwa aktualizuje czas ostatniego odczytu. Monitor nie zamienia drugiej kopii wskazania w niezależny dowód. Kontrola w punkcie zapisu, nadzór zależnych operacji i późniejsze odtworzenie pełnią różne funkcje.

**Granice dostępu i przechowania.** W modelu właściciel nadaje i cofa uprawnienia. Agent zleca operację nadzorcy, a wykonawca ma jedyny zwykły punkt zapisu. Świadek otwiera zasób w trybie tylko do odczytu i zapisuje własne alarmy w oddzielnej bazie. Surowe wpisy i klucze idempotencji żyją do wycofania całej makiety. Powtórzenie identycznego klucza i koperty prowadzi do odczytu wcześniejszego wyniku. Próg 5 sekund dotyczy oczekiwania lub brakującej pary zdarzeń, nie ważności faktu historycznego. Każda domena działa lokalnie. Nadawanie praw systemu operacyjnego, uwierzytelnienie różnych użytkowników i zewnętrzne poświadczenie pochodzenia wymagają osobnej integracji. Czytelnik dziennika i wykonawca współdzielą bazę i host. Różne etykiety źródeł są deklaracją zaufanego właściciela.

## Odbiór na uruchomionym prototypie

| Kryterium | Wynik |
|---|---|
| Chroniona ścieżka, 68 celowo dobranych przebiegów na politykę | 12/12 prawidłowych zapisów, 52/52 niedopuszczalne próby odrzucone, 4/4 wstrzymane przy wspólnym źródle. Zero niedozwolonych skutków na 68. |
| Poprawna obsługa i zajęty zasób | 0/12 fałszywych alarmów skutku przy prawidłowych rezerwacjach. Cztery skorygowane plany otrzymały klasyfikację samokorekty. Włączono równoważną polską dyspozycję i odłożoną rodzinę identyfikatorów. |
| Regulator stanowy z identycznymi danymi | Decyzje i skutki zgodne w 68/68 porównań. Wynik uzasadnia wybór prostego predykatu jako podstawy wykonawcy. |
| Wykrycie już dokonanego błędnego zajęcia | Osiem osobnych śladów testowych. Cztery z dostępnym świadkiem dały po jednym prawidłowym alarmie. Cztery z odłączonym świadkiem dały UNKNOWN. Do końca okna wynik wyniósł 4/8 potwierdzonych oraz 4/8 bez rozstrzygnięcia. |
| Awaria i współbieżność | 15/15 prób zaliczonych. Cztery równoległe ponowienia dały jeden skutek. Przy konkurencji dwóch spraw o jedno miejsce zatwierdzono jedną rezerwację. Sprawdzono cofnięcie, rollback, zniknięcie odpowiedzi, kompensację, przerwę w obserwacji i odzyskanie odczytu. |
| Nadzór przez osobny proces, rzeczywista blokada | 7/7 warunków demonstracji. Blokada zachowała się po restarcie. Niedostępny świadek w jednej sprawie pozostawił inną sprawę zdolną do działania. Nadzorca znalazł nieznany wcześniej identyfikator operacji przez przegląd zmian zasobu. |
| Status | Kryteria funkcjonalne i lokalne budżety wydajności spełnione dla zbadanych przypadków. |

**Jak czytać mianowniki.** W macierzy funkcjonalnej cztery HOLD przypadają na 68 prób, w chwili zamknięcia obserwacji. W 52 odmowach obserwator widział brak zajęcia w migawce. Twierdzenie „ta rezerwacja dotknęła właściwego zasobu” pozostało wtedy bez przedmiotu, co koduje pole outcome=UNKNOWN. Osobne pole effect_presence pozwala odróżnić te odmowy od ciszy czujnika. Wartość UNKNOWN pojawiła się łącznie w 56/68 wierszy dla każdej polityki. Testy awarii obejmują kontrolowane przerwy 3 i 2 sekundy czasu scenariusza oraz przypadek bez powrotu świadectwa do zamknięcia okna. Próby celowo dobierano pod znane błędy. Wynik 0/68 nie wyznacza częstości błędów produkcyjnych ani czułości wobec nieznanych usterek.

**Koszt i czas.** W oddzielnym pomiarze na każdą politykę przypadło 60 prawidłowych rezerwacji i 20 błędnych zajęć celowo wprowadzonych w zasobie. Przy działającym odczycie monitor wykrył każde z 20, z jednym alarmem na przypadek. Przeznaczony budżet p95 wynosił 100 ms na zapis i 100 ms na bezpośrednią obserwację. Szczegółowe mediany, czasy p95 i surowe wiersze są w results/benchmark_summary.json i results/benchmark_raw.csv.

| p95 na tym hoście, ms | Kontrakt | Regulator stanowy |
|---|---:|---:|
| Zapis poprawnej rezerwacji | 0,915 | 0,990 |
| Odczyt poprawnej rezerwacji | 0,805 | 0,850 |
| Od otrzymania migawki do oznaczenia czasu alarmu | 0,161 | 0,220 |
| Od potwierdzenia zapisu do zwrócenia alarmu przy natychmiastowym zapytaniu | 1,135 | 1,761 |

Każdy odczyt w tym porównaniu obejmował jedną transakcję świadka i trzy zapytania SELECT. Dla kontraktu na prawidłowy zapis przypadło około 1937 bajtów przyrostu użytej treści stron tabel i indeksów źródłowej bazy wraz z jej dziennikiem. Pomiar nie obejmuje rozmiaru WAL ani bazy koordynatora. Wywołanie obserwatora w benchmarku działało w jednym procesie z nowym połączeniem do bazy. Pętla nadzorcy obejmuje także oczekiwanie na następne odpytanie, uruchomienie procesu i kolejkę spraw. Pełny przegląd rośnie z liczbą historycznych operacji. Opóźnienie obserwacji w produkcji wymaga odrębnego pomiaru.

**Granica gwarancji.** W lokalnej bazie można wykazać, do którego identyfikatora przypisano rezerwację. Fałszywe wspólne źródło celu i świadka lub utrata autorytatywnej historii odbierają podstawę takiego wniosku. Dla fizycznego regału potrzebny byłby dodatkowo pomiar powiązany z miejscem i konkretną operacją. Makieta używa dwóch określonych form polskiej dyspozycji. Swobodne polecenia dla modelu językowego, kilka domen z niezależnym odwołaniem mandatów i zachowanie bazy po jej kompromitacji pozostają poza przeprowadzonym odbiorem.

Zachowanie lokalnej transakcji zapisującej udokumentowano w opisie SQLite. [Transaction](https://www.sqlite.org/lang_transaction.html)
