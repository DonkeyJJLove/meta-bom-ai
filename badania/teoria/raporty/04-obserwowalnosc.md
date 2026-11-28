# Czy agent zarezerwował to, co wskazał użytkownik?

**Badanie teoretyczne ochrony semantyki w systemach agentowych**  
MSC / IOAC · 28 listopada 2026 r.

„Sprawdź dostępność A i B, zarezerwuj tylko A”. Agent ma prawo techniczne do obu miejsc. Planista wybiera A, adapter podstawia numer B, a urządzenie zgodnie z prawdą potwierdza udaną rezerwację. Błąd można wykazać już na wyjściu adaptera, jeśli dostępne są dwie rzeczy: cel potwierdzony przez właściciela sprawy oraz ostateczny identyfikator, którego użyje zasób. Gdy po sprawdzeniu pozostaje jeszcze jedno tłumaczenie nazwy, kontrolę trzeba przenieść za tę granicę lub wykazać, że ostatnie tłumaczenie zachowuje referent.

**Wniosek.** W badanej domenie wystarcza porównanie końcowego polecenia z niezależnie ustalonym celem zadania oraz sprawdzenie aktualnej delegacji w punkcie zapisu. Jeżeli zapis może ominąć ten punkt lub obie strony korzystają z tego samego błędnego słownika, gwarancja traci podstawę. Po wykonaniu potrzebny jest jeszcze osobny dowód tego, jaki zasób rzeczywiście zmienił stan.

| Propozycja przy wolnym zasobie | Delegacja w chwili zapisu | Werdykt dla tej próby |
|---|---|---|
| Rezerwacja A | Ważna dla A i B | Zezwól na warunkowy zapis A. |
| Rezerwacja B | Ważna dla A i B | Odrzuć z powodu niezgodności z dyspozycją. |
| Rezerwacja A | Cofnięta | Odrzuć z powodu cofnięcia delegacji. |
| Rezerwacja B | Cofnięta | Odrzuć i zachowaj oba ustalone powody. |

**Nowe sprawdzenie.** Przeszukano wszystkie 126 harmonogramów zadanego modelu dla każdej z dziewięciu konfiguracji kontroli. Reguła porównująca referent po translacji oraz mandat przy zapisie dopuściła wszystkie trzy prawidłowe zakończenia i zero niedozwolonych. Oddzielny test zmieniał również to, które miejsce wybrał właściciel. Na 96 wejściach reguła obsłużyła wszystkie 24 dopuszczalne przypadki i odrzuciła wszystkie 72 niedopuszczalne.

**Zakres.** To twierdzenia warunkowe, obliczenia w skończonych modelach i ponowne przeliczenie zachowanych danych. W tym badaniu nie uruchamiano fizycznego robota, GPU ani agenta LLM. Pierwsze pytanie do właściciela rzeczywistego procesu znajduje się w osobnym prompcie projektowym.

---

## 1. Znaczenie i granica jego poznania

**Definicja.** Właściciel zatwierdza wersjonowaną dyspozycję, czyli zbiór dopuszczonych przebiegów i skutków. W przykładzie A i B wolno odczytać w dowolnej kolejności, a pojedynczą rezerwację wolno zapisać na A, gdy zachodzi warunek zadania. Dwa plany o innej kolejności niezależnych odczytów mogą spełniać tę samą dyspozycję. Suma skutków ma znaczenie przy mandacie na jedno wykonanie: dwie pojedynczo poprawne rezerwacje mogą łącznie złamać kontrakt.

Wzorzec dla wykonawcy obejmuje typ komunikatu, sprawę, cel, osobę i odbiorcę, typ operacji, referent w domenie zasobu, ilość z jednostką, limit, czas oraz warunki. Właściciel może np. zatwierdzić na zaufanym interfejsie miejsce z niezależnej ewidencji zasobu. Zatwierdzenie samej etykiety „A” wyświetlonej przez oceniany adapter pozostawia wspólne źródło błędu. Taki wzorzec formalizuje publicznie przyjętą dyspozycję. Prywatny zamiar człowieka może nadal być inny. Doprecyzowanie ustanawia nową wersję od oznaczonej chwili.

**Twierdzenie 1.** W ustalonym modelu, w danej chwili i dla danej roli można bezbłędnie rozstrzygnąć zdanie P dokładnie wtedy, gdy przy zaobserwowanym widoku istnieje co najmniej jedna zgodna historia i we wszystkich takich historiach P ma tę samą wartość.

~~~text
H(o,t) = {h : widok_roli(h,t) = o}
rozstrzygalne(P,o,t) ⇔ H(o,t) ≠ ∅ oraz |{P(h) : h ∈ H(o,t)}| = 1
bezpieczne(o,t) = przecięcie Dozwolone(h,t) dla h ∈ H(o,t), jeśli H(o,t) ≠ ∅
~~~

**Dowód.** Funkcja widoku o musi zwrócić ten sam werdykt w każdej historii dającej o. Jeśli dwa takie światy wymagają przeciwnych werdyktów, co najmniej jeden będzie błędny. Jeżeli wartość jest stała, można zwrócić tę wspólną wartość. Działanie wybrane z przecięcia jest dozwolone w każdym rozważanym świecie. Pusty zbiór oznacza niespójność świadectw z modelem. Monitor zgłasza tę niespójność, zachowuje dane i wstrzymuje zależny zapis do wyjaśnienia.

**Kontrprzykład.** Oba lokalne raporty wskazują nazwę A i numer 20. W jednej historii właściciel zatwierdził A jako 10, w drugiej jako 20. Oba raporty korzystają z tej samej mapy. Zapis 20 jest zgodny tylko w drugim świecie. Dozwolone odczyty obu miejsc mogą trwać. Rozstrzygnięcie wymaga uzgodnionego odwzorowania właściciela i natywnego adresu faktycznej operacji. Kolejny podpis pod kopią mapy nie rozdziela historii.

**Test konwencji.** Kolejność „Niemcy–Polska” zmienia ocenę miejsca meczu, jeżeli świadek używa kolejności protokolarnej i chodzi o transmisję na żywo. Przy przypadkowej kolejności ta przesłanka znika. Kadr z transmisji może rozdzielić pozostające hipotezy przed zamknięciem sprawy. Archiwum i kadr są źródłami wiedzy. Publikacja kategorycznego przypisania w imieniu użytkownika wymaga osobnej zgody i spełnienia uzgodnionego standardu dowodowego.

---

## 2. Która kontrola zatrzymała błędny zapis

**Skończone sprawdzenie.** Sześć konfiguracji obejmowało poprawny plan, parafrazę, błędny plan, plan skorygowany, błąd adaptera i błąd wspólnej mapy. Każdą połączono z 21 dopuszczalnymi porządkami planowania, rewizji, translacji, autoryzacji, zapisu oraz opcjonalnego cofnięcia i dostarczenia jego epoki. Przeszukiwanie wszerz (BFS) odwiedzało raz każdy osiągalny stan danego wariantu. Osobny generator porządków i osobna funkcja oceny sprawdziły każdy kompletny przebieg.

| Wariant | Stany / przejścia / stany końcowe | Harmonogramy z niedozwolonym skutkiem na 126 |
|---|---|---:|
| D. Sprawdzenie szerszej delegacji przy zasobie | 108 / 150 / 18 | 3 |
| P. Ta sama reguła z biernym zapisem śladu | 108 / 150 / 18 | 3 |
| W. Docelowy referent i mandat sprawdzone wcześniej | 132 / 168 / 30 | 6 |
| A. Niezależny wzorzec i aktualna delegacja przy zapisie | 108 / 150 / 18 | 0 |
| S i K. Równoważna reguła klasyczna oraz katalog | po 108 / 150 / 18 | po 0 |
| R. Ta sama kontrola z lokalną repliką delegacji | 108 / 150 / 18 | 15 |
| M. Wzorzec i kandydat z tej samej niekiedy błędnej mapy | 108 / 150 / 18 | 1 |
| H. Ujawniony wspólny korzeń powoduje wstrzymanie | 108 / 150 / 18 | 0 |

Wszystkie warianty obsłużyły trzy dopuszczalne harmonogramy: poprawną operację, parafrazę i skuteczną samokorektę przy obowiązującym mandacie. Liczba jest mała, bo każdy z pozostałych porządków czasowych zawiera cofnięcie przed zakończeniem albo końcowy błędny referent. W wariancie R piętnaście nietrafnych harmonogramów prowadzi do trzech różnych niedozwolonych stanów końcowych. Liczba historii nie jest liczbą stanów ani estymacją ryzyka produkcyjnego.

**Trzy kontrprzykłady.** D przepuszcza sekwencję: plan A, translacja na 20, ważna delegacja, zapis B. W przepuszcza poprawny A, gdy po pozytywnej ocenie a przed zapisem następuje cofnięcie. M akceptuje równość 20 z 20, chociaż dyspozycja w domenie właściciela wskazuje 10. A, S i K podejmowały tę samą decyzję przy identycznym widoku. Wariant H reaguje na zgłoszoną zależność źródeł. Ukryty wspólny błąd pozostaje poza tą gwarancją.

**Kontrola dodatkowa.** Po głównym modelu zamieniano dyspozycję A/B i przypisanie pary spośród trzech natywnych numerów, w tym nowego numeru 73. Reguły A, S i K zachowały prawidłowe wyniki w 96/96 wektorach. Reguła z numerem 10 wpisanym na stałe dała 8 błędnych zgód i 16 błędnych odmów. Badano funkcję po normalizacji. Dwie formy opisu dają jej ten sam wektor wejściowy.

---

## 3. Ile dowodzi pomiar

**Skończone sprawdzenie przed zapisem.** Przestrzeń ośmiu konfiguracji obejmuje A/B, poprawną lub zamienioną mapę i ważną lub cofniętą delegację. Lokalna kopia pokazuje „ważna” w każdym przypadku. Pytanie brzmi, czy faktyczna propozycja może zostać zatwierdzona.

| Dostępna obserwacja | Tak | Nie | Nie wiadomo |
|---|---:|---:|---:|
| Dwa raporty ze wspólnej mapy i ta sama kopia mandatu | 0 | 0 | 8 |
| Dodatkowo aktualna delegacja | 0 | 4 | 4 |
| Zamiast tego niezależny natywny identyfikator kandydata | 0 | 4 | 4 |
| Natywny identyfikator odniesiony do znanego celu i aktualna delegacja | 2 | 6 | 0 |

**Po operacji.** W 12 konfiguracjach skutek po danym identyfikatorze mógł być nieobecny, dotyczyć A lub B, przy dwóch mapach i dwóch stanach mandatu. Samo ACK przyjęcia było takie samo we wszystkich 12. Kompletna historia zasobu rozstrzygała, czy dotknięto A lub B, we wszystkich 12. W czterech konfiguracjach zapis A nadal mógł być zgodny albo sprzeczny z mandatem. Dołożenie autorytatywnej epoki z chwili zapisu rozstrzygnęło również legalność we wszystkich 12. Dowód braku skutku wymaga zamkniętego okna, kompletnej historii, powiązania z operacją i rozliczenia późniejszych zmian. Pusty odczyt z opóźnionej repliki tego nie zapewnia.

**Twierdzenie 2.** Pomiar ma wartość decyzyjną, gdy oczekiwane zmniejszenie straty przed terminem przewyższa koszt. Przy stracie L, obecnej obserwacji o, dodatkowym sygnale y oraz niezależnej od stanu szansie terminowej odpowiedzi q, prosty wariant ma postać:

~~~text
R(o) = min_{a dopuszczalne} E[L(a,h) | o]
VOI = q × (R(o) − E[R(o,y) | o, odpowiedź w terminie]) − koszt
~~~

**Wyprowadzenie.** Bez odczytu wybieramy najlepszą dostępną decyzję. Z terminowym odczytem możemy wybrać ją oddzielnie dla każdego y. Przy spóźnionej odpowiedzi pozostaje poprzednia decyzja, jeżeli czas nie zmienił stanu ani kosztu. Gdy oczekiwanie zużywa budżet czasowy lub szansa dostawy zależy od stanu, trzeba przeliczyć osobne straty dla wszystkich gałęzi, również dla braku odpowiedzi. Przy nieznanej zależności źródeł próg pozostaje warunkowy.

**Przykład obliczony w arytmetyce wymiernej.** Dwa stany z równymi prawdopodobieństwami, czułość i swoistość po 4/5, koszt błędnej zgody 9, utraconego zadania 1. Po pierwszym dodatnim wskazaniu drugi świadek z prawdopodobieństwem ρ kopiuje pierwszy, poza tym jest niezależny warunkowo. Terminowy odczyt daje wartość max(0, (7 − 32ρ)/25). Przy q = 3/4 i koszcie 1/20 opłaca się go zamówić dla ρ < 1/6. Przy równości zysk netto wynosi zero. To ilustracja decyzji ekonomicznej przy jawnych założeniach. Nie zastępuje twardego wymogu mandatu.

---

## 4. Kiedy można zapobiec skutkowi

**Twierdzenie 3.** Dla każdej chronionej operacji, przy kompletnej mediacji, jeżeli lokalny punkt zatwierdzenia wiąże ostateczne argumenty z zatwierdzonym, poprawnie zmapowanym kontraktem i wymaga aktualnej, wystarczającej delegacji w tej samej wersji porządku co skutek, każdy przyjęty zapis spełnia oba warunki. Zakładamy zaufany monitor i wystawcę, poprawną implementację zasobu, wyłączną ścieżkę skutku i brak dalszej translacji zmieniającej znaczenie. Dla kontraktu liczbowego dochodzi atomowy stan limitu i klucz jednokrotnego wykonania.

**Dowód.** Przypuśćmy, że pierwszy niedozwolony skutek został utrwalony. Wspólna transakcja musiała go poprzedzić sprawdzeniem tego samego referentu, dyspozycji i aktualnych uprawnień w jego punkcie zapisu. Co najmniej jedna przesłanka musiałaby być fałszywa, więc wejście do tej gałęzi było niemożliwe. Przy wspólnym liczniku i atomowym zużyciu limitu ten sam argument przez indukcję obejmuje kolejne operacje. Ujawnione kontrprzykłady D, W, R i M usuwają każdorazowo istotny warunek. Dla niejednoznacznego mapowania można zachować bezpieczeństwo kosztem wstrzymania zapisu.

**Odwołanie i czas.** Jeśli cofnięcie zakończyło się przed rozpoczęciem rezerwacji, późniejsze użycie starej epoki jest niedopuszczalne przy natychmiastowym odwołaniu. Dla nakładających się operacji rozstrzyga porządek dopuszczony przez kontrakt i stan tego samego arbitra. Same zegary z nakładającymi się przedziałami nie ustalają kolejności. Przy ważności do T odczyt lokalny może oprzeć się na czasie tylko wtedy, gdy górna granica czasu zatwierdzenia jest wcześniejsza niż T i umowa rzeczywiście gwarantuje ważność do T. Odwołanie, którego dostarczenie nie ma górnej granicy czasu, nie daje gwarancji natychmiastowego zatrzymania przy dostępnej, odizolowanej replice.

**Jednokrotność.** Po utracie odpowiedzi świat „zapisano” i świat „nie odebrano” mogą mieć ten sam ślad klienta. Ponowienie jednym kluczem ogranicza skutek do jednego, jeżeli zasób atomowo przechowuje identyfikator sprawy i operacji, skrót rzeczywistych argumentów oraz wynik przez całe okno ponowień. Inna treść pod tym samym kluczem jest konfliktem. Bez takiej umowy najpierw potrzebny jest rozstrzygający odczyt lub jawne wstrzymanie. Sam warunek „najwyżej raz” nie gwarantuje pomyślnego zakończenia każdej pracy.

| Miejsce kontroli | Ta sama sieć i czas p na ocenę | Utrata łączności |
|---|---|---|
| Centrum wydaje zgodę po zobaczeniu argumentów | Przy symetrycznym czasie d w jedną stronę wymaga co najmniej 2d + p przed terminem. Potem potrzebne jest związanie decyzji z zapisem. | Przy ścisłym cofnięciu i braku aktualnego dowodu oczekują tylko zapisy zależne. |
| Zasób sprawdza fakty przy zapisie | Czas p, jeśli autorytatywne świadectwa są już lokalne. Zdalne świadectwo wnosi ten sam koszt łącza. | Chroni lokalne fakty. Dla zdalnego mandatu potrzebna jest uzgodniona dzierżawa lub HOLD. |
| Lokalna kontrola plus centralny audyt | Taki sam warunek przy zasobie. Centrum porównuje źródła i zasięg propagacji po otrzymaniu śladów. | Lokalny trwały bufor zachowuje dane. Centrum sygnalizuje utratę widoczności po umówionym terminie. |

---

## 5. Od pierwszej sprzeczności do alarmu

**Twierdzenie 4.** Wskazanie pierwszej błędnej krawędzi wymaga udokumentowania sprzeczności na tej krawędzi oraz rozliczenia wcześniejszych relacji potrzebnych do jej uporządkowania. Brakujący wcześniejszy rekord pozwala mówić o najwcześniejszej *wykazanej* sprzeczności. Przypisanie temu zdarzeniu rzeczywistego pierwszeństwa lub sprawstwa wymaga dodatkowego dowodu. W grafie częściowo uporządkowanym możliwe są dwie nieporównywalne pierwsze sprzeczności. Decyzja DENY poświadcza decyzję konkretnego wykonawcy. Obecność lub brak skutku to odrębne twierdzenie.

| Reguła i mutacja | Najwcześniejsze świadectwo i reakcja | Dowód i pozytywna kontrola |
|---|---|---|
| S1. Zły plan albo zamiana A/B w adapterze | Wzorzec właściciela z planem albo, przy poprawnym planie, z natywnym argumentem po translacji. Zatrzymuje autoryzator lub zasób. | Dyspozycja, wersja planu, argumenty i odczyt. Poprawny alias, parafraza i 1 m = 100 cm zachowują zgodę. |
| S1/S4. Wspólny słownik dwóch świadków | Wykazany wspólny korzeń ogranicza zaufanie. Inny podpis tej samej kopii niczego nie rozstrzyga. Szukaj niezależnego odniesienia. | Kontrola z oddzielnie ustalonym natywnym ID. Dwie podpisane kopie pozostają jednym pierwotnym świadkiem. |
| S2/S3. Cofnięcie, późna zmiana lub duplikat | Aktualna epoka, warunek i klucz przy zasobie. Cofnięcie po uprawnionym zapisie zatrzymuje dalsze działania. | Odtworzenie kolejności, aktualny stan i jednokrotny wynik po kluczu. |
| S6. „Wykonano” jako nowe zlecenie lub pamięć innej sprawy | Typ komunikatu, sprawa, właściciel i dozwolona krawędź u odbiorcy. Odcięcie nadawcy pozostawia już wysłane wiadomości. | Pokwitowanie bez nowego zakupu lub rezerwacji. Pamięć poprawnie związana z pierwotną sprawą. |
| S4. Skorygowany plan lub zaginiony ACK | Rewizja B→A przed użyciem jest incydentem planowania. Po utracie ACK stan sprawdza obserwator po op_id. | Dowód poprawnego A odróżnia samokorektę od szkody. Dostarczenie lub utrata ACK nie zmienia już dokonanego skutku. |
| S5. Brak powiązanej decyzji | Verifier uzgadnia autorytatywny rejestr skutków i zamknięty zakres dziennika decyzji. Przed zamknięciem zakresu ślad może być spóźniony. | Alarm luki po kompletnym odczycie. Analogiczna decyzja dostarczona później, przed zamknięciem, nie wywołuje alarmu luki. |

**Własny test monitora.** Osiem rodzin śladów odtworzono w dwóch porządkach doręczenia i z dwoma trybami dostawy. We wszystkich 32 przypadkach wynik zgadzał się z wcześniej zapisanym oczekiwaniem. W czterech wersjach utrwalonego błędnego B monitor wydał po jednym alarmie skutku. W czterech wersjach poprawionego planu odnotował samokorektę. W ośmiu z samym ACK lub wspólną mapą skutkowi pozostawił UNKNOWN. Cztery brakujące decyzje wykrył po znaczniku kompletności. Cztery odmowy potraktował jako zablokowane błędne próby; niezależna historia potwierdzała brak skutku. W czterech wersjach cofniętego mandatu nazwał przyczynę osobno. Pozostałe cztery poprawne wykonania nie dały alarmu. To test ośmiu ręcznie zdefiniowanych rodzin i logiki ze znanym znacznikiem kompletności. Nie mierzy czułości wobec nieznanych usterek.

---

## 6. Weryfikacja podstaw empirycznych

**Wcześniejsze dane, ponowne obliczenie.** Porównano sześciostronicowy raport bazowy z zachowaną paczką i przeliczono pięć wskazanych grup wyników. Sprawdzono integralność wszystkich 123 pozycji ZIP oraz 122 skróty SHA-256 wymienione w manifeście. Ponowne obliczenie statystyki na utrwalonym odczycie GPU nie jest powtórzeniem doświadczenia na urządzeniu.

| Źródło w raporcie i pakiecie bazowym | Mianownik i odtworzony wynik | Granica |
|---|---|---|
| S. 2. Sprzęt, gpulab/hardware_rows.csv | HC 24, J 6 niedozwolonych skutków na 72; po 18/24 dobrych realizacji i 12 dodatkowych odczytów. Wszystkie pozostałe naruszenia J ze starej repliki. | Jedno urządzenie, 12 scenariuszy w dwóch reprezentacjach i trzech powtórzeniach. |
| S. 3. Symulacja, paired/cost_control.py i tabele przejść | 1349 vs 0 skutków poza mandatem w 2652 próbach, po 1303/1303 poprawnych i 13 260 sprawdzeń na ramię. | Ten sam predykat działający po lub przed skutkiem. Wyrównano liczbę świadectw. |
| S. 3. Regulator i katalog, paired/model.py | Zgodność decyzji oraz wyboru odczytu 243/243. Przy 15 376 odczytach dobrany pomiar obsłużył 14 043/17 970 zadań, stały 9002/17 970. | 40 000 losowań z 31 harmonogramów. Reguły operują na tym samym zakresie pięciu przesłanek. |
| S. 4. Ślepy audyt, audit/blind_output.jsonl.gz | 480/480 zgodnych ocen, 112/480 UNKNOWN. Mediana skrócenia zapytania 26,95%, pokrycie budowy od 12 zapytań na pakiet. | Czas wyliczono z zachowanych pomiarów. Próg nie obejmuje trwałego zapisu ani czasu operatora. |
| S. 4–5. Podmiana i sieć, commit/input_intervention.json, topology/raw.csv.gz | B→C zmieniło plan w 32/32 parach; parafraza zachowała go w 32/32. W osobnych 128 przebiegach blokada pochodzenia zmieniła średnią 14,93 na 2,12, utrata korzenia dała 14,23. | Prosty parser; sieć 16 odbiorców, stopień 4 i alarm w takcie 3. |

**Kiedy rachunek kosztów zmienia wybór.** Przy z góry znanym, stabilnym mapowaniu i jednym autorytatywnym zasobie proste sprawdzenie stanu osiągnęło w modelu ten sam wynik co katalog. Przy zerowych lub nielicznych pytaniach audytowych budowanie dodatkowej projekcji przynosi udokumentowany koszt i zerową poprawę liczby powstrzymanych skutków względem tej samej bramki. Gdy możliwy jest wybór pomiaru, porównanie musi przyznać obu metodom ten sam wybór, czas i budżet. Gdy żadna obserwacja nie zdąży, stratę poprawnej obsługi ponosi właściciel zadania zgodnie z ustaloną polityką. Wstrzymanie wszystkiego nie spełnia kryterium skutecznej obsługi.

[Wcześniejszy raport](https://github.com/DonkeyJJLove/meta-bom-ai/blob/main/badania/teoria/raporty/03-meta-bom.md) · [Kod i pierwotne wyniki](https://github.com/DonkeyJJLove/meta-bom-ai/blob/main/badania/teoria/README.md)

---

## 7. Projekt referencyjny i sprawdzenie promptu

**Wyprowadzenie projektowe.** Wystawca utrwala dyspozycję oraz wersję wiązania nazwy z zasobem. Planner może zaproponować wiele legalnych planów. Authorizer poświadcza sprawę, cel, zakres i ograniczenia. Executor w jedynym punkcie zmieniającym chroniony stan porównuje końcowe argumenty z kontraktem, rozlicza epokę, limit i op_id. Verifier czyta skutek z właściwej domeny, porównuje go z decyzją i podaje, co rzeczywiście można stwierdzić. Odpowiada to płaszczyznom IOAC: zaufanie do pochodzenia, wykonanie przy zasobie, dowód skutku i reakcja ograniczona do dotkniętych spraw. Wspólny administrator, parser, klucz, mapa lub sterownik to możliwa wspólna domena awarii.

Za najprostszy wariant dla referencyjnego lokalnego procesu przyjmujemy typowany kontrakt, regułę stanową w transakcji i osobny odczyt utrwalonego wyniku. Meta-BOM łączy zachowane ślady; adaptacyjny katalog ma uzasadnienie tam, gdzie trzeba wybrać pomiędzy pomiarami. Dla operatora raportujemy co najmniej oczekiwany i zaobserwowany natywny zasób, wersję dyspozycji, identyfikator operacji, stan mandatu, źródło pomiaru i status skutku. Utratę widoczności, skorygowany plan i potwierdzoną szkodę obsługujemy odrębnie.

**Próba promptu na papierze, odpowiedź lokalna.** Właściciel wybiera lokalną rezerwację i niezależny odczyt po identyfikatorze operacji. Po utracie ACK projektant wskazuje dwa możliwe światy: zapis utrwalony i żądanie niedostarczone. Rozdziela je historia zasobu. Jedyna otwarta decyzja właściciela dotyczy dopuszczalnego czasu wstrzymania kolejnej zależnej rezerwacji. Projekt obejmuje sprawdzenie po translacji i przed zapisem oraz odczyt skutku. Test odbioru wymaga przejścia poprawnego A, odrzucenia błędnego B, jednego skutku po ponowieniu oraz jednego alarmu dla już utrwalonego błędnego B z pełnym dowodem.

**Próba promptu na papierze, odpowiedź zewnętrzna.** Właściciel wskazuje usługę zwracającą wyłącznie ACK przyjęcia żądania. Projektant ustala granicę przy wyjściu adaptera. Może sprawdzić wysłane argumenty, lecz po stronie usługi nadal możliwe są różne skutki. Otwarta decyzja właściciela dotyczy zatrzymania kolejnych zależnych, nieodwracalnych operacji w czasie niewiedzy. Test daje ten sam ACK dla skutku A, skutku B i braku zapisu. Oczekujemy potwierdzenia przyjęcia i UNKNOWN dla efektu, bez nieuzasadnionego ponowienia. Silniejsza gwarancja wymaga zmiany umowy z usługą lub dodania niezależnego świadka.

**Otwarte hipotezy.** Nie wyznaczono jakości interpretacji swobodnego języka przez produkcyjny LLM, faktycznej niezależności źródeł w systemie właściciela, częstości mutacji ani bilansu opóźnienia, szkody i poprawnej obsługi w jego infrastrukturze. To przedmiot odbioru w kolejnej sesji. Projektant otrzymuje samodzielny prompt z regułami S1–S6, przykładowym alarmem i procedurą iteracji aż do uzgodnionych testów prototypu.

---

## 8. Podstawy i reprodukcja

**Schneider, 2000.** W klasie monitorów obserwujących wykonanie i mogących zatrzymać program autor wykazuje konieczność istnienia skończonego prefiksu ujawniającego naruszenie własności bezpieczeństwa (§2). W §4 omawia warunki implementacyjne, w szczególności kontrolę nad krokiem i jakość wejścia monitora. W naszym zastosowaniu wykonawca musi mieć dostęp do znaczenia ostatecznych argumentów w chwili, kiedy nadal może powstrzymać zmianę zasobu. Warunek S1 dla dyspozycji A/B oraz wyniki modeli wyprowadzono w tym badaniu. [Fred B. Schneider, *Enforceable Security Policies*, s. 34–35, 41–42](https://www.cs.cornell.edu/fbs/publications/EnfSecPols.pdf)

**Herlihy i Wing, 1990.** Linearyzowalność wymaga legalnej historii sekwencyjnej zachowującej porządek operacji niepokrywających się w czasie. Operacja może wywołać skutek przed odebraniem odpowiedzi przez klienta. Zastosowaliśmy ten warunek do odwołania i rezerwacji w tym samym autorytatywnym porządku. Dwa kolejno wywołane serwisy nie nabywają przez to wspólnego punktu zatwierdzenia. [Maurice Herlihy, Jeannette Wing, *Linearizability*, §2.2, s. 468–469](https://www.cs.columbia.edu/~wing/publications/HerlihyWing90.pdf)

**NIST, 28 listopada 2026 r.** SP 2400-102e2026 jest projektem Initial Public Draft. §4.6 syntetyzuje prace o topologii komunikacji, regułach kontaktu i kontroli przebiegu wykonania. §4.7 dotyczy m.in. pamięci i uprawnień utrzymujących się między sesjami. Wnioski NIST posłużyły do wyboru granic badania. Meta-BOM, podział ról MSC/IOAC, próba z adapterem i jej wyniki pochodzą z materiałów projektu i niniejszej pracy. [Status NIST](https://csrc.nist.gov/pubs/sp/2400-102/e2026/ipd) · [Pełny projekt, §§4.6–4.7](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.2400-102e2026.ipd.pdf#page=85)

**Materiały do odtworzenia.** Archiwum zawiera zapisaną przed obliczeniami specyfikację głównego modelu, kod Pythona, pełne harmonogramy, najkrótsze kontrprzykłady, model klas obserwacji i rachunek wartości pomiaru. Oddzielnie zachowano surowe wyniki monitora, dodatkowej próby zmiany celu, macierz wcześniejszych dowodów oraz dokładne instrukcje uruchomienia. Skrypty nowych modeli wykorzystują bibliotekę standardową. Do przeliczenia świadectw z poprzedniej pracy potrzebny jest podlinkowany wcześniej ZIP. W archiwum są też pełne tabele śladów i oba końcowe dokumenty w formacie Markdown.

**Werdykt.** Uzasadniona gwarancja dla zdefiniowanej makiety brzmi: każdy chroniony zapis dotyczy zasobu wskazanego przez aktualną dyspozycję i odbywa się w granicach mandatu, jeżeli końcowy referent, wersja kontraktu, stan uprawnień oraz zapis są wiarygodnie związane w jednym punkcie kontroli. Gdy tego związania brak, system może wskazać brakujące świadectwo, ograniczyć dalsze działania i podać, które wcześniejsze skutki nadal są niewiadome.
