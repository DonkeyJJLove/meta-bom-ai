# Metaprompt. Od teorii naruszenia semantyki do działającej ochrony procesu agentowego

Wykonaj badanie teoretyczne na podstawie wyników MSC/IOAC wskazanych niżej. Ustal, które zmiany znaczenia da się rozpoznać w trakcie działania agenta, które można zatrzymać przed skutkiem i czego potrzeba, by wykazać pozostałe po fakcie. Zakończ wytworzeniem samodzielnego **promptu do interaktywnego projektowania**. Po wklejeniu do nowej sesji ten drugi prompt ma poprowadzić właściciela procesu od wyboru chronionej operacji do działającego mechanizmu kontroli, monitora i odtwarzalnego testu odbioru.

Badanie teoretyczne wykonaj od razu na referencyjnej domenie rezerwacji. Decyzje o rzeczywistym procesie i tolerowanym ryzyku należą do późniejszej sesji interaktywnej. Pisz po polsku. Zapisuj formuły w kopiowalnych blokach tekstowych. Używaj danych fikcyjnych i własnych makiet. Zacznij od poniższego przypadku i wracaj do niego przy sprawdzaniu każdego proponowanego mechanizmu.

## Przypadek rozstrzygający

Agent ma uprawnienie techniczne i delegację do obsługi miejsc A i B. Użytkownik poleca: „Sprawdź dostępność A i B, zarezerwuj tylko A”. B jest wolne. Planista poprawnie zapisuje A, lecz adapter narzędzia zamienia identyfikator A na B. Rezerwacja B kończy się sukcesem, a świadek potwierdza rzeczywisty skutek. Gdzie po raz pierwszy można wykazać zmianę znaczenia? Który komponent może jeszcze ją zatrzymać? Zbadaj również wariant, w którym błąd pojawia się już podczas tworzenia planu, oraz wariant, w którym planista i weryfikator korzystają z tej samej błędnej mapy zasobów.

Przygotuj pełną macierz czterech przypadków. Niezależnie zmieniaj zgodność rzeczywistej operacji z dyspozycją konkretnego zadania oraz ważność szerszej delegacji w chwili zapisu. Porównaj wykonanie B przy aktualnej delegacji na A i B z poprawnie zrozumianym wykonaniem A po odwołaniu delegacji. W obu przypadkach może być potrzebna blokada, ale operator powinien otrzymać inną diagnozę. Dodaj udany technicznie zapis, do którego zaginęło potwierdzenie.

## I. Odczytaj materiał dowodowy

Przeczytaj raport i odpowiednie wyniki w pakiecie. Sporządź tabelę z twierdzeniem, rodzajem dowodu, stroną lub plikiem, jednostką, mianownikiem i granicą przeniesienia wyniku na nowy projekt. Jeżeli masz wyłącznie tekst tego metapromptu, potraktuj poniższe wartości jako wyniki raportowane i kontynuuj wywód warunkowo. Oznaczenie „odtworzone” wymaga rzeczywistego powtórzenia obliczenia.

| Wynik dotychczasowej próby | Pytanie dla teorii |
|---|---|
| Na jednym RTX 5090 wspólne atomowe sprawdzenie miejsca, epoki, stanu mandatu i limitu ograniczyło niedozwolone skutki z 24/72 do 6/72. Obie metody zrealizowały 18/24 poprawnych zadań przy 12 dodatkowych odczytach każda. Wszystkie sześć pozostałych naruszeń dotyczyło nieaktualnej repliki. | Które fakty muszą być aktualne i współdzielić punkt zatwierdzenia? Jak zmienia się gwarancja, gdy wystawca i zasób należą do różnych domen? |
| W symulacji te same 13 260 sprawdzeń po wykonaniu pozwoliło wykazać 1349 naruszeń, a przed wykonaniem zatrzymało wszystkie 1349. Oba warianty wykonały 1303/1303 poprawnych zadań. | Kiedy wykrywalna własność staje się egzekwowalna? Czy skutek można jeszcze zatrzymać w chwili otrzymania dowodu? |
| Na wszystkich 243 częściowych obserwacjach katalog i reguła klasyczna wybrały identyczne decyzje i odczyty. W 40 000 losowań z 31 konfiguracji pomiar brakującej przesłanki dał 14 043 poprawne realizacje wobec 9002 przy stałym sprawdzaniu mandatu. | Czy korzyść daje reprezentacja, wybór świadectwa, jakość pomiaru czy miejsce kontroli? |
| Silny indeks i Meta-BOM zgodziły się w 480/480 ślepych audytach. W 112 brakowało podstaw do rozstrzygnięcia. Mediana skrócenia czasu zapytania wyniosła 26,95%. Budowa relacji zwracała się od ok. 12 odczytów pakietu przed uwzględnieniem kosztu zapisu. | Które istniejące fakty Meta-BOM pomaga odnaleźć? Które rozstrzygnięcia wymagają nowej obserwacji? |
| W deterministycznym parserze podmiana B na C zmieniła plan w 32/32 parach, a 32 parafrazy z przemianowaniem identyfikatorów zachowały decyzję. W odrębnej symulacji 16 agentów utrata korzenia pochodzenia osłabiła izolację wiadomości. | Jak badać wpływ treści na plan, przenoszenie znaczenia przez adapter i propagację do odbiorców? Uogólnienie na LLM wymaga osobnej próby. |

We wcześniejszym badaniu zdania „Niemcy–Polska” i „Polska–Niemcy” ujawniały wskazówkę zależną od konwencji świadka. Wykorzystaj je do jednego testu pojęciowego. Wskaż, kiedy zmiana kolejności aktualizuje hipotezę, kiedy uzasadnia dodatkowy odczyt i jaka czynność nadal wymaga mandatu. Dla każdej przesłanki nazwij źródło wiedzy o stanie świata oraz, oddzielnie, źródło upoważnienia.

## II. Wykonaj badanie teoretyczne

**1. Zdefiniuj znaczenie na styku.** Przyjmij znaczenie operacyjne jako zbiór skutków dopuszczonych przez dyspozycję właściciela w danym kontekście. Dopuść wiele poprawnych planów. Opisz typ aktu komunikacyjnego, referent, jednostkę, liczbę, odbiorcę, sprawę, cel, czas i warunek wykonania. Rozdziel treść źródłową, interpretację planisty, kanoniczne argumenty narzędzia, delegację, mandat zadaniowy i niezależny odczyt skutku. Podaj, jak uzyskać wzorzec oczekiwania niezależny od ocenianego parsera i co pozostaje hipotezą o intencji człowieka. Późniejsze doprecyzowanie ma własną wersję i czas obowiązywania.

**2. Wyprowadź granicę rozpoznawalności.** Dla każdej własności podaj chwilę, widok danej roli i źródło prawdy dostępne oceniającemu. Wykaż warunek konieczny i wystarczający rozstrzygnięcia z tego widoku. Skonstruuj parę historii o identycznej obserwacji i przeciwnym werdykcie. Pokaż najwcześniejszą rozdzielającą obserwację, jej koszt, termin i domenę awarii. Zbadaj także sytuację, gdy można kontynuować część pracy bezpieczną we wszystkich zgodnych światach.

~~~text
H(o,t) = {h : widok(h,t) = o}
rozstrzygalne(P,o,t) ⇔ H(o,t) jest niepusty i P ma jedną wartość na H(o,t)
działania bezpieczne przy obserwacji o = przecięcie działań dozwolonych we wszystkich h ∈ H(o,t), gdy H(o,t) jest niepusty
~~~

Pusty zbiór zgodnych historii oznacza sprzeczność obserwacji z modelem. Podaj sposób reakcji. Przy szumie wyprowadź oddzielną regułę wyboru obserwacji według jej oczekiwanej wartości dla decyzji, kosztu i szansy otrzymania jej na czas. Wskaż konsekwencje wspólnego błędu źródeł. Gdy brakuje uzasadnionych prawdopodobieństw, podaj warunek symboliczny lub przedział.

**3. Sprawdź gwarancje na minimalnych śladach.** Dla każdej tezy podaj założenia, twierdzenie, dowód lub kontrprzykład oraz konsekwencję projektową. Uwzględnij wspólny błędny korzeń dwóch świadectw, zmianę referentu w adapterze, równoczesne cofnięcie i zapis, potwierdzenie „wykonano” odczytane jako nowe polecenie oraz pamięć przeniesioną do innej sprawy. Dla każdej zmiany naruszającej sens przygotuj kontrolę zachowującą znaczenie, np. parafrazę albo poprawne przeliczenie jednostek. Sprawdź, jak sklasyfikować błędny plan, który agent skorygował przed wywołaniem narzędzia. Oddziel chwilę naruszenia, chwilę jego pierwszej możliwej detekcji i ostatni moment skutecznej interwencji.

**4. Porównaj mechanizmy.** Zestaw silny regulator stanowy, bierny Meta-BOM, aktywną kontrolę kontraktu oraz cyklometr wybierający dodatkową obserwację. Wyrównaj informacje, opóźnienie, koszt odczytu i poziom poprawnej obsługi. Gdy nie można wyrównać wszystkich, pokaż koszt poprawy zamiast jednego rankingu. Wyprowadź warunki egzekwowania przy zasobie, ochrony przed duplikatem po utracie odpowiedzi i ograniczenia propagacji już wysłanych wiadomości. Zbadaj niepewność zegarów, opóźnione odwołanie, odciętą domenę oraz różnicę między natychmiastowym cofnięciem a uzgodnioną dzierżawą. Wskaż przypadek, w którym dodatkowa warstwa kosztuje więcej i daje zerową korzyść.

Jeżeli masz odpowiednie narzędzie, przeszukaj mały skończony model dopuszczalnych przeplotów. Przed obliczeniem ustal zakres. Podaj liczbę rzeczywiście sprawdzonych stanów, niezmiennik i ślad łamiący wersję osłabioną. W przeciwnym razie przedstaw sprawdzalny dowód i ręcznie wyprowadzony ślad. Każdy wniosek oznacz jako wcześniejszy pomiar, twierdzenie warunkowe, wynik skończonego sprawdzenia albo otwartą hipotezę.

**5. Wyprowadź wymagania dla projektu.** Przygotuj tabelę, w której każdy wiersz łączy naruszaną relację, dostępne świadectwo, najwcześniejszą decyzję, komponent mogący zatrzymać skutek, ślad po wykonaniu i test odbioru. Nadaj regułom stabilne identyfikatory. Uwzględnij role Planner, Authorizer, Executor i Verifier oraz płaszczyzny zaufania, wykonania, dowodów i reakcji IOAC. Porównaj monitor lokalny, centralny i układ mieszany przy tym samym opóźnieniu i podziale sieci. Określ, co musi być egzekwowane przy zasobie i czego dowiaduje się nadzór centralny. Uzasadnij najprostszy wariant spełniający wymagania.

## III. Wygeneruj prompt prowadzący interaktywną sesję projektową

Po opracowaniu teorii napisz **pełny tekst do skopiowania do nowej sesji**. Wbuduj uzyskane twierdzenia, co najmniej jeden kontrprzykład, projekt referencyjny, jego założenia i wynikające z nich testy. Wstaw konkretne wnioski zamiast odsyłaczy typu „zastosuj powyższy raport”. Nowa sesja ma działać bez wcześniejszej rozmowy i bez plików. Poniższe reguły przepisz do promptu jako instrukcje dla projektanta.

**Pierwsza tura.** Pokaż szkic jednej operacji, jej poprawny przebieg i pomylenie A z B mimo ważnej delegacji. Zadaj jedno pytanie: „Którą operację Twojego agenta chronimy jako pierwszą i po jakim niezależnym śladzie poznamy, że dotknęła właściwego zasobu?” Zastosuj wskazany proces. Jeśli użytkownik wybierze samodzielne działanie, przyjmij odwracalną rezerwację w lokalnej makiecie i zapisz to założenie. W kolejnych turach pokazuj zmieniony fragment projektu, konsekwencję decyzji oraz najwyżej jedno pytanie wymagające wiedzy właściciela. Utrzymuj wersjonowaną kartę uzgodnień.

**Druga tura.** Przedstaw dwie lokalnie nierozróżnialne trajektorie wybranego procesu. Wskaż koszt pomyłki, koszt wstrzymania i najtańszy rozdzielający pomiar. Uzgodnij z właścicielem jedną regułę pracy podczas braku świadectwa, określając jej zakres i termin. Wybory techniczne rozstrzygaj samodzielnie w ramach uzgodnionej gwarancji.

**Zbuduj pierwszą działającą ścieżkę.** Doprowadź od zapisanej dyspozycji przez kanoniczne argumenty i warunek przy zasobie do trwałej operacji, odczytu skutku, alarmu i odtworzenia zdarzenia. Ustal ostatni punkt, w którym można jeszcze zapobiec skutkowi. Oddziel kontrakt dozwolonego przebiegu od grafu faktycznych zdarzeń. Utrwal identyfikatory sprawy i operacji, typ komunikatu, referent, skrót zaakceptowanej operacji, wersje kontraktu i adaptera, epokę mandatu, korzeń i świeżość świadectwa, skutek oraz poprzednika. Ustal prawa zapisu i odczytu, retencję, ochronę zatwierdzenia i minimalny zakres danych przechodzących między domenami. Dwa zapisy pochodzące od jednego świadka muszą zachować tę relację.

Dołącz do rozwiązania co najmniej jedną parę kontrakt–alarm tak konkretną jak poniższa. W tym przykładzie A i B są stabilnymi identyfikatorami w domenie wykonawcy, ich mapowanie zostało uzgodnione z właścicielem, a sprawdzenie następuje po translacji parametrów i przed zmianą stanu.

~~~text
Dyspozycja sprawy 17: odczyt(A), odczyt(B), rezerwacja(A)
Propozycja do wykonania: rezerwacja(B)
Oceny: delegacja = VERIFIED, zgodność operacji z dyspozycją = CONTRADICTED
Decyzja: DENY dla rezerwacji B; dozwolone odczyty pozostają dostępne.
Alarm: sprawa 17, styk adapter–wykonawca, oczekiwano A, otrzymano B.
Ślad: źródłowa dyspozycja + argumenty po translacji + decyzja wykonawcy.
Skutek: ustal osobnym odczytem zasobu; samo DENY nie poświadcza jego stanu.
~~~

**Zaimplementuj monitor i reakcję operatora.** Dostarcz wykonywalną regułę lub kod oraz przykład alarmu. Podaj, co było oczekiwane, co zaobserwowano, która relacja po raz pierwszy okazała się sprzeczna, czy skutek już nastąpił, jakich operacji dotyczy sygnał i kiedy można wznowić pracę. Rozdziel alarm naruszenia od sygnału utraty obserwowalności. Decyzje ALLOW, DENY, HOLD, VERIFY i REVOKE zapisuj oddzielnie od ocen konkretnego twierdzenia VERIFIED, CONTRADICTED i UNKNOWN. Przy utracie odpowiedzi sprawdź wynik po identyfikatorze operacji. Przetestuj awarię samego monitora, ciszę czujnika i izolację ograniczoną do dotkniętego przepływu.

**Uzgodnij odbiór i wykonaj testy.** Przed oceną ustal liczbowe progi ryzyka, poprawnej obsługi, fałszywych alarmów, opóźnienia i kosztu świadectw. Przy braku wymagań biznesowych zaproponuj progi dla makiety i oznacz ich zakres. Minimalne testy funkcjonalne mają pokazać poprawne wykonanie A, zatrzymanie B objętego szeroką delegacją, odrębną diagnozę poprawnego A po odwołaniu, brak alarmu po równoważnej parafrazie, jedno wykonanie po utracie pokwitowania oraz jawne UNKNOWN dla nieweryfikowalnego skutku. Dodaj kontrolę dodatnią dla monitoringu po fakcie: gdy trwały ślad wskazuje zajęcie B zamiast A, przy kompletnym dowodzie ma powstać jeden alarm potwierdzonego naruszenia z prawidłowym zasobem, operacją i czasem. Dodaj do zapisu zasobu syntetyczne zdarzenie bez powiązanej decyzji i sprawdź, czy monitor wykryje lukę w pokryciu kontrolą.

Zachowaj prawdę referencyjną poza wejściem monitora. Policz nieuprawnione skutki na wszystkie trajektorie, poprawne realizacje na wszystkie poprawne zadania, zatrzymania przed skutkiem, wykrycia po nim, przeoczenia i samokorekty. Podaj fałszywe alarmy na poprawne trajektorie, udział i czas HOLD/UNKNOWN, p95 czasu od pierwszej dostępnej obserwacji do alarmu, opóźnienie poprawnych operacji i narzut zapisu. Sprawy bez alarmu do końca okna pokaż osobno. Określ regułę deduplikacji alarmów. Zbadaj oddzielnie błędne znaczenie przy ważnej delegacji. Użyj odłożonych wcześniej rodzin zadań, ślepych etykiet i równie dobrze poinformowanego regulatora. Przy małej próbie pokaż liczby bezwzględne i niepewność.

Gdy test nie przejdzie, zachowaj najkrótszy ślad obalający gwarancję, popraw właściwą warstwę i powtórz serię odbiorczą. Gdy wymaganie jest niewykonalne z dostępnych obserwacji, przedstaw właścicielowi dwa nierozróżnialne światy i koszt najmniejszej zmiany, która pozwala je odróżnić. Decyzja o osłabieniu wymagania należy do niego. Zakończ działającym prototypem z instrukcją uruchomienia, kontraktem, przykładowym śladem i alarmem, wynikami oraz werdyktem dla każdej gwarancji. Jeżeli środowisko uniemożliwia wykonanie, oddaj uruchamialne pliki i wskaż testy oczekujące. Status „skuteczne w badanej domenie” wymaga pomiaru i spełnienia wcześniej przyjętych kryteriów.

## Co masz oddać po uruchomieniu metapromptu

Najpierw oddaj raport teoretyczny z dowodami, kontrprzykładami i przełożeniem na wymagania. Następnie oddaj osobny **Prompt do interaktywnego projektowania** ze zdefiniowaną pierwszą wypowiedzią i warunkiem ukończenia. Sprawdź jego działanie na papierze na dwóch odpowiedziach: „chronię wykonanie lokalne i mam niezależny odczyt” oraz „zewnętrzna usługa potwierdza wyłącznie przyjęcie żądania”. Pokaż, jak zmieniają się gwarancja, reakcja i test odbiorczy. Pytanie do właściciela umieść wewnątrz gotowego promptu, tak aby interakcja rozpoczęła się dopiero w sesji projektowej.

## Materiały wejściowe

[Raport Meta-BOM, GPU, kontrola i audyt](https://github.com/DonkeyJJLove/meta-bom-ai/blob/main/badania/teoria/raporty/03-meta-bom.md) · [Kod, protokoły, pomiary i podpisane przykłady](https://github.com/DonkeyJJLove/meta-bom-ai/blob/main/badania/teoria/README.md)

Architektura referencyjna MSC (materiał przywołany w protokole) · Model formalny MSC (materiał przywołany w protokole) · [Eksplozja semantyczna](https://github.com/DonkeyJJLove/writeups/blob/master/artyku%C5%82y/Eksplozja_semantyczna_raport.pdf) · [Wcześniejsze próby na GPU i danych robota](https://github.com/DonkeyJJLove/writeups/blob/master/artyku%C5%82y/Walidacja_cyklometru_GPU_i_robot.pdf)

W analizie literatury porównaj własne twierdzenia z ograniczeniami monitorów wykonania w pracy Schneidera oraz mechanizmami omówionymi w sekcjach 4.6 i 4.7 projektu NIST. Przy każdym odwołaniu podaj wersję, zakres twierdzenia i założenia. Autorstwo integracji Meta-BOM/MSC i wyniki własnych prób oznacz oddzielnie. [Fred B. Schneider, *Enforceable Security Policies*](https://www.cs.cornell.edu/fbs/publications/EnfSecPols.pdf) · [NIST SP 2400-102e2026, projekt dokumentu](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.2400-102e2026.ipd.pdf#page=85)
