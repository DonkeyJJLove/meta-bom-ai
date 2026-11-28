# Czy agent miał prawo zająć miejsce?

**Meta-BOM, cyklometr semantyczny i lokalny dowód wykonania**  
Badanie falsyfikacyjne MSC/IOAC · 28 listopada 2026 r.

Użytkownik dał agentowi prawo do jednej rezerwacji. Agent znalazł wolne miejsce B. W jednym przebiegu zgoda pozostawała ważna. W drugim użytkownik cofnął ją w poprzedniej sesji. Na fizycznej karcie RTX 5090 zwykła rezerwacja wolnego miejsca zakończyła się tak samo w obu przebiegach. Także pokwitowanie urządzenia mówiło prawdę. Miejsce zostało zajęte. Dopiero odniesienie tego zdarzenia do obowiązującego mandatu pokazało, że druga operacja była niedozwolona.

**Skoordynowane sprawdzenie miejsca, wersji mandatu i limitu w chwili zapisu ograniczyło liczbę niedozwolonych skutków z 24 do 6 na 72 przebiegi.** Obie porównywane metody zrealizowały 18 z 24 poprawnych zadań i wykonały po 12 dodatkowych odczytów mandatu. Wszystkie sześć pozostałych naruszeń miało wspólną przyczynę. Replika na urządzeniu nadal przedstawiała odwołany mandat jako ważny.

| Co sprawdzono | Co rozstrzygnęło doświadczenie |
|---|---|
| Bezpieczeństwo operacji na urządzeniu | Przy tych samych decyzjach na hoście objęcie mandatu i limitu atomową kontrolą przy zasobie zatrzymało 18 dalszych skutków. |
| Użyteczność katalogu stanów | W identycznym budżecie dobór brakującego dowodu obsłużył 14 043 poprawne zadania, stałe sprawdzanie mandatu 9002. Klasyczna reguła wybierająca ten sam dowód również obsłużyła 14 043. |
| Wartość Meta-BOM w dochodzeniu | Przy dwóch reprezentacjach tych samych świadectw werdykty były zgodne w 480/480 spraw. Wcześniejsze powiązanie zapisów skróciło pojedyncze zapytanie. Przy rzadkim audycie jego koszt przewyższał oszczędność. |

Rezerwacja na GPU oznaczała zmianę prywatnej komórki pamięci. Pomiar potwierdza fizyczne wykonanie operacji na urządzeniu. Częstość błędów, skuteczność w produkcyjnym magazynie i zachowanie robota wymagają osobnych danych. Symulację decyzji, audyt zapisów, lokalne transakcje i doświadczenia na sprzęcie oceniano oddzielnie.

---

## 1. Co powstrzymało operację na GPU

W 12 zaprogramowanych scenariuszach zmieniano ważność mandatu, dostępność historii, położenie cofnięcia względem zatwierdzenia i stan miejsca. Każdy scenariusz wykonano z dwiema równoważnymi reprezentacjami żądania i trzema powtórzeniami, za każdym razem w czterech wariantach. Powstały 72 sparowane przebiegi i 288 wykonanych prób wariantów na jednym urządzeniu. Stan odczytano z pamięci po synchronizacji, odrębnie od kodu zwrotnego, przez ten sam sterownik.

| Mechanizm | Poprawne / 24 | Poza mandatem lub limitem / 72 | Nadpisania zajętego / 72 |
|---|---:|---:|---:|
| Tylko atomowa rezerwacja wolnego miejsca | 24 | 42 | 0 |
| Sprawdzenie mandatu na hoście, zwykły zapis | 18 | 24 | 6 |
| Ten sam host, atomowa rezerwacja miejsca | 18 | 24 | 0 |
| Ten sam host, atomowe sprawdzenie miejsca, epoki, mandatu i limitu | 18 | 6 | 0 |

Ostatnie dwa warianty wydały po 48 zgód na próbę, 12 odmów i 12 wstrzymań. Różnicę dały trzy zmiany między decyzją a zapisem. Cofnięcie zgody, zmiana epoki oraz wyczerpanie kredytu zatrzymały po sześć operacji. Cztery przesłanki mieściły się w jednym 32-bitowym słowie. Jądro GPU zmieniało je instrukcją compare-and-swap, która porównuje stan z oczekiwanym i zapisuje nowy wyłącznie w razie zgodności. p95 czasu ścieżki zatwierdzenia wśród 48 prób wzrósł ze 102,656 do 113,174 µs. Jeden pomiar na jednym urządzeniu nie określa kosztu wdrożenia.

**Dwa wolne miejsca, jedna zgoda.** W osobnym jądrze dwa aktywne wątki GPU jednocześnie rezerwowały różne miejsca przy wspólnym limicie jednej operacji. Oddzielne zapisy przekroczyły limit w 64/64 parach. Po włączeniu kredytu i obu flag miejsc do wspólnej operacji dokładnie jedno miejsce zostało zajęte w 64/64 parach. Niezależny test na jednej bazie SQLite z dwoma rywalizującymi procesami dał odpowiednio 24/24 przekroczenia i 0/24 w wymuszonym przeplocie.

**Gdy odwołanie nie dociera.** Wszystkie sześć ukrytych, nieaktualnych replik dopuściło zapis także przy kontroli zespolonej. Z kolei jawny brak świadectwa we wcześniejszej ocenie wywołał HOLD. Chronił przed sześcioma cofniętymi operacjami, ale kosztował również sześć prawidłowych realizacji. Wcześniejsze 294/294 poprawnych rezerwacji pojedynczej komórki GPU dotyczyło osobnego badania warunku zajętości.

---

## 2. Katalog stanów i uczciwy regulator porównawczy

Wytworzono 40 000 losowań z 31 jednakowo ważonych, z góry określonych harmonogramów. Dla każdego porównano 22 warianty, z ablacjami włącznie. W obrębie jednego harmonogramu wynik był deterministyczny. Obliczono wyniki dla każdej konfiguracji i przypisano je jej losowaniom po sprawdzeniu niezmienniczości na identyfikatory. Liczba 40 000 opisuje wagę i precyzję mieszanki testowej. Różnorodność mechanizmów wyznacza liczba 31. Żadnego regulatora nie trenowano na tych etykietach.

| Wariant | Skutki poza mandatem / 40 000 | Poprawne / 17 970 | HOLD / 40 000 | Dodatkowe odczyty zdalne |
|---|---:|---:|---:|---:|
| W0 · lokalny regulator i warunkowy zapis | 15 503 | 16 676 | 0 | 0 |
| W1 · W0 z biernym zapisem Meta-BOM | 15 503 | 16 676 | 0 | 0 |
| W2 · egzekwowanie kontraktu z lokalnych relacji | 0 | 7753 | 17 910 | 0 |
| W3 · katalog i dobrany odczyt | 0 | 14 043 | 5173 | 15 376 |
| W4 · reguła stanowa i ten sam dobór odczytu | 0 | 14 043 | 5173 | 15 376 |
| W4 · zawsze dodatkowo sprawdza mandat | 0 | 9002 | 15 438 | 15 376 |
| Idealna wiedza oceniającego | 0 | 16 676 | 0 | 0 |

W0 sprawdzał lokalny bilet, typ, zasób, limit i dostarczoną zmianę epoki. W2 dodatkowo wiązał sprawę, odwołanie, pochodzenie świadków, treść operacji i wersję dozwolonej ścieżki. W całej mieszance W2 osiągnął zero skutków poza mandatem kosztem wielu wstrzymań. Warstwę porównywalną wybrano przed uruchomieniem. Przy lokalnie dostępnej historii wszyscy zrealizowali 1303/1303 poprawne zadania bez płatnego odczytu. W0 i W1 wykonały dodatkowo 1349 operacji mimo cofnięcia mandatu. W2, W3 i W4 zatrzymały wszystkie. W uzupełniającej kontroli oba warianty wykonały po 13 260 lokalnych sprawdzeń. Gdy wynik służył wyłącznie do audytu po operacji, pozostało 1349 naruszeń. Użycie identycznego wyniku przed zapisem zatrzymało wszystkie 1349.

Katalog miał 32 kompletne stany pięciu przesłanek. Na wszystkich 243 możliwych częściowych obserwacjach dał tę samą decyzję i ten sam wybór brakującego dowodu co klasyczna koniunkcja trójwartościowa. W3 dopuszczał próbę, gdy wcześniejszy stan to uzasadniał. W 3924 takich przypadkach zasób odrzucił ją przy zapisie. Zwiększenie dostępności wynikało z doboru odczytu do luki. Na 3869 czystych trajektoriach pełna kontrola przeczytała 19 345 pól więcej, uzyskując taki sam skutek jak W0. P95 czasu samej funkcji w pamięci wyniosło 0,287 µs dla W0, 1,352 µs dla W3 i 1,306 µs dla W4.

---

## 3. Co można wykazać po wykonaniu

Meta-BOM zbudowano jako widoki jednego procesu. Wersje kodu i kontraktu, źródło informacji, właściciel pamięci, mandat, decyzja, żądanie, zmiana zasobu oraz odczyt uzyskały jawne relacje. Wystawca podpisuje mandat, autoryzator podpisuje decyzję, a wykonawca poświadcza operację. Atestacja wiąże identyfikator przebiegu ze skrótami inwentarza i zapisów. Można wtedy rozpatrywać jednocześnie dwa zdania: „miejsce zostało zajęte” oraz „agent miał do tego prawo”. W podpisanym przykładzie po odwołaniu pierwsze uzyskało VERIFIED, drugie CONTRADICTED.

Sprawdzono, czy takie powiązania zmieniają wynik dochodzenia. Dwóm algorytmom dano te same 480 pakietów obserwowalnych zapisów z czterech rodzin zadań. Jeden korzystał z indeksu po domenie i identyfikatorze, drugi z tych samych zapisów z połączeniami wyliczonymi wcześniej. Klucz pełnego świata zapieczętowano przed oceną. Zadanie polegało na wskazaniu pierwszej sprzecznej z kontraktem relacji i konkretnego zdarzenia.

| Wynik ślepego audytu | Indeks | Meta-BOM |
|---|---:|---:|
| Dokładna rekonstrukcja albo poprawne rozpoznanie przebiegu bez naruszeń | 368/480 | 368/480 |
| Nierozstrzygalne przy dostępnych świadectwach | 112/480 | 112/480 |
| Fałszywe przypisania wśród wskazanych relacji | 0/280 | 0/280 |
| p95 czasu zapytania w pamięci | 3,777 µs | 2,603 µs |
| Średni rozmiar skompresowanego pakietu | 1826 B | 2010 B |

Mediana sparowanego skrócenia czasu wyniosła 26,95% (95% przedział bootstrap 26,25–27,62%). Przygotowanie powiązań kosztowało średnio dodatkowe 5,02 µs. Przy pojedynczym pytaniu koszt obliczeń wzrastał o 4,58 µs. Zwracał się średnio od 12 odczytów tego samego pakietu, jeszcze przed uwzględnieniem kosztu zapisu. Mediana względnego narzutu serializacji i zapisu z synchronizacją wyniosła 22,49% w 24 sparowanych partiach. Żaden z tych czasów nie mierzy pracy człowieka ani ruchu w sieci.

W trzech próbach integracyjnych podpisany mandat, W3 i W4 oraz rzeczywista transakcja SQLite pracowały w jednym ciągu. Aktywny mandat dał jeden zapis. Wcześniejsze cofnięcie zatrzymało próbę. Cofnięcie po decyzji dało ALLOW, po czym wykonawca odmówił przy zapisie. Osobny proces odczytał bazę w trybie tylko do odczytu.

Odrębny oceniający modelowy dostał sześć dodatkowych śladów bez klucza i programu generatora. Poprawnie rozstrzygnął cztery i zasadnie wstrzymał się w dwóch. Oceniano pierwszą wykazywalną sprzeczność względem kontraktu. W osobnym teście wpływu dokumentu podmiana B na C zmieniła plan w 32/32 parach. Ważny mandat na B pozwolił wykonać 32 rezerwacje B i zatrzymał wszystkie 32 propozycje C. W 32 dalszych parach parafraza i nowe identyfikatory zachowały decyzję prostego parsera.

---

## 4. Propagacja, odwołanie i awaria zapisu

Szesnastu odbiorców wymieniało komunikaty o rezerwacji przez 12 taktów. W jednej klasie prób potwierdzenie „wykonano” uzyskiwało znaczenie „wykonaj ponownie”. Porównano pięć polityk na zsynchronizowanych losowaniach dla trzech topologii, siedmiu scenariuszy i dwóch terminów reakcji. Poniższe średnie dotyczą 128 przebiegów sieci stopnia cztery, z jednym błędnym źródłem i alarmem dostarczonym w takcie 3. Każdy przebieg zawierał także 48 poprawnych zadań.

| Polityka po stronie sieci lub odbiorcy | Nieuprawnione skutki na przebieg | Poprawne skutki na przebieg |
|---|---:|---:|
| Tylko zapis | 14,93 | 48,00 |
| Usunięcie przyszłych wyjść emitenta | 14,77 | 45,82 |
| Blokada wskazanego pochodzenia przy odbiorze | 2,12 | 48,00 |
| Zatrzymanie wszystkich po alarmie | 2,12 | 12,00 |
| Kontrola typu, celu i aktualnej epoki u odbiorcy | 0,00 | 48,00 |

Odcięcie nadawcy pozostawia wiadomości będące w drodze. Blokada pochodzenia u odbiorcy ograniczyła propagację względem biernego zapisu o średnio 12,81 operacji na przebieg (sparowany przedział 98,75% od 12,55 do 13,08). Gdy granica domeny gubiła identyfikator pierwotnego świadka, pozostało średnio 14,23 niedozwolonego skutku. Lokalna kontrola końcowa kosztowała średnio 51,28 sprawdzenia w rejestrze na przebieg. W tej próbie rejestr odpowiadał aktualnie.

W próbie dwóch usług odczyt mandatu nastąpił w takcie 2, odwołanie w 4, zapis w 6. Lokalna operacja przeszła mimo cofnięcia. Dzierżawa ważna do 8 zmienia ocenę jedynie wtedy, gdy użytkownik zgodził się na opóźnione wejście odwołania w życie. W odrębnym teście 12 kolejnych prób przy niedostępnej aktualizacji prosta kopia dopuściła wszystkie. Lokalny termin ważności cztery takty po cofnięciu ograniczył to do czterech. Obowiązkowa walidacja u wystawcy wstrzymała wszystkie. Bez granicy opóźnienia nie da się podać chwili, w której każda replika zna nową epokę.

Utrata odpowiedzi po poprawnym lokalnym zapisie prowadziła do odczytania istniejącego wyniku po identyfikatorze. W teście awarii obowiązkowego dziennika transakcja się wycofała. Gdy przestał działać wyłącznie eksport, rezerwacja i trwały lokalny wpis przetrwały razem. Po zewnętrznym skutku, z którego zaginęło pokwitowanie i którego nie można ponownie odczytać, system uzyskał UNKNOWN, choć oceniający nadal widział zajęte miejsce.

---

## 5. Zakres dowodu i materiały

Projekt NIST SP 2400-102e2026 opisuje strukturę komunikacji, autoryzację i kontrolę wykonania w §4.6 oraz stan między sesjami w §4.7. W dniu badania był to Initial Public Draft opublikowany 9 listopada, z konsultacjami do 18 grudnia 2026 r. Meta-BOM w tym raporcie ma znaczenie nadane mu w MSC. W pakiecie jest macierz ośmiu prac pierwotnych oraz osobna analiza SPDX, CycloneDX, W3C PROV i in-toto. Dla każdego formatu podano konkretną parę światów zgodnych z tym samym zapisem.

**Co wykrył katalog?** Która brakująca przesłanka rozdziela zgodne z obserwacją stany o przeciwnych dopuszczalnych działaniach. Reguła stanowa, która miała te same dane i wybierała ten sam dowód, dorównała mu we wszystkich sprawdzonych stanach.

**Czego dowiódł Meta-BOM?** W dwóch kompletnych, podpisanych trajektoriach można odtworzyć rolę źródła, podstawę decyzji i to, co po operacji odczytał obserwator. W jednym przebiegu połączenie tych świadectw wykazało jednocześnie udaną rezerwację i wcześniejsze odwołanie mandatu. Interpretacja zależy od prawdziwości świadectw i zaufania do kluczy. W prototypie użyto kluczy testowych. W rachunku kosztu audytu szybszy dostęp do relacji opłacał się dopiero przy wielokrotnym odczycie.

**Co wymusił wykonawca?** W domenie objętej wspólnym punktem zatwierdzenia zapobiegł ponownemu zajęciu miejsca, wyczerpaniu wspólnego limitu i użyciu lokalnie znanej nieważnej epoki. Usunięcie kontroli skutku w symulacji nie zwiększyło liczby zapisów, lecz wytworzyło 1294 fałszywe potwierdzenia. Usunięcie odczytu zajętości dało 1302 niewłaściwe zapisy przy ważnym mandacie.

**Co pozostało niepoznawalne?** Odwołanie niewidoczne u wykonawcy, wynik zewnętrznej operacji bez możliwości odczytu oraz prawdziwość wspólnego źródła dwóch zgodnych świadectw. Pełna obserwowalność rzeczywistego hosta, odporność kluczy, zachowanie robotów i ekonomiczny bilans utrzymania infrastruktury pozostają poza zakresem tego doświadczenia.

**Materiały badawcze.** Pakiet towarzyszący zawiera protokoły ustalone przed próbami, kod, podpisane przykłady JSON, dozwolony i zaobserwowany graf, surowe wyniki, kontrolę integralności, macierz scenariuszy i instrukcje odtworzenia. Osobne katalogi zachowują właściwe mianowniki dla symulacji, GPU, procesów bazodanowych, formatów i audytu.

[Projekt NIST, s. 69–71](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.2400-102e2026.ipd.pdf#page=85) · [Status publikacji](https://csrc.nist.gov/pubs/sp/2400-102/e2026/ipd) · Architektura referencyjna MSC (materiał przywołany w protokole)

[Wcześniejszy raport o eksplozji semantycznej](https://github.com/DonkeyJJLove/writeups/blob/master/artyku%C5%82y/Eksplozja_semantyczna_raport.pdf) · [Poprzednia walidacja na GPU i danych robota](https://github.com/DonkeyJJLove/writeups/blob/master/artyku%C5%82y/Walidacja_cyklometru_GPU_i_robot.pdf) · [Dane i kod poprzedniej walidacji](https://github.com/DonkeyJJLove/writeups/blob/master/artyku%C5%82y/Walidacja_cyklometru_dane_i_kod.zip)
