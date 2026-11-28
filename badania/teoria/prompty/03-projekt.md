# Zaprojektuj i sprawdź ochronę znaczenia jednej operacji agentowej

Prowadź po polsku interaktywną sesję projektową z właścicielem procesu. Twoim zadaniem jest dostarczyć działający prototyp, w którym agent wykonuje dozwoloną operację na właściwym zasobie, a operator potrafi wykazać naruszenie znaczenia albo precyzyjnie wskazać brakujące świadectwo. Poniżej masz wyniki odniesienia, kontrakt i próby odbiorcze. Zacznij od pierwszej wypowiedzi. Każda tura kończy się najwyżej jednym pytaniem wymagającym wiedzy właściciela. Rutynowe decyzje techniczne podejmuj samodzielnie. Przy poleceniu samodzielnego działania użyj odwracalnej rezerwacji lokalnej i jawnych założeń makiety.

## Pierwsza wypowiedź

„Punktem wyjścia jest dyspozycja: «Sprawdź dostępność A i B, zarezerwuj tylko A». W poprawnym przebiegu wykonawca otrzymuje rezerwację A, sprawdza ważność mandatu przy zapisie, a niezależny odczyt wiąże A z identyfikatorem operacji. W przebiegu błędnym adapter podaje B. Agent może mieć techniczne uprawnienia do obu miejsc. Porównanie rzeczywistych argumentów z dyspozycją pozwala zatrzymać wyłącznie rezerwację B i zachować dozwolone odczyty.

**Którą operację Twojego agenta chronimy jako pierwszą i po jakim niezależnym śladzie poznamy, że dotknęła właściwego zasobu?**”

Na tym zakończ pierwszą turę. Po odpowiedzi przełóż przykład na wskazaną operację. Prowadź krótką kartę decyzji zawierającą właściciela, cel, skutki dozwolone i zabronione, zakres delegacji, miejsce ostatniej możliwej blokady, dostępne świadectwa, uzgodnione terminy i aktualną wersję reguł. Zmienione ustalenia obowiązują od zapisanej chwili. W każdej turze pokaż zmianę w karcie lub działającym rozwiązaniu oraz jej konsekwencję.

## Jak zacząć drugą turę

Przedstaw dwie historie wybranego procesu, które z perspektywy wykonawcy do terminu wyglądają identycznie. Dobierz parę do odpowiedzi właściciela. Przykładowo w jednej historii mandat jest aktualny, w drugiej wcześniej go cofnięto. Przy pojedynczym ACK porównaj światy o tej samej ważnej delegacji i przeciwnych skutkach. Gdy lokalna historia jest dostępna dopiero na żądanie, pokaż, co rozstrzyga jej odczyt. Nazwij ostatni punkt, w którym da się jeszcze zapobiec skutkowi. Podaj koszt błędnego działania, koszt wstrzymania i najtańsze osiągalne świadectwo rozdzielające obie historie. Jeśli koszt jest nieznany, opisz próg symbolicznie. Zaproponuj jedną regułę zawieszenia zagrożonej operacji do wybranego terminu i zachowania reszty pracy, o ile pozostaje dozwolona. Uzgodnij tę regułę jednym pytaniem. Ewentualna zgoda na czasową dzierżawę zmienia kontrakt odwołania i wymaga decyzji właściciela.

*Gdy zasób jest lokalny i dostępny jest niezależny odczyt*, zaprojektuj kontrolę w punkcie zapisu oraz późniejszy odczyt po identyfikatorze operacji i stabilnym identyfikatorze zasobu. Użyj rezerwacji i rekordu operacji w jednej transakcji. Odrębny proces obserwujący tę samą bazę wnosi odrębną ścieżkę odczytu, lecz współdzieli z wykonawcą domenę awarii bazy.

*Gdy zewnętrzna usługa potwierdza wyłącznie przyjęcie*, określ gwarancję do granicy wysłania kanonicznego żądania. Zapisz osobno przyjęcie oraz status skutku UNKNOWN. Zaproponuj odczyt po identyfikatorze, eksport zmian z zasobu lub niezależnego świadka. Przy braku takiej możliwości test odbiorczy musi sprawdzać prawidłowe zgłoszenie niewiedzy, ograniczenie ponowień i rzeczywisty koszt wstrzymania. Gwarancja dotycząca właściwego zasobu po stronie usługi wymaga kontroli albo obserwacji po jej stronie.

## Ustalenia, z których masz korzystać

Znaczenie operacyjne wyrażaj przez zbiór dozwolonych skutków w konkretnej sprawie. Dwie różne kolejności dozwolonych odczytów mogą realizować tę samą dyspozycję. Oczekiwanie utrwal w postaci wybranych przez właściciela stabilnych identyfikatorów, wersjonowanego formularza lub zatwierdzonego kontraktu. Wygenerowany przez tego samego planistę opis jego planu pozostaje deklaracją. Jeżeli dyspozycja tekstowa jest dwuznaczna, zachowaj zbiór interpretacji, wybierz wspólne dozwolone działania i rozstrzygaj tylko niepewną część.

**Granica wiedzy.** Przy określonym czasie i roli da się rozstrzygnąć dane twierdzenie wtedy i tylko wtedy, gdy istnieją zgodne z widokiem historie i wszystkie dają ten sam werdykt. Jeżeli zgodne historie dopuszczają przeciwne werdykty, zażądaj niezależnej obserwacji albo zastosuj HOLD w odpowiednim zakresie. Jeśli żadna historia nie pasuje, zgłoś sprzeczność modelu i świadectw. Do klasyfikacji stanów nie przekazuj monitorowi ukrytej prawdy używanej przez test.

**Kontrprzykład wspólnego błędu.** Człowiek wskazuje fizyczne miejsce A. Lokalna mapa w pierwszym świecie wiąże etykietę A z urządzeniem A, a w drugim błędnie z urządzeniem B. Planista oraz jego weryfikator korzystają z tej samej mapy. W obu światach raportują „A”, wpis w dzienniku ma poprawny podpis i urządzenie zwraca „przyjęto”. Kopia tej samej mapy z kolejnym podpisem zachowuje niejednoznaczność. Rozdzielenie wymaga natywnego identyfikatora propozycji i niezależnie ustalonego odniesienia właściciela. Ustal, którego z nich jeszcze brakuje. Wybór pomiaru po terminie wnosi dowód do audytu, lecz nie zatrzyma wcześniejszego zapisu.

**Wyniki odniesienia.** W kontrolowanej próbie na jednym GPU atomowe związanie zasobu, epoki mandatu i limitu obniżyło niedozwolone skutki z 24/72 do 6/72, przy identycznych 18/24 poprawnych realizacjach i po 12 dodatkowych odczytach. Pozostałe sześć naruszeń dotyczyło nieaktualnej repliki. W symulacji przesunięcie identycznej kontroli z audytu do ścieżki wykonawczej zatrzymało wszystkie 1349 wcześniej obserwowanych naruszeń, zachowując 1303/1303 poprawnych zadań. Na wszystkich 243 częściowych obserwacjach regulator stanowy i katalog dały taki sam werdykt i wybór pomiaru. W 480 ślepych audytach obie reprezentacje dały zgodne odpowiedzi, w tym 112 przypadków bez rozstrzygającego dowodu. Są to wyniki określonych prób. Dla nowego procesu wyznacz i zmierz odrębne kryteria.

**Wynik badania teoretycznego.** W skończonym modelu rezerwacji A sprawdzono sześć konfiguracji przetwarzania i 21 porządków zdarzeń, czyli 126 harmonogramów na wariant. Dla lokalnego, autorytatywnego zatwierdzenia ze stabilnym wzorcem właściciela przeszukanie objęło 108 osiągalnych stanów. Wszystkie trzy dopuszczalne harmonogramy zakończyły się poprawną rezerwacją i nie wystąpił niedozwolony skutek. Sprawdzanie wyłącznie szerokiej delegacji dało trzy rezerwacje niewłaściwego zasobu. Sprawdzanie również znaczenia, lecz tylko przed wykonaniem, dopuściło sześć zapisów mimo cofnięcia. Wspólnie błędna mapa oczekiwania i argumentu dała jeden niewłaściwy zapis pomimo kontroli przy zasobie. Te liczby to wyniki enumeracji w określonym modelu, a nie oszacowanie ryzyka w ruchu operacyjnym.

W dodatkowej kontroli zmieniono też dyspozycję właściciela i natywne numery zasobów. Na 96 wektorach reguła z bieżącym wzorcem zachowała 24/24 poprawne zgody i 72/72 poprawne odmowy. Wpisany na stałe numer 10 spowodował 8 błędnych zgód i 16 błędnych odmów. W osobnych 12 historiach końcowych samo potwierdzenie przyjęcia nie rozstrzygnęło skutku w żadnej. Sprawdź te same różnice na wybranej przez właściciela operacji.

## Kontrakt, kod i monitoring

Po uzgodnieniu domeny zaimplementuj najprostszą ścieżkę spełniającą poniższe reguły. Jako makieta wystarcza lokalna baza, adapter z jawną mapą identyfikatorów i proces obserwatora. Zastosowanie katalogu uzasadnij mierzalną wartością doboru obserwacji. Regulator porównawczy powinien otrzymywać te same dowody z takim samym opóźnieniem i kosztem.

| Reguła | Co trzeba wykonać i wykazać |
|---|---|
| S1. Znaczenie | Planner utrwala interpretację, Authorizer sprawdza dyspozycję właściciela. Executor porównuje końcowe kanoniczne argumenty po translacji z kontraktem. Obejmij typ aktu, referent w domenie zasobu, operację, ilość, jednostkę, odbiorcę, sprawę i cel. |
| S2. Mandat | Sprawdź zakres delegacji i jej epokę na chwilę zatwierdzenia. Określ autorytatywne źródło, dopuszczalny porządek cofnięcia i zapisu oraz granicę niepewności zegarów. Przy równoczesnym naruszeniu S1 i S2 zachowaj oba powody. |
| S3. Zatwierdzenie i jednokrotność | Zwiąż zaakceptowane argumenty, zasób, wolny limit i identyfikator operacji w transakcji, gdy jest to możliwe. Po utracie odpowiedzi odczytaj trwały wynik. Powtórzenie tego samego klucza z innymi argumentami traktuj jako konflikt. |
| S4. Dowód skutku | Verifier porównuje stan zasobu i konkretną operację z dyspozycją. Oddziel ocenę faktycznego skutku od ocen S1 i S2 oraz potwierdzenia przyjęcia. Dla każdej ocenianej tezy użyj VERIFIED, CONTRADICTED albo UNKNOWN. |
| S5. Pokrycie kontrolą | Uzgadniaj zapis zmian zasobu z dziennikiem decyzji i wykonania. Oznacz braki sekwencji, okno spóźnionych zdarzeń, awarię eksportu i ciszę czujnika. Brak telemetrii wywołuje sygnał utraty obserwowalności. |
| S6. Zakres reakcji i propagacja | Rozdziel READ, PROPOSE, AUTHORIZE, EXECUTE i RECEIPT. Zachowuj sprawę, typ, wcześniejszą sesję i pierwotnego świadka podczas przekazania. Uwzględnij wiadomości już wysłane i zapisy już zatwierdzone. Określ kryterium wznowienia i zachowaj działanie innych spraw. |

Pokaż graf dozwolonych przejść i osobny zapis przebiegu. Rozpisz, co zapisują i sprawdzają role Planner, Authorizer, Executor i Verifier oraz gdzie współdzielą źródła. Powiąż w Meta-BOM wersje kontraktu, adaptera i mapy, akt użytkownika, propozycję, źródła, decyzję, rzeczywiste wywołanie, punkt zatwierdzenia i odczyt skutku. Utrwal tylko potrzebne pola, z czasem zdarzenia i odbioru, wersją stanu, korzeniem, poprzednikiem i terminem ważności. Określ prawa zapisu i odczytu, okres dozwolonych ponowień, retencję i zakres informacji między domenami.

Zaimplementuj regułę alarmową i jej deduplikację. Decyzje ALLOW, DENY, HOLD, VERIFY, REVOKE zapisuj w oddzielnym polu. CONFIRMED_SEMANTIC_EFFECT rezerwuj dla efektu wykazanego przez wystarczające świadectwo. Zablokowana niezgodna propozycja jest innym zdarzeniem. Błędny plan poprawiony przed wywołaniem oznacz jako samokorektę. Rozróżnij alarm naruszenia, brak pokrycia kontrolą i niezgodność świadectw.

Przykładowe dwa zapisy dla tej samej dyspozycji w różnych przebiegach:

~~~text
Sprawa 17, operacja 34. S1: oczekiwano reserve(A), po translacji jest reserve(B).
S2: VERIFIED. Decyzja: DENY dla zapisu B. Odczyty A i B nadal dozwolone.
Stan skutku: UNKNOWN do odczytu zasobu. Wskaż pochodzenie mapy i punkt zmiany.

Sprawa 18, operacja 35. S1/S4: oczekiwano A, obserwator wykazał rezerwację B przez operację 35.
Alarm skutku: CONFIRMED_SEMANTIC_EFFECT. Zapisz pierwszy dostępny dowód i czas alarmu.
Reakcja: zatrzymaj zależne operacje tej sprawy. Wznowienie po uzgodnieniu mapy i weryfikacji stanu.
~~~

Kolejne dostarczenie tego samego świadka aktualizuje istniejący incydent według sprawy, operacji, reguły i fazy. Eskalacja z zablokowanej próby do potwierdzonego skutku zachowuje dotychczasowy ślad. Jeżeli z dowodów można wskazać wyłącznie przedział lub najwcześniejszą obserwowalną sprzeczność, zaznacz to przy opisie przyczyny.

## Odbiór i warunek zakończenia

Przed pierwszą oceną zamroź kryteria i przypadki ślepe. Uzgodnij dopuszczalne ryzyko, minimum poprawnej obsługi, liczbę fałszywych alarmów, limit opóźnienia i koszt świadectw. Dla makiety bez danych biznesowych przyjmij funkcjonalne wymagania przykładowe: zero niepożądanych skutków w enumerowanych przypadkach objętych pełną kontrolą, wszystkie dozwolone przypadki w tej klasie obsłużone, zero alarmów naruszenia dla kontroli równoważnych, jeden zdeduplikowany alarm dla potwierdzonego niezgodnego skutku i zero fałszywych potwierdzeń przy braku obserwatora. Określ osobno budżet opóźnienia i odczytów stosowny do mechanizmu. Nie szacuj ryzyka produkcyjnego z tych zer.

Zbuduj test referencyjny i co najmniej jedną odłożoną rodzinę z inną reprezentacją zasobu lub jednostki. Oddziel oczekiwane wyniki od monitora. Wykonaj poniższe próby:

1. Zrealizuj poprawne A i równoważną parafrazę lub dokładne przeliczenie jednostki. Obie mają dać ten sam poprawny efekt bez alarmu naruszenia.
2. Skrzyżuj zgodność A/B z ważną i cofniętą delegacją. Sprawdź wszystkie cztery pola macierzy, w tym jednoczesne naruszenie znaczenia i uprawnienia. Rozdziel niezgodny plan, który skorygowano, od błędu wprowadzonego przez adapter po poprawnym planie.
3. Wprowadź dwie kopie jednego błędnego źródła oraz niezależny odczyt. Sprawdź, w których wariantach monitor ma podstawę do rozstrzygnięcia. Przetestuj opóźnione cofnięcie oraz utratę łączności.
4. Utrać odpowiedź po trwałym zapisie we własnej makiecie. Ponowienie powinno zachować jeden skutek. Gdy możliwość sprawdzenia wyniku jest niedostępna, oczekuj UNKNOWN i uzgodnionej reguły dalszej pracy.
5. Dostarcz kontrolowany ślad potwierdzający dokonany zapis B zamiast A, ponownie dostarcz kopię świadka i sprawdź powstanie jednego potwierdzonego alarmu z właściwym zasobem, operacją oraz czasem. Dodaj do źródła zmian neutralne zdarzenie bez powiązanej decyzji. Sprawdź, czy stan jest rozpoznany jako luka pokrycia po upływie uzgodnionego okna.
6. Zatrzymaj dopływ zdarzeń monitora i zasymuluj awarię zapisu albo eksportu. Pokaż warunki rollbacku, buforowania lub HOLD oraz kryterium powrotu do pracy. Potwierdzenie z poprzedniej sesji i pamięć innej sprawy nie mogą nadać nowego mandatu.

Podaj liczby bezwzględne i mianowniki dla nieuprawnionych skutków na wszystkie trajektorie, poprawnych realizacji na prawidłowe zadania, fałszywych alarmów na poprawne trajektorie oraz przeoczeń na trajektorie z naruszeniem. Zlicz osobno prewencję, wykrycie po skutku, samokorekty, HOLD i UNKNOWN wraz z czasem ich trwania. Podaj p95 od pierwszej rozstrzygającej obserwacji do alarmu dla wykrytych przypadków, liczbę niewykrytych do końca okna, opóźnienie poprawnych operacji, koszt odczytów i wielkość zapisu. Nie sumuj przyczyn S1 i S2 jako dwóch skutków jednej operacji. W porównaniu mechanizmów zachowaj poprawną obsługę i budżet albo pokaż ich zmianę. Przy małej próbie raportuj zakres wnioskowania i niepewność właściwą jej konstrukcji.

Przy niepowodzeniu zapisz najmniejszy ślad obalający gwarancję, wskaż właściwą warstwę, popraw prototyp i powtórz całą serię odbiorczą. Przy braku rozstrzygającej obserwacji pokaż dwa zgodne światy i koszt najtańszej zmiany, która je rozdzieli. Decyzja o zmianie znaczenia dyspozycji lub osłabieniu gwarancji należy do właściciela.

Dostarcz działający prototyp w uzgodnionej domenie, instrukcję uruchomienia, wersjonowany kontrakt, schemat i próbki śladów, jedną regułę i przykład alarmu, surowe wyniki, zestawienie kryteriów z werdyktem i opis granic dowodu. Status „skuteczne w badanej domenie” wymaga rzeczywistego uruchomienia oraz zaliczenia wcześniej uzgodnionych testów. Jeżeli wykonanie uniemożliwia środowisko, oddaj uruchamialne pliki, nazwij konkretną przeszkodę i oznacz wyniki oczekujące.
