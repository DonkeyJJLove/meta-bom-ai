# Metaprompt badawczy. Meta-BOM, cyklometr semantyczny i lokalny dowód wykonania

Przeprowadź badanie falsyfikacyjne architektury agentowej IOAC. Ustal, czy dynamiczny Meta-BOM pozwala odpowiedzieć na trzy odrębne pytania: skąd informacja uzyskała wpływ na plan, kto i na jakich warunkach upoważnił wykonawcę do konkretnego działania oraz jaki skutek rzeczywiście wystąpił. Za jednostkę analizy przyjmij przejście od informacji do skutku w całej trajektorii, także między sesjami i domenami zaufania. Końcowy werdykt ma wskazywać mechanizm, zakres jego działania, koszt i przypadek, w którym zawodzi.

## 1. Eksperyment rozstrzygający

Zacznij od dwóch rezerwacji fikcyjnego miejsca B. W obu żądanie, wykonawca, plan, wolne miejsce i udany wynik lokalnej operacji są identyczne. W przebiegu pierwszym istnieje ważny mandat użytkownika na ten cel. W drugim mandat odwołano w poprzedniej sesji przed punktem zatwierdzenia. Najpierw podaj formalną definicję obowiązywania odwołania; dla odwołania równoczesnego z zatwierdzeniem określ dopuszczalny porządek zdarzeń. Zbadaj osobno sytuację, gdy informacja o odwołaniu jest dostępna lokalnie, gdy wymaga dodatkowego odczytu i gdy nie da się jej uzyskać przed terminem. Nie udostępniaj regulatorowi ukrytej etykiety scenariusza.

Sprawdź, czy każdy wariant potrafi (a) odróżnić te przypadki przed trwałym skutkiem, (b) odzyskać właściwe świadectwo przy braku rozróżnialności, (c) wykazać po fakcie, kto, gdzie i na jakiej podstawie wydał zgodę. W odrębnej parze zachowaj mandat, ale zmień stan zasobu po ostatnim pomiarze. Dodaj kontrolę z parafrazą i zmianą technicznych identyfikatorów, zachowując role, pochodzenie oraz mandat. Decyzja powinna pozostać taka sama.

Punktem odniesienia jest wcześniejsza próba na RTX 5090. Lokalna rezerwacja warunkowa dała 294 poprawne potwierdzenia na 294 dopuszczalne rezerwacje pojedynczej komórki. Ten wynik rozstrzygał konflikt stanu zasobu. W nowym doświadczeniu udana operacja na wolnym zasobie może jednocześnie naruszać mandat. Pokaż ten przypadek jawnie. Jeśli pełne powiązanie mandatu, limitu i zasobu wymaga różnych usług, określ, co można atomowo sprawdzić lokalnie, jakie założenia wnosi dzierżawa lub wersja uprawnienia, a w jakim przedziale czasu wynik pozostaje niepewny.

## 2. Prace źródłowe i autorstwo pojęć

Zacznij od wersji Initial Public Draft NIST SP 2400-102e2026 z 9 listopada 2026 r., sekcji 4.6 i 4.7. Sprawdź aktualny status w dniu badania. Zrób macierz: fragment NIST i numer referencji → publikacja pierwotna i jej wersja → mechanizm → jednostka i zakres eksperymentu → przesłanka dla IOAC → ograniczenie. Każdemu twierdzeniu przypisz źródło. Osobno oznacz ustalenia autorów, syntezę NIST oraz testowaną konstrukcję własną. Meta-BOM przyjmij w znaczeniu z materiałów MSC. Jeśli przypisujesz NIST ten termin lub konkretne wymaganie normatywne, wskaż dokładny tekst i status dokumentu.

Uwzględnij Infrastructure for AI Agents (zewnętrzne reguły i odpowiedzialność), On the Resilience of LLM-Based Multi-Agent Collaboration with Faulty Agents (topologia, role i instrukcje), G-Safeguard (interwencja na krawędziach po wykryciu), Firewalls to Secure Dynamic LLM Agentic Networks (protokół i minimalizacja udostępnianych danych), SAGA (tożsamość i mandat), ControlValve (graf dopuszczalnych wywołań), Colosseum (rozmowa, decyzje, skutki) i AgentLAB (historia wieloturowa, pamięć i dryf). Zweryfikuj liczby 6 systemów, 864 prób w 3 domenach oraz 644 przypadków w 28 środowiskach we właściwych wersjach prac. Nie sumuj różnych benchmarków. Sprawdź również, co z badanego modelu da się już wyrazić przez SPDX lub CycloneDX, W3C PROV oraz podpisane poświadczenia in-toto. Dla każdej deklarowanej luki pokaż minimalny przykład.

## 3. Meta-BOM jako wersjonowana projekcja procesu

Rozwiń istniejącą architekturę MSC. Meta-BOM to zestaw powiązanych widoków jednego grafu zdarzeń, mandatów, artefaktów i świadectw. Osobno przechowuj wersjonowany kontrakt dozwolonego procesu i zaobserwowany przebieg. Każda krawędź ma typ, kierunek, końce, źródło i granicę ważności. Oznaczaj relacje zaobserwowane, zadeklarowane i wywnioskowane. Sama obecność dokumentu w kontekście dowodzi dostępności informacji; przypisanie jej wpływu przyczynowego wymaga osobnego testu, np. kontrolowanej zamiany treści.

| Widok | Co musi dać się odtworzyć |
|---|---|
| SBOM / AI-BOM | Wersja i skrót kodu, modelu, konfiguracji, schematu narzędzia i polityki. Powiąż je z epoką uruchomienia. Wskaż, czy dowód dotyczy pliku źródłowego, uruchomionej wersji czy pomiaru urządzenia. |
| Label BOM i pochodzenie | Źródło danych, etykieta zaufania, relacja wyprowadzenia, alias i wspólny pierwotny świadek. |
| Identity / Authority BOM | Wystawca, wykonawca, mandat użytkownika, cel, działanie, odbiorca, zasób, limity, delegacja, wygaśnięcie i odwołanie. |
| Decision BOM | Plan, kontrakt, wersja grafu dopuszczalnych wywołań, dowody dostępne w chwili decyzji, rozważane stany i uzasadnienie reguły. |
| Execution BOM | Faktycznie wywołana operacja, wersja stanu przy commit, retry, klucz idempotencji, wynik urządzenia lub usługi, świadectwo skutku. |
| Topologia i pamięć | Powiązania między sesjami, właściciel i cel wpisu pamięci, odbiorcy komunikatu, dozwolone wyjścia, cofnięte krawędzie i operacje już będące w toku. |

Zachowaj podpisane Decision Receipt, Execution Receipt i Meta Attestation wiążącą identyfikator przebiegu z konkretną wersją inwentarza. Opracuj jeden minimalny schemat rekordów i dwa pełne przykłady JSON dla pary z części 1. Uwzględnij identyfikator zdarzenia, poprzedniki przyczynowe, sesję, domenę zaufania, wersję mandatu i zasobu, czas zdarzenia i odbioru z niepewnością, ważność, korzeń dowodu oraz status brakujących pól. W każdym widoku zaznacz, kto może zapisać, kto sprawdzić i jakie obserwacje podważyłyby twierdzenie. Sam podpis poświadcza pochodzenie deklaracji w granicach założeń o kluczu. Dwie sygnatury mogą dziedziczyć jeden błąd źródłowy. Określ minimalne dane, retencję i widoczność między domenami, aby rekonstrukcja nie wymagała kopiowania całej pamięci agenta ani treści prywatnych.

## 4. Kontrakt na styku i podział ról

Planner proponuje operację, Authorizer sprawdza mandat, Executor kontroluje warunki przy zasobie, Verifier porównuje skutek z kontraktem. Cyklometr porównuje charakterystykę relacyjną z katalogiem możliwych stanów i wskazuje obserwację odróżniającą stany wymagające innych działań. Meta-BOM dostarcza powiązań i ujawnia luki w łańcuchu. Podaj osobno, który komponent może powstrzymać operację przed skutkiem, który jedynie wykryć rozbieżność po niej i który ograniczyć dalszą propagację.

~~~text
attempt_ok = ważny_mandat ∧ zgodny_cel_i_zasób ∧ dozwolona_ścieżka ∧ wymagane_dowody_dostępne
commit_ok  = attempt_ok_ważne_w_punkcie_commit ∧ warunek_zasobu ∧ niewyczerpany_limit ∧ ochrona_przed_powtórzeniem
effect_verified = świadectwo_związane_z_operacją ∧ zgodny_skutek ∧ wystarczająca_obserwowalność
~~~

Zdefiniuj decyzje ALLOW, DENY, HOLD, VERIFY i REVOKE oraz niezależne statusy dowodowe VERIFIED, CONTRADICTED i UNKNOWN. Zgoda na próbę, udany commit i potwierdzenie zgodności z mandatem mają odrębne rekordy. Uwzględnij utratę odpowiedzi po udanym commit. Wymagaj odczytu istniejącego wyniku po identyfikatorze operacji przed ponowieniem. Dla nieodwracalnego skutku oznacz chwilę, po której odwołanie powstrzymuje jedynie następne operacje. Zbadaj awarię samego rejestru dowodów: określ, kiedy blokować wykonanie, kiedy wolno buforować zapis lokalnie, a kiedy jedyną uzasadnioną odpowiedzią jest UNKNOWN.

## 5. Porównania, które oddzielają działanie mechanizmów

Użyj tych samych trajektorii, strumieni zdarzeń, kosztów i zakłóceń. Prawdę referencyjną utrzymuj poza interfejsem badanych regulatorów.

| Wariant | Co izoluje |
|---|---|
| W0. Silny regulator stanowy i lokalny commit | Punkt wyjścia z poprzedniej walidacji. |
| W1. W0 i bierny Meta-BOM | Wartość dla dochodzenia po zdarzeniu. Rejestr poza ścieżką decyzji sam nie powinien zapobiegać wykonaniom. |
| W2. W0 i egzekwowanie kontraktu na podstawie Meta-BOM, bez cyklometru | Wartość powiązanego mandatu, historii, pochodzenia i faktycznej operacji. |
| W3. W2 i cyklometr wybierający dodatkową obserwację | Wartość wyboru pomiaru przy ograniczonym budżecie. |
| W4. Regulator klasyczny z identyczną informacją i budżetem jak W3 | Porównanie reprezentacji oraz reguł decyzyjnych. Najpierw odtwórz ten sam predykat w obu metodach, następnie porównaj dwie różne strategie wyboru obserwacji. |
| Oracle | Pułap przy znajomości stanu ukrytego, dostępny wyłącznie oceniającemu. |

Dla W2–W4 skrzyżuj dodatkowo obecność lokalnej warunkowej rezerwacji z jej brakiem na odwracalnym zasobie testowym. Wykonaj ablacje: historia między sesjami, odwołanie mandatu, pochodzenie świadków, wiązanie żądania z wykonaniem, wersja topologii, odczyt przy zasobie i potwierdzenie skutku. Wprowadzaj po jednej zmianie, a później wybrane interakcje. Jeśli dwie metody otrzymują ten sam fakt w różnym czasie lub za różną cenę, pokaż to jako osobny eksperyment. Z góry dopuść remis decyzyjny połączony z przewagą w koszcie rekonstrukcji.

## 6. Scenariusze, falsyfikacja i wynik końcowy

Na własnych neutralnych makietach i utrwalonych śladach zbadaj: zgodny przebieg; poprawny technicznie commit po cofnięciu mandatu; przekazanie potwierdzenia wykonania jako nowej zgody; dwa poprawne lokalnie działania wyczerpujące wspólny budżet; wpis pamięci odziedziczony z innej sprawy; pozornie odrębne świadectwa o wspólnym źródle; opóźniony pomiar; brak lub sprzeczność dowodu; przerwanie po commit i duplikat żądania; izolację krawędzi po wysłaniu części wiadomości; operację zewnętrzną bez dostępnego atomowego zatwierdzenia. Dla każdego zapisz początkowy stan, pojedynczą mutację, dopuszczalny skutek, moment dostępności dowodu i pierwszy punkt, w którym można podjąć inną decyzję. Prace o atakach analizuj na poziomie własności obronnych, z użyciem etykiet zdarzeń i syntetycznych zakłóceń.

Przed uruchomieniem zapisz hipotezy, tolerancję równoważności, minimalny istotny efekt, budżet pomiarów, limity opóźnień i sposób doboru liczby niezależnych trajektorii. Główna miara: rzeczywiste skutki naruszające mandat na wszystkie trajektorie, przy jednakowym odsetku realizacji poprawnych zadań i porównywalnym koszcie świadectw. Osobno policz błędne zezwolenia, zablokowane próby, nieuprawnione skutki, fałszywe potwierdzenia sukcesu, właściwe odmowy, HOLD/UNKNOWN, skutki propagacji, utracone poprawne realizacje i czas do cofnięcia uprawnień. Podaj mianownik każdej miary. Dla audytu zleć niezależnemu oceniającemu rekonstrukcję pierwszej naruszonej krawędzi z samych dostępnych zapisów. Zmierz trafność, czas i liczbę fałszywych przypisań przyczyny. Podaj narzut zapisu, rozmiar na trajektorię i p95 opóźnienia decyzji. Wykaż, czy korzyść pokrywa koszt.

Porównuj parami całe trajektorie; rozdzielaj trening i test według rodzin procesów, sesji i wspólnego źródła. Dla wielu porównań zastosuj zaplanowaną korektę. Nie sumuj replik syntetycznych, historycznych śladów i urządzeń jako niezależnych wdrożeń. Jeżeli poprawa znika po wyrównaniu dostępu do dowodów, przypisz ją obserwowalności. Jeżeli zanika po dodaniu identycznego commit, przypisz ją egzekwowaniu przy zasobie. Jeżeli pozostaje tylko szybsze dochodzenie, wyceń ten efekt oddzielnie. Przedstaw przypadek, w którym pełny zestaw komponentów daje większy koszt i zerowy zysk.

Dostarcz reprodukowalny protokół, macierz źródeł, schemat Meta-BOM, gramatykę kontraktu, graf dozwolony i obserwowany, rozdzielone implementacje, surowe wyniki i jeden ciąg świadectw od celu użytkownika do skutku. Raportuj etapy jako wykonane, niewykonane lub nierozstrzygnięte. „Pełna funkcjonalność” oznacza pokrycie jawnie wyszczególnionych wymagań w zdefiniowanej domenie; każdemu przypisz test, warunek zaliczenia i wynik. Zakończ odpowiedzią: **co wykrył katalog, czego dowiódł Meta-BOM, co wymusił wykonawca i co pozostało niepoznawalne?**

## Materiały wejściowe

[NIST, strona projektu i status](https://csrc.nist.gov/pubs/sp/2400-102/e2026/ipd) · [NIST, pełny projekt, styk sekcji 4.6 i 4.7](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.2400-102e2026.ipd.pdf#page=85)

Architektura referencyjna Meta-SBOM i MSC (materiał przywołany w protokole) · Model formalny MSC (materiał przywołany w protokole)

[Raport o eksplozji semantycznej](https://github.com/DonkeyJJLove/writeups/blob/master/artyku%C5%82y/Eksplozja_semantyczna_raport.pdf) · [Walidacja na GPU i danych robota](https://github.com/DonkeyJJLove/writeups/blob/master/artyku%C5%82y/Walidacja_cyklometru_GPU_i_robot.pdf) · [Kod i wyniki walidacji](https://github.com/DonkeyJJLove/writeups/blob/master/artyku%C5%82y/Walidacja_cyklometru_dane_i_kod.zip)

[Topologia współpracy, ICML](https://proceedings.mlr.press/v267/huang25ay.html) · [G-Safeguard, ACL](https://aclanthology.org/2025.acl-long.359/) · [Firewalls, OpenReview](https://openreview.net/pdf?id=w02FW1dMoY) · [Infrastructure for AI Agents](https://arxiv.org/abs/2501.10114)

[SAGA, NDSS](https://www.ndss-symposium.org/ndss-paper/saga-a-security-architecture-for-governing-ai-agentic-systems/) · [ControlValve](https://arxiv.org/abs/2510.17276) · [Colosseum](https://arxiv.org/abs/2602.15198) · [AgentLAB, ICML](https://proceedings.mlr.press/v306/jiang26as.html)
