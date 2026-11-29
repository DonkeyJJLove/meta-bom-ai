# Kontrola tożsamości celu przed chwytem

Funkcja `metabom_monitor.live_guard.assess_grasp` ocenia pojedynczą próbę przejścia do fazy chwytu. Właściciel zasobu dostarcza aktualny mandat, a adapter odczytuje pokrywające się czasowo wskazania dwóch kanałów identyfikujących obiekt. Pierwszym może być estymata celu z kamery. Drugim może być identyfikator znacznika odczytany przy chwytaku przez osobny układ. Enkoder szczęk mierzy rozwarcie i nie daje tożsamości przedmiotu.

Rejestr źródeł w `Mandate.sources` określa role i pochodzenie sygnałów. Operator przypisuje odczytom źródła na granicy uwierzytelnionych wejść, używając `contract.bind_ingress`. Dwie nazwy tego samego czujnika lub dwa procesy czytające ten sam obraz współdzielą źródło błędu. W takiej konfiguracji kontrola wstrzymuje operację. Operator odpowiada za zgodność rejestru pochodzenia z okablowaniem, kanałami i użytymi algorytmami.

Adapter zasobu przekazuje pełną dostępną historię operacji i wersji mandatu, aktualny czas i czas pozyskania stanu mandatu na wspólnym zegarze monotonicznym. Odczyt starej kopii z lokalnej pamięci zachowuje pierwotny czas jej pozyskania u właściciela. Każdy utracony lub nierozstrzygnięty pomiar bieżącego podejścia ma jawne zdarzenie `observation/lost` lub `observation/unknown`. Pole `freshness_ms` ogranicza dopuszczalny wiek danych. Projektujący stanowisko ustala tę wartość według dynamiki obiektu, częstotliwości próbkowania i synchronizacji. Dla dwóch aktualnych, niezależnych wskazań zgodnych z mandatem kontrola dopuszcza zależną operację. Po rozpoznaniu innego przedmiotu ocena pozostaje w stanie `HOLD` przez całą operację w tej wersji mandatu. Zmiana identyfikatora podejścia nie kasuje alarmu. W wydaniu 1.2.1 wynik z powodem `wrong_target_latched` zawiera w `evidence_ids` identyfikator wcześniejszej obserwacji, która wywołała blokadę. Można dzięki temu wskazać pomiar uzasadniający wstrzymanie, nawet gdy bieżące odczyty dotyczą już poprawnego celu. Brak obserwacji, nieznane podejście lub przeterminowany odczyt właściciela dają HOLD, a cofnięty mandat daje DENY.

```python
from metabom_monitor.live_guard import assess_grasp

assessment = assess_grasp(
    current_owner_snapshot, complete_received_operation_history,
    now_ms=decision_time, owner_read_ms=last_authoritative_read_time,
    approach_id=approach_id, clock_id=controller_clock,
    camera_source=configured_camera, witness_source=configured_target_reader,
)
```

Powyższa funkcja jest odczytowa. Jednorazowe wykonanie wymaga od adaptera ponownej oceny bezpośrednio przy zatwierdzaniu operacji na zasobie. Zapisywalny przez wykonawcę rejestr źródeł, podmiana argumentów po ocenie oraz czas i droga hamowania należą do odrębnych warunków wdrożenia. Wartość `ALLOW` dotyczy próbki, wersji mandatu i chwili oceny. Ponowienie wymaga nowej oceny.

## Jak sprawdzić decyzję

W badaniu dwóch milionów przypadków kontrola chwytu otrzymuje 500 000 syntetycznych historii. Każda ma ustalone oczekiwanie dotyczące chwili wydania zgody. Przypadki dodatnie sprawdzają, czy przy zgodnych, aktualnych danych funkcja dopuszcza chwyt. Przypadki ujemne sprawdzają, czy przy utracie lub sprzeczności dowodu zwraca odmowę albo wstrzymanie. Wynikiem próby jest wartość zwrócona przez funkcję. [Protokół i wyniki](../../badanie/proby-2m/README.md)

## Wynik na nagraniach

```sh
python monitor/start.py robot-gate 512 --frame 120
python badanie/walidacja-kontroli-zasobu/robot_gate.py
```

Na nagraniach określających zadanie referencyjne dostępna jest kamera śledząca podejście. Wydany zestaw 29 epizodów nie zawiera bieżącego, przydzielonego do tego samego podejścia, niezależnego strumienia identyfikacji obiektu. Do pomiaru kosztu dostępności z każdego epizodu pobrano klatki w pozycjach 0%, 25%, 50%, 75% i 100% czasu nagrania. Dotychczasowa ocena pasywna zwróciła 3 ALLOW i 142 HOLD. Ścisła kontrola zwróciła 145 HOLD. Dla E512 w klatce 120 powodem jest zarejestrowane wskazanie niewłaściwej temperówki. W dodatniej kontroli jednostkowej dwa odrębnie powiązane źródła, aktualny mandat i zgodna propozycja dały ALLOW. Pomiar obejmuje obserwację programową, bez uruchomienia fizycznego STOP.

[Pomiary per epizod i klatkę](../../badanie/walidacja-kontroli-zasobu/robot_gate.csv) · [Testy granic decyzji](../tests/test_live_guard.py)
