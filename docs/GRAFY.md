# Dwa przebiegi operacji pod kontrolą Meta-BOM

W odtwarzaczu SO-101 można obserwować błędny wybór podczas ruchu. W przykładzie magazynowym można dodatkowo odmówić zapisu bezpośrednio na zasobie. W obu przypadkach dokumentacja odróżnia to, co dyspozycja dopuszcza, od tego, co później rzeczywiście zaobserwowano. [Graf od dyspozycji do werdyktu](META_BOM_I_CYKLOMETR.md)

![Przebieg obserwacji SO-101 od wskazania obiektu do oceny kontaktu](cyklometr.svg)

[Diagram SVG do pobrania](cyklometr.svg) · [Architektura w SVG](architektura.svg)

W kampanii dwóch milionów prób ścieżkę transakcyjną rozlicza się według działania faktycznie utrwalonego w bazie, a zgodę przed chwytem według zwróconej decyzji programowej. [Wyniki i kryteria dla obu ścieżek](../badanie/proby-2m/README.md)

## 1. Epizod 512 — kiedy pojawia się alarm

```mermaid
flowchart TD
    A["Dyspozycja: czerwona temperówka"] --> D{"Porównanie w klatce 120"}
    B["114, 117, 120: trzy wskazania zielonej"] --> D
    D -->|"Inny przedmiot"| E["4,00 s: pierwszy alarm, HOLD"]
    C["Późniejszy przegląd nagrania"] --> F["4,50 s: szczęki nadal oddzielone od przedmiotu"]
    C --> G["10,30 s: widoczny skutek kontaktu"]
    E --> H["Potwierdzone co najmniej 0,50 s wyprzedzenia"]
    F --> H
    F --> I["Pierwszy dotyk między dwiema obserwacjami"]
    G --> I
```

Kamera rejestrowała 30 klatek na sekundę. Klatka 120 jest trzecią w serii zgodnych wskazań przy ocenie co trzy klatki. `HOLD` oznacza zalecenie wstrzymania. Nagranie biegnie dalej, ponieważ na stanowisku nie wykonano w tym momencie STOP sterowanego przez Meta-BOM. Pierwszą widoczną oznakę kontaktu zakodowano w klatce 309 (10,30 s). Część ruchu jest przesłonięta, więc ta liczba wyznacza górną granicę czasu pierwszego kontaktu. [Karta rzeczywistych klatek](../monitor/src/metabom_monitor/robotdata/episode_512.jpg) · [Film](../media/meta-bom-so101.mp4) · [Walidacja pozostałych epizodów](WALIDACJA.md)

## 2. Rezerwacja — co podlega kontroli tuż przy zapisie

W poniższym przykładzie użytkownik może odczytać dwa miejsca, a zarezerwować jedno. Przyjmujemy aktywny mandat i wolne miejsce A. Wykonawca rejestruje próbę, a baza sprawdza tożsamość miejsca w tej samej transakcji, w której ma dojść do zmiany.

```mermaid
flowchart TD
    A["Operator: odczyt A i B, rezerwacja A"] --> C{"Kontrola w transakcji SQLite"}
    B["Identyfikator miejsca przekazany do zapisu"] --> C
    C -->|"Dozwolone A"| D["ALLOW: zapis rezerwacji A"]
    C -->|"Niedozwolone B"| E["DENY: odmowa zapisu"]
    D --> F["Obserwator odczytuje historię zasobu"]
    E --> F
    F -->|"W historii rezerwacja A"| G["VERIFIED: oczekiwany skutek potwierdzony"]
    F -->|"Brak rezerwacji"| H["UNKNOWN: brak potwierdzenia skutku"]
    J["Odczyt starej bazy z istniejącym błędnym wpisem B"] --> I["CONTRADICTED: skutek na innym zasobie"]
```

`ALLOW` i `DENY` opisują decyzję o zapisie. `UNKNOWN` dotyczy oczekiwanego skutku. Przykładowo po próbie rezerwacji B operator widzi odmowę i brak wpisu rezerwacji, natomiast dowód wykonania oczekiwanej rezerwacji A pozostaje nieobecny. Odrębna gałąź pokazuje historyczny błędny wpis B, który obserwator odczytuje po migracji. W aktualnej bazie reguła przy zapisie chroni miejsce również podczas niedostępności obserwatora. Obserwator używa innego procesu, ale czyta historię na tym samym hoście. [Instrukcja powtórzenia przykładu](../monitor/README.md) · [Kod wykonawcy i obserwatora](../monitor/src/metabom_monitor/reservation.py)
