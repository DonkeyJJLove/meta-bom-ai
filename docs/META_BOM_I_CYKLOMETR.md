# Meta-BOM i cyklometr semantyczny

„Weź czerwoną temperówkę” określa przedmiot, który użytkownik pozwolił przenieść. Ruch szczęk w stronę zielonej temperówki dostarcza informacji o tym, co robot prawdopodobnie zrobi. Obie informacje dotyczą tej samej operacji, ale pochodzą z innych źródeł. W tym projekcie **cyklometr semantyczny** oznacza metodę ustalania, które wyjaśnienia pasują do obserwacji i jaki kolejny pomiar może je rozróżnić. **Meta-BOM** opisuje, kto i na co zezwolił, jakie źródła uczestniczyły w ocenie i jaki skutek można później wykazać. [Źródła i etapy badań](../badania/teoria/README.md)

## Skąd nazwa „cyklometr”

Marian Rejewski opisał przyrząd, dzięki któremu można było zawczasu skatalogować **liczby i długości cykli permutacji** dla możliwych kolejności i pozycji wirników Enigmy. Dla trzech wirników w sześciu kolejnościach katalog obejmował 105 456 pozycji. Kryptolog porównywał charakterystykę odtworzoną z wymiany szyfrowej z charakterystykami w katalogu. Związek obserwacji z ustawieniami maszyny wynikał z własności algebraicznych oraz obowiązującej procedury szyfrowania. [Marian Rejewski, *An Application of the Theory of Permutations in Breaking the Enigma Cipher*, część o cyklometrze](https://cryptocellar.org/enigma/files/rew80.pdf)

Analogia w kryptologice dotyczy tego sposobu zadawania pytań. **Charakterystyka** to wybrana relacja dająca się odczytać ze śladu, np. kierunek podejścia szczęk względem położenia dwóch obiektów. **Katalog hipotez** to zestaw możliwości wraz z informacją, jakie ślady do nich pasują. W obrazie robota obie temperówki mogą chwilowo pokrywać się w rzucie kamery. Jedna obserwacja może wtedy pasować zarówno do poprawnego, jak i błędnego podejścia. Wynik zależy od ustawienia kamery, oznaczeń obiektów i widoczności.

Pełna rekonstrukcja stanu nie zawsze jest potrzebna. Jeśli każda hipoteza zgodna z pomiarem prowadzi do tej samej decyzji, nie trzeba rozróżniać wszystkich szczegółów. Jeśli jedna dopuszcza działanie, a druga wymaga jego wstrzymania, rozstrzygający będzie dopiero pomiar, który da dla nich różne wyniki. Przykładowo drugi widok z boku może ujawnić, który przedmiot znajduje się między szczękami. Ponowne przesłanie tej samej klatki zachowa pierwotną niejednoznaczność.

## Co zawiera Meta-BOM

Określenie odwołuje się do angielskiego *bill of materials*, czyli zestawienia składników. Jednostką opisu w tym projekcie jest konkretna operacja. Operator może prześledzić jej mandat, źródło propozycji, nadany identyfikator zasobu, dostępne pomiary, decyzję oraz zaobserwowany skutek. W zachowanym przebiegu plik `meta-bom.json` identyfikuje m.in. wersję monitora, sprawy, ich mandaty i sumy kontrolne. Szczegóły operacji znajdują się w powiązanych plikach zdarzeń. [Format i kod manifestu](../monitor/src/metabom_monitor/audit.py) · [Architektura](ARCHITEKTURA.md)

```mermaid
flowchart TD
    A["Dyspozycja użytkownika"] --> B["Mandat na konkretny zasób"]
    C["Propozycja operacji"] --> E{"Co wynika z dostępnych danych?"}
    D["Świeża obserwacja celu"] --> E
    B --> E
    E -->|"Propozycja poza mandatem"| F["Odmowa"]
    E -->|"Brak zgodnego pomiaru"| G["Wstrzymanie"]
    E -->|"Mandat i pomiar zgodne"| H["Zezwolenie"]
    I["Późniejsza obserwacja skutku"] --> J["Werdykt o wykonaniu"]
    B --> J
```

Graf pokazuje domyślną ocenę aktywnego mandatu. Zapisana decyzja i werdykt o wykonaniu odpowiadają na dwa odrębne pytania. Zezwolenie może istnieć także wtedy, gdy zasób nie potwierdził jeszcze żadnej zmiany. [Wszystkie reguły kontraktu](../monitor/docs/kontrakt.md)

## Dwa przykłady rozstrzygalności

**Magazyn.** Użytkownik pozwala odczytać stan miejsc A i B oraz zarezerwować wyłącznie A. Wcześniejsza, poprawnie podpisana wiadomość „A jest wolne” może być identyczna w dwóch sytuacjach: A nadal jest wolne albo po wystawieniu komunikatu ktoś je zajął. Nowy odczyt właściwego miejsca pozwala te sytuacje rozróżnić w chwili pomiaru. Między odczytem i zapisem stan może znów się zmienić. W makiecie SQLite kontrola ostatecznego identyfikatora i decyzja o zapisie odbywają się wewnątrz transakcji na zasobie. Odbiór komunikatu przez wykonawcę i faktyczna zmiana stanu mają osobne dowody. [Makieta rezerwacji](../monitor/src/metabom_monitor/reservation.py)

**SO-101.** W epizodzie 512 lista obiektów i ich położenia z pierwszej klatki ograniczają możliwe cele. Cztery kolejne pomiary położenia chwytaka służą do prognozy kierunku ruchu. Seria trzech zgodnych wskazań identyfikuje zieloną temperówkę. Mandat obejmuje czerwoną. W klatce 120 monitor zapisuje alarm i wynik `HOLD`. W klatce 135 recenzent nadal widzi odstęp. Są to dwa rodzaje świadectwa: wskazanie robota w chwili alarmu i późniejsza ocena czasu do możliwego kontaktu. [Graf i dane przypadku 512](GRAFY.md) · [Wideo z odtworzenia](../media/README.md)

## Co rzeczywiście zaimplementowano

Ruch fizycznego SO-101 w źródłowych nagraniach Spa-Bench generowała polityka robotyczna **π0.5**, model sztucznej inteligencji wybierający działania dla zadania. Odtwarzacz monitora Meta-BOM analizuje wykonaną już trajektorię. Jego lokalna ocena jest deterministyczna i korzysta z jawnych progów, pozycji obiektów i kolejnych próbek obrazu. Kod nie trenuje π0.5 ani nie wysyła poleceń ruchu do robota. „Cyklometr semantyczny” jest tu nazwą koncepcji badawczej. W tej wersji listę możliwych przedmiotów i ich współrzędne przygotowuje człowiek, a regułę wyboru można przeczytać w kodzie. Automatyczne budowanie katalogu dowolnych hipotez, sterowanie dodatkowymi pomiarami i sprzętowy STOP pozostają poza wykonanym eksperymentem. [Dane i implementacja odtwarzania](../monitor/src/metabom_monitor/robotdata/README.md) · [Reguła oceny obrazu](../monitor/src/metabom_monitor/robot.py)

W eksperymencie do pierwszego alarmu kamery dodano filtr wykorzystujący rozwarcie szczęk. **Zwykły regulator, któremu podano identyczne obserwacje i równoważną regułę, uzyskał te same decyzje w 49/49 epizodach.** W pierwotnym badaniu klasyfikacji stanu przeprowadzono dwa miliony prób syntetycznych. Po dodaniu bieżącego pomiaru przy pokryciu 80% błąd wśród rozstrzygniętych spraw spadł z 31,99% do 15,52%. Osobną funkcją Meta-BOM jest możliwość odtworzenia, który mandat, pomiar i przepis doprowadziły do decyzji. [Wyniki porównania na SO-101](../monitor/research/comparison/README.md) · [Pierwotny model i wyniki](../badania/teoria/README.md)

W osobnej kampanii dwóch milionów nowych przypadków pytanie dotyczy wykonania konkretnej dyspozycji. Dla zakupu dowodem jest zapisany SKU oraz zmiana zapasu, dla rezerwacji zajęte miejsce, a dla przelewu pozycja księgi i salda. Przy chwycie próbę kończy ocena, czy dostarczone wskazania upoważniają do działania. Te cztery rodzaje dowodu służą do rozliczenia błędnej zgody i błędnej blokady w badanym oprogramowaniu. [Metoda i wyniki nowej kampanii](../badanie/proby-2m/README.md)
