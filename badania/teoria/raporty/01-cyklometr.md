# Eksplozja semantyczna i granice obserwowalności

Raport badawczy • Kryptologika • 28 listopada 2026

# Wynik badania

**Na dwóch milionach prób katalog relacji poprawnie rozpoznał stan w 65,78% przypadków. Po dodaniu bieżącego pomiaru osiągnął 80,43%. Klasyczny regulator stanowy z tym samym pomiarem osiągnął dokładnie ten sam wynik.** Zmiana o 14,65 punktu procentowego mierzy wartość informacji w badanym świecie. Wynik daje podstawę do projektowania weryfikatora środowiska. Nie dostarcza empirycznego argumentu za koniecznością nowej teorii obliczeń.

| Porównanie | Wynik | Co rozstrzyga |
|---|---|---|
| Te same zdania o meczu, przeciwna kolejność stron | 8 stadionów dla A, 2 dla B przy transmisji na żywo i zgodności kolejności z protokołem | Konwencja oraz archiwum zawężają stan. Na neutralnym terenie pierwsza drużyna może grać poza swoim krajem. |
| Dodatkowy pomiar przy tym samym pokryciu 80% | Błąd wśród rozstrzygnięć 31,99% → 15,52% | W symulatorze poprawę zachowano przy jednakowym udziale wstrzymanych decyzji. |
| Równy dostęp do relacji, kontekstu i pomiaru | Cyklometr i klasyczna tablica stanów mają identyczne prognozy na wszystkich 2 mln testów | Dla tej przestrzeni cech oba sposoby kodowania są równoważne. |
| Czujnik, który niejawnie kopiuje pierwszą wskazówkę | Przy pokryciu 80% fałszywe zgody wzrosły do 26,88% wśród wszystkich niedopuszczalnych przypadków, wobec 25,76% bez czujnika | Znana nazwa źródła i pewność modelu nie wystarczają, gdy zmienia się mechanizm pomiaru. |
| Jedno błędne zgłoszenie w sieci | Średnio 21,74 dodatkowej niedozwolonej operacji na pierścieniu i 67,76 na torusie w 12 taktach | Konsekwencje zależą od tego, czy sąsiedzi traktują dowód wykonania jako zgodę na powtórzenie. |

Przedział 95% dla głównej poprawy wyniósł od 14,586 do 14,714 p.p. Dodatkowy pomiar skorygował 387 317 decyzji i zepsuł 94 317. Obie liczby dotyczą tych samych par stanów. W 200 warunkach po 10 000 prób przeprowadzono dokładne testy sparowane i korektę Holma. Konfiguracje obejmują osiem zastosowań wspólnego generatora. Osobny test ośmiu odmiennych reguł świata objął 492 stany testowe i potwierdził znaczenie zachowania ról przy innych mechanizmach generowania skutku.

**Eksperyment z telewizorem pokazuje granicę wnioskowania.** Dla samych seniorskich drużyn mężczyzn i przy założeniu transmisji na żywo archiwa wskazują Frankfurt nad Menem po zdaniu „Niemcy – Polska” oraz Warszawę po zdaniu „Polska – Niemcy”. Dodanie seniorek i młodzieży rozszerza oba zbiory kandydatów. Dopuszczenie retransmisji sprawia, że piątek dotyczy daty oglądania. Z żadnego z tych zdań nie odtworzymy samych pikseli obrazu ani adresu lokalu.

Badanie łączy dokładne dowody, weryfikację archiwalną i eksperymenty syntetyczne. Źródła obejmują prace historyczne i literaturę dostępną do 28 listopada 2026 r. Dostarczono implementacje Python i C#, 12 rodzin mutacji oraz pełne wyniki ilościowe. Wykonanie zweryfikowano w Pythonie. Kompilacja C# i działanie w rzeczywistej infrastrukturze pozostają otwarte.

# Telewizor w lokalu. Co mówi kolejność nazw drużyn?

**Status — potwierdzony eksperymentalnie w zamkniętym archiwum. Tożsamość meczu oglądanego w lokalu pozostaje nierozstrzygnięta.** Wśród seniorskich reprezentacji mężczyzn kolejność „Niemcy – Polska” prowadzi do jednego piątkowego kandydata w badanym okresie, a „Polska – Niemcy” do drugiego. Pierwszy mecz rozegrano we Frankfurcie nad Menem, drugi w Warszawie. Po uwzględnieniu dwóch kategorii młodzieżowych mężczyzn i seniorek te same zdania wskazują odpowiednio osiem i dwa stadiony. Białystok jest szczególnie istotnym kontrprzykładem dla wyłączności Warszawy. Dla Białegostoku istnieje także archiwalne potwierdzenie transmisji telewizyjnej [S8].

![Dwa możliwe ekrany przy założeniu transmisji na żywo i seniorskich reprezentacji mężczyzn.](stadia/ekrany.png)

## Jednostka obserwacji i dobór

Przyjęto piłkę nożną na stadionie. Samo słowo „mecz” dopuszcza inne dyscypliny. Przejrzano cztery formalnie określone indeksy par drużyn DFB [S1–S4]. W okresie od 1 stycznia 2000 do 28 listopada 2026 r. zawierają 42 pozycje. Mecz męskich U20 z 31 sierpnia 2011 r. ma dwa wpisy o tej samej dacie, stronach i wyniku 4:2. Po scaleniu pozostało 41 spotkań, w tym 8 seniorów, 3 seniorek, 7 męskich U21 i 23 męskich U20. Do rankingów przyjęto dziesięć spotkań rozegranych w piątek według miejscowej daty, a nominację gospodarza odczytano z pierwszej pozycji w protokole. Scalenie duplikatu nie wpływa na piątki. Pełny ekstrakt, dane po scaleniu i kod obliczeń dołączono do pakietu. Puste pole stadionu w starszej karcie spoza piątków oznacza brak ustalenia w tej karcie.

Rozkład referencyjny losuje równomiernie spotkanie spośród zakwalifikowanych rekordów. Opisuje zawartość tych indeksów. Z rozkładu oglądalności transmisji w lokalach pochodziłaby inna próba. Do jej oszacowania potrzebne byłyby m.in. rozkład dat wizyt, program nadawcy, dostępność nagrań, zainteresowanie kategoriami i wiarygodność przytaczanej kolejności. Inne kadry, rozgrywki klubowe, sporty, okres przed 2000 r. i nieujęte w indeksach spotkania pozostają poza populacją archiwalną tego eksperymentu. Nie przeprowadzono kompletnej kwerendy programów telewizyjnych dla wszystkich 41 spotkań.

## Dwa rankingi warunkowe

Każdy ranking policzono oddzielnie przez filtrowanie zdarzeń zgodnych z danym komunikatem. W obu założono piątkową transmisję na żywo i zgodność słów widza z kolejnością w protokole. W obrębie remisu pozycje uporządkowano datą od najnowszej, co nie zmienia udziałów.

| Ranga w A, „Niemcy – Polska” | Stadion i miasto | Piątek | Reprezentacja i rozgrywki | Wynik | Udział zdarzeń A |
|---|---|---|---|---|---|
| 1 ex aequo | Arena St.Gallen / Kybunpark, St. Gallen (Szwajcaria) | 04.07.2025 | Seniorki, faza grupowa ME, teren neutralny | 2:0 | 1/8 |
| 1 ex aequo | Wersestadion, Ahlen | 11.10.2024 | Męska U20, cykl spotkań międzynarodowych | 3:1 | 1/8 |
| 1 ex aequo | Ostseestadion, Rostock | 31.05.2024 | Seniorki, eliminacje ME | 4:1 | 1/8 |
| 1 ex aequo | Alpenbauer Sportpark, Unterhaching | 23.09.2022 | Męska U20, cykl spotkań międzynarodowych | 2:1 | 1/8 |
| 1 ex aequo | WIRmachenDRUCK Arena, Großaspach | 12.11.2021 | Męska U21, eliminacje ME | 0:4 | 1/8 |
| 1 ex aequo | Commerzbank-Arena, Frankfurt nad Menem | 04.09.2015 | Seniorzy, eliminacje ME | 3:1 | 1/8 |
| 1 ex aequo | Ernst-Abbe-Sportfeld, Jena | 27.03.2015 | Męska U20, cykl spotkań międzynarodowych | 1:2 | 1/8 |
| 1 ex aequo | Geberit-Arena, Pfullendorf | 06.09.2013 | Męska U20, cykl spotkań międzynarodowych | 2:0 | 1/8 |

| Ranga w B, „Polska – Niemcy” | Stadion i miasto | Piątek | Reprezentacja i rozgrywki | Wynik | Udział zdarzeń B |
|---|---|---|---|---|---|
| 1 ex aequo | Chorten Arena, Białystok | 13.11.2026 | Męska U20, Elite League | 1:2 | 1/2 |
| 1 ex aequo | PGE Narodowy, Warszawa | 16.06.2023 | Seniorzy, mecz towarzyski | 1:0 | 1/2 |

W A siedem z ośmiu meczów odbyło się w Niemczech, ósmy w Szwajcarii. W B oba odbyły się w Polsce. W szwajcarskim meczu Niemcy figurowały jako pierwsza drużyna na neutralnym terenie. Sama kolejność pozwala zatem wnioskować o rolach formalnych, podczas gdy ustalenie kraju rozgrywania wymaga znajomości zawodów. Ograniczenie do seniorów obu płci daje w A Frankfurt, Rostock i St. Gallen po jednym zdarzeniu, w B pozostaje Warszawa. Ograniczenie do seniorów mężczyzn daje wyłącznie Frankfurt i Warszawę. W żadnym z czterech indeksów piątkowy mecz tej pary nie przypadł na 27 listopada 2026 r., czyli ostatni piątek przed zamknięciem badania. Zwrot „w piątek” bez daty pozostawia wybór między wieloma piątkami.

## Ile informacji wnosi mutacja?

Przed odczytaniem kolejności wszystkie dziesięć piątkowych stadionów ma masę 1/10 w określonym powyżej rozkładzie zdarzeń. Po odczytaniu A masa 1/8 przypada na każdy z ośmiu obiektów, po B masa 1/2 przypada na każdy z dwóch. Entropia początkowa wynosi 3,3219 bita, po A wynosi 3 bity, a po B 1 bit. Redukcja uśredniona po naturalnym udziale archiwalnych A i B wynosi 0,7219 bita. Dywergencja Jensena–Shannona, obliczona dla dwóch rozkładów z równymi wagami porównawczymi, wynosi 1 bit, ponieważ ich nośniki są rozłączne. Nie ma sprzeczności między tymi wielkościami. Pierwsza stosuje proporcje 8:2, druga 1:1. Odległość mutacji to jedna zamiana sąsiedniej pary nazw w reprezentacji uporządkowanej. W tym doborze jednostki amplifikacja wynosi 1 bit JSD na zamianę. Fizyczny stadion i przeszły przebieg zdarzenia nie ulegają zmianie. Zmienia się rozkład wiedzy obserwatora.

W teście wrażliwości q oznacza założoną szansę, że widz zachował kolejność w protokole. Błąd polega na zamianie nazw, jednakowo w obu kierunkach. Przy q = 0,50 dywergencja między A i B wynosi 0. Przy q = 0,65, 0,80, 0,95 i 1,00 wynosi odpowiednio 0,0429, 0,1933, 0,5979 i 1,0000 bita. Są to wartości modelowe obliczone na prawdziwym archiwum. Parametru q nie mierzono na wypowiedziach kibiców. Przy przypadkowej kolejności znika cały efekt, co ustanawia kontrolę negatywną.

## Co zmienia retransmisja?

Przy odtworzeniu wideo piątek ogranicza dzień oglądania. Eliminowanie spotkań na podstawie dnia rozegrania mogłoby wówczas usunąć prawdziwe zdarzenie. Dla samych seniorów mężczyzn po zniesieniu filtra dnia A dopuszcza po jednym meczu w Dortmundzie, Klagenfurcie, Hamburgu, Frankfurcie i Saint-Denis. B obejmuje dwa mecze w Warszawie (2014 i 2023) i jeden w Gdańsku (2011). Udziały 2/3 i 1/3 dla B dotyczą losowania z meczów tego katalogu przy swobodnym wyborze dnia. Częstości odtworzeń nie zostały zmierzone. PZPN ogłosił na 14 marca 2020 r. sobotnią powtórkę całego meczu Polska – Niemcy rozegranego 11 października 2014 r. Pokazuje to rzeczywistą drogę od zdarzenia do późniejszej emisji. Ten dokument nie stwierdza, że powtórkę pokazano w piątek [S9]. Przy nieznanej mieszaninie transmisji na żywo i powtórek ogólne prawdopodobieństwo dla lokalu jest nierozpoznane.

## Obraz, miejsce i decyzja

| Warstwa | Co ustalono | Czego potrzebowałaby dalsza rekonstrukcja |
|---|---|---|
| Wypowiedź widza | Relacja o pobycie w lokalu, wspólnym oglądaniu i piątku. W zapisie A i B występują te same dwie nazwy w odmiennej kolejności | Data kalendarzowa, dyscyplina, kategoria, stosowana konwencja |
| Relacje i archiwum | Pierwszy i drugi uczestnik są jawni. Konwencja łączy ich z rolą nominalnego gospodarza i gościa. Karta wydarzenia podaje miejsce, wynik, czas i rodzaj zawodów | Potwierdzenie, że widz użył tej konwencji i oglądał zidentyfikowany mecz |
| Obraz emisji | Plansze w ilustracji pokazują możliwe wyniki końcowe dwóch spotkań męskich. Na wcześniejszym etapie meczu widniałby inny lub ten sam wynik zależnie od minuty | Klatka z transmisji, zegar, układ grafiki stacji, typ materiału, metadane emisji |
| Architektura i infrastruktura | Np. operator warszawskiego stadionu dokumentuje biało-czerwoną elewację oraz czerwone i srebrne siedziska. Ujęcie zewnętrzne może rozróżniać obiekty lepiej niż zbliżenie murawy [S10] | Ujęcie obejmujące cechę rozróżniającą oraz niezależny materiał porównawczy |
| Publiczność i organizacja | DFB podaje 48 500 widzów we Frankfurcie w 2015 r. i 57 098 w Warszawie w 2023 r. W turystyce stadionowej ta identyfikacja zmienia adres i plan dojazdu. Arena i rozgrywki zawężają możliwego organizatora | Zawartość widocznej trybuny, trasa kibica lub właściwy podział ról między organizatorem rozgrywek, federacją i operatorem wymagają osobnych dowodów |
| Widz i lokal | Kraj organizacji meczu nie określa kraju oglądania. Ten sam sygnał może dotrzeć do lokali w różnych państwach | Informacja niezależnie związana z lokalem, np. potwierdzona rezerwacja lub lokalna ramówka i identyfikacja odbiornika |

Kolejność „Niemcy – Polska” jest cechą relacyjną głównego kanału tekstowego. Przykładem dodatkowej obserwacji jest fragment obrazu dostarczony niezależnie od wypowiedzi. Archiwum dostarcza kontekstu. Jeżeli ramówka, tekst i podpis kadru powielają ten sam błędny rekord, ich wspólne pochodzenie trzeba uwzględnić w modelu. Wysłanie zespołu do stadionu tylko na podstawie pierwszej nazwy może skończyć się wyborem niewłaściwego kraju. Przy niskim koszcie pozyskania daty i wysokim koszcie przejazdu wartość takiej obserwacji można ocenić przed decyzją. Przykład sprawdza granice reprezentacji i obserwowalności. Całe wnioskowanie wraz z testem wrażliwości zostało wykonane zwykłym programem.



# Co można odtworzyć z obserwacji

**Dowiedziony formalnie.** Można autoryzować właściwe działanie bez dokładnej rekonstrukcji świata, jeśli wszystkie światy zgodne z obserwacją wymagają tej samej decyzji. Można również bezbłędnie obliczyć najbardziej prawdopodobny stan i pomylić się co do rzeczywistego przypadku. Te dwa fakty określają, jaką informację powinien zdobyć regulator.

## Stan, pomiar, zapis i skutek

Niech S oznacza rzeczywisty stan w chwili odniesienia, X treść komunikatu, Z dodatkowe obserwacje, K wiedzę kontekstową wraz z założeniami o wiarygodności źródeł, R relacje wydobyte z zapisu, M transformację komunikatu, A działanie, Y skutek, a P politykę określoną na świecie, historii i działaniu. Przez H rozumiemy entropię w bitach. Rozkład prawdopodobieństwa zapisujemy jako Pr, aby odróżnić go od polityki. W wersji bezszumowej X = F(S). W wersji ogólnej F jest kanałem stochastycznym uwzględniającym zachowanie autora. Dla relacji o oglądaniu meczu S może obejmować konkretne spotkanie, sposób emisji i konwencję językową świadka.

~~~text
X ∼ p(x | S,K)     Z = G(S) + ε     R = Φ(X,Z,K)     X′ = M(X)
p(s | x,z,k) ∝ p(x,z | s,k) p(s | k)     Ŝ ∈ argmax_s p(s | x,z,k)
A ∈ argmin_a E[L(a,S) | x,z,k]     Y ∼ p(y | do(A=a),S)
~~~

Addytywny szum jest jednym z modeli czujnika. Przy zanikach lub systematycznym błędzie stosuje się cały rozkład pomiaru. Rozbicie wspólnej wiarygodności na iloczyn wymaga warunkowej niezależności. Dwa logi wygenerowane przez ten sam wadliwy czujnik mogą dać tę samą informację. Estymacja punktowa MAP minimalizuje stratę 0–1 dla stanu. Przy asymetrycznych kosztach działanie optymalne może odpowiadać innej regule. Rozkład skutków pod działaniem wymaga modelu interwencji albo doświadczenia kontrolnego. Samo współwystępowanie sygnałów nie wyznacza kierunku przyczynowego.

**Warunek rekonstrukcji.** Dla deterministycznej obserwacji O(S) = (X,Z,K) dwa stany są równoważne, jeśli dają tę samą obserwację. Dokładny dekoder na całej dziedzinie istnieje wtedy i tylko wtedy, gdy każde niepuste włókno O ma jeden element. Dla celu T(S) warunek słabnie do stałości T na włóknie. W modelu dyskretnym z priorem prawie pewna rekonstrukcja jest równoważna H(S|O) = 0. Przy szumie rozkłady obserwacji o rozłącznych nośnikach umożliwiają rozróżnienie stanów z jednego odczytu. Dla miar ogólnych właściwym pojęciem jest wzajemna osobliwość. Różne, choć nakładające się rozkłady mogą identyfikować parametr w sensie statystycznym, pozostawiając niepewność po pojedynczym pomiarze. Powtarzane obserwacje pomagają tylko zgodnie z modelem zależności i trwałości stanu.

W ujęciu Hadamarda pytamy również o istnienie rozwiązania i jego stabilność względem szumu. Dobrze rozdzielone stany mogą być identyfikowalne, a bliskie obrazy różnych stanów mogą prowadzić do niestabilnej rekonstrukcji. Regularyzacja Tichonowa lub prior wybiera rozwiązanie dzięki ograniczeniu klasy dopuszczalnych stanów. Podanie tej przesłanki pozwala ocenić, ile wyniku pochodzi z obserwacji. Dla liniowego, bezszumowego modelu dyskretnego o znanych wejściach pełny rząd macierzy obserwowalności pozwala odtworzyć stan początkowy z historii pomiarów. Ten test nie przenosi się wprost na dowolną rozmowę lub agenta.

~~~text
s(t+1) = B s(t) + D u(t)     o(t) = C s(t)
rank([C; CB; …; CB^(n−1)]) = n
~~~

## Twierdzenie o decyzji na podstawie reprezentacji

Niech F prowadzi ze zbioru stanów do zbioru zapisów, a P przypisuje stanowi wymaganą decyzję. Istnieje funkcja V na obrazie F taka, że P = V ∘ F wtedy i tylko wtedy, gdy dla każdej pary stanów o tym samym zapisie decyzja jest taka sama. Jeśli V istnieje, z F(s₁) = F(s₂) otrzymujemy P(s₁) = V(F(s₁)) = V(F(s₂)) = P(s₂). W drugą stronę, każdemu osiągalnemu x przypisujemy wspólną wartość P stanów z F⁻¹(x). Stałość P zapewnia jednoznaczność. Poza obrazem F można wybrać dowolną decyzję z niepustego zbioru decyzji. To dowód konieczności i wystarczalności.

~~~text
s₁ = (10,20)     s₂ = (20,10)     F(u,v) = u+v     F(s₁) = F(s₂) = 30
P(u,v) = ALLOW, gdy u < v, w przeciwnym razie DENY
~~~

Ten sam argument obejmuje zachowany pełny komunikat. W dwóch światach monitor otrzymuje tę samą podpisaną deklarację o wolnym miejscu na półce. Podczas obsługi deklaracji miejsce może być już zajęte. Skrypt weryfikuje Ed25519 na tych samych bajtach w obu światach, wyprowadza tę samą decyzję z deklaracji, a następnie porównuje ją z polityką opartą na niezależnie ustalonym stanie. Zmiana choćby jednej spacji unieważnia podpis w kontroli. W osobnym sprawdzeniu algorytm przeszedł wszystkie 16 polityk na czterech parach bitów. Osiem daje się zrealizować po zsumowaniu bitów, osiem rozróżnia zderzające się pary. **Status świadków obliczeniowych: potwierdzony eksperymentalnie.**

Poprawna semantyka także nie wystarcza do zagwarantowania skutku. Niech w chwili autoryzacji interpretacja „wolne miejsce” będzie prawdziwa. Dwa procesy mogą zająć ostatnie miejsce, jeśli między weryfikacją i zapisem stan ulegnie zmianie. Kontrakt wymaga rezerwacji, atomowego sprawdzenia warunku albo odpowiedniej serializacji działań. Po wykonaniu monitor zestawia oczekiwany przyrost z niezależnym odczytem. Cofnięcie uprawnienia zapobiega kolejnym wykonaniom, a część już wykonanych skutków pozostaje nieodwracalna.

Niech η(x) oznacza prawdopodobieństwo, że poprawną decyzją jest ALLOW. Regulator dopuszczający z prawdopodobieństwem r po obserwacji x popełnia błąd z prawdopodobieństwem liniowym względem r. Minimum jest na końcu przedziału lub w całym przedziale w przypadku remisu. Przy jednakowo prawdopodobnych sprzecznych stanach błąd wymuszonej decyzji wynosi połowę, niezależnie od r. Dla stanów o różnych masach wybór klasy większościowej osiąga granicę. Dotyczy to klasyfikacji ze stratą 0–1. Gdy stany o kolidujących etykietach mają zerową miarę, warunek „dla wszystkich” może zawieść przy zerowym błędzie średnim.

~~~text
R(x,r) = r·(1−η(x)) + (1−r)·η(x)
R* = E[min(η(X), 1−η(X))]
~~~

## Ile informacji wnosi relacja

W transformacji „Niemcy–Polska” → „Polska–Niemcy” kolejność jest jawnie zakodowaną cechą kanału głównego. Model traktujący słowa jako zbiór odrzuca tę cechę. Czas niezależnej rejestracji, odczyt stanu urządzenia lub identyfikator dostawcy transmisji mogą stanowić dodatkowy kanał. Wybór archiwum, reguła „gospodarz pierwszy” i język kibica należą do K. Podmiana kolejności w relacji świadka zmienia stan wiedzy o przeszłości. Dopiero późniejsze działanie podjęte na tej podstawie może zmienić świat.

Dla jawnego kontrprzykładu weźmy niezależne uczciwe bity Z₁ i Z₂ oraz S = Z₁ XOR Z₂. Po poznaniu któregokolwiek pojedynczego bitu drugi nadal ma dwa równoprawdopodobne wyniki, zatem S zachowuje jeden bit niepewności. Para wyznacza S. Po zaszumieniu jednego bitu niezależnym odwróceniem z prawdopodobieństwem e wspólna informacja wynosi 1 − h₂(e). Enumeracja czterech stanów i kanału szumu dała dla e = 0, 0,10 i 0,50 odpowiednio 1,000, 0,531 i 0,000 bitu. Żaden pojedynczy kanał nie stał się w tych przypadkach informacyjny. **Status: dowiedziony formalnie i sprawdzony enumeracyjnie.**

~~~text
I(S;Z | X,K) = H(S | X,K) − H(S | X,Z,K)
I(S;Z₁,Z₂) = Red + Uniq₁ + Uniq₂ + Syn
I(S;Z₁) = Red + Uniq₁     I(S;Z₂) = Red + Uniq₂
I(S;Z₂ | Z₁) = Uniq₂ + Syn
~~~

Dla XOR z uczciwymi bitami cały jeden bit to synergia przy standardowych nieujemnych atomach PID. Dla Z₁ = Z₂ = S cały jeden bit jest redundantny, a dla Z₁ = S i niezależnego Z₂ jest unikalny dla Z₁. Poza tymi kontrolami rozkład na cztery atomy wymaga wyboru definicji redundancji. Informacja warunkowa sama nie identyfikuje synergii. Dla łańcucha S → (X,Z,K) → R nierówność przetwarzania danych daje I(S;R) ≤ I(S;X,Z,K). Wzrost trafności po powrocie od zbioru encji do ich relacji ujawnia informację zachowaną w pełnym zapisie. Jeśli K wnosi dane ze źródeł zewnętrznych, należy je wliczyć po stronie wejścia.

## Trzy mechanizmy wzrostu i miara amplifikacji

Liczba 2ⁿ − 1 dokładnie zlicza niepuste podzbiory n różnych elementów, gdy każdy podzbiór jest dopuszczalny. Liczba n! dokładnie zlicza linearyzacje bez ograniczeń dla odróżnialnych obiektów. Powtórzenia, częściowy porządek i symetrie redukują efektywną liczbę stanów. W regularnym drzewie o stałym rozgałęzieniu b i głębokości d jest bᵈ liści i (b^(d+1) − 1)/(b − 1) wszystkich węzłów dla b > 1. Graf zawierający połączenia gałęzi, blokady lub cykle ma inną liczbę odrębnych skutków. Te liczebności dotyczą przestrzeni kombinacji, możliwych wyjaśnień albo ścieżek działania zależnie od definicji węzła. Ustalenie, ile hipotez rozważa konkretny model, wymaga policzenia osiągalnych klas. Rozrost katalogu może zwiększać niepewność.

Dla dwóch posteriorów p i q na wspólnym zbiorze stanów mierzymy dywergencję Jensena–Shannona (JSD w bitach). Odległość edycyjna komunikatu dₓ liczy zamiany sąsiednich elementów lub inną zadeklarowaną jednostkę. Odległość grafową liczymy na grafach skierowanych z trwałymi identyfikatorami węzłów. Koszt usunięcia lub wstawienia krawędzi wynosi jeden. Bez zachowania etykiet odwrócone grafy dwóch węzłów byłyby izomorficzne. Dla przewidywanych skutków porównujemy rozkłady całkowitą wariacją (TV). Wynik wykonawczy zależy od jawnie wskazanej polityki działania i modelu środowiska.

~~~text
m = (p+q)/2     JSD₂(p,q) = [KL₂(p‖m) + KL₂(q‖m)]/2
α_JS = JSD₂(p,q)/dₓ     α_G = d_G(G,G′)/dₓ     α_Y = TV(p_Y,q_Y)/dₓ     dₓ > 0
ΔH = H(q) − H(p)     TV(p,q) = ½ Σ_s |p(s)−q(s)|
~~~

Przykład analityczny obejmuje dwie równe szanse bazowe oraz prawdopodobieństwo q, z którym mówiący podaje gospodarza jako pierwszego. Dodatkowych przesłanek brak. Po zamianie posterior (q,1−q) staje się (1−q,q). Jedna transpozycja usuwa jedną krawędź i dodaje inną, stąd d_G = 2. Przy dwóch rozłącznych skutkach przypisanych deterministycznie do dwóch stanów TV skutków równa się |2q−1|. Przy identycznym skutku obu stanów spada do zera. Parametr q jest tu założeniem analizy wrażliwości.

| q konwencji | JSD / transpozycję | Entropia po obserwacji | TV skutków przy rozłącznych skutkach |
|---|---:|---:|---:|
| 0,50 | 0,000 bitu | 1,000 bitu | 0,00 |
| 0,60 | 0,029 bitu | 0,971 bitu | 0,20 |
| 0,75 | 0,189 bitu | 0,811 bitu | 0,50 |
| 0,90 | 0,531 bitu | 0,469 bitu | 0,80 |
| 1,00 | 1,000 bitu | 0,000 bitu | 1,00 |

Dla każdej symetrycznej pary w tabeli ΔH = 0 pomimo przemieszczenia masy pomiędzy konkretnymi stanami. Przy q = 0,90 przekroczony zostaje zadany dla H2 próg 0,25 bitu, przy q = 0,50 sygnał całkowicie zanika. Z rozkładu niepewności można dowiedzieć się *czego* dotyczy zmiana przekonania, czego nie pokazuje sama różnica entropii.

## Granice maszyny liczącej

W artykule z 1936 r. Turing opisuje skończony zbiór konfiguracji wewnętrznych, obserwowany symbol taśmy i tablicę zachowań. Powszechna współczesna notacja δ poniżej jest równoważnym wariantem formalizmu, z alfabetem roboczym Γ obejmującym znak pusty i dopuszczalnymi ruchami D. Model pozwala obliczać nad zakodowanymi opisami znaczenia, niepewności i intencji. Dopasowanie takiego opisu do stanu magazynu wymaga określenia relacji pomiarowej. Składnia określa, które komunikaty są poprawne, semantyka przypisuje im odniesienie, a pragmatyka wiąże użycie wypowiedzi z intencją i działaniem.

~~~text
δ : Q × Γ ⇀ Q × Γ × D
~~~

| Model | Co można osiągnąć | Co trzeba ustalić poza samą regułą przejścia |
|---|---|---|
| Deterministyczny | Wyliczenie konsekwencji zakodowanego opisu, także dokładnego posterioru skończonego modelu | Pochodzenie opisu, odniesienie symboli i przydatność modelu |
| Probabilistyczny | Próbkowanie i ograniczanie kosztu estymacji | Źródło losowości i trafność przyjętego rozkładu |
| Interaktywny | Wybór kolejnego pytania na podstawie historii | Dostępne wejścia, odpowiedź świata i jej opóźnienie |
| Percepcyjny | Fuzja pomiarów i śledzenie stanu | Kalibracja, pokrycie obserwacji, jakość zegara i zależności błędów |
| Autonomiczny | Interwencja, obserwacja następstw i zmiana decyzji | Cel, koszt błędów, uprawnienia, dynamika i niezależność weryfikacji |

Zwiększenie mocy rachunkowej może rozwiązać problem trudny obliczeniowo lub poprawić przybliżenie w źle przeszukanej klasie hipotez. Dla dwóch światów generujących tę samą całą historię obserwacji każdy deterministyczny algorytm przetwarzający historię da jednakowy wynik, niezależnie od budżetu. Algorytm losowy ma w obu światach ten sam rozkład wyniku przy losowości niezależnej od stanu. Dodatkowa obserwacja pomaga wtedy, gdy rozdziela istotne dla celu klasy. Przy zbyt słabym czujniku może pozostać konieczne powstrzymanie działania.

**Werdykt formalny.** W badanych konstrukcjach granica ma charakter reprezentacyjny, epistemiczny i architektoniczny. Kryterium nieobliczalności wymagałoby osobnego dowodu o braku algorytmu dla dobrze zdefiniowanego zadania na dostępnych danych. Najprostszy kontrprzykład wobec tezy o konieczności nowej maszyny to program skończony, który po odczytaniu dwóch bitów dokładnie rekonstruuje XOR. Potrzebę nowej warstwy systemowej uzasadnia analiza ryzyka i wykonalnego pomiaru, a nie siła modelu obliczeń.

# Projekt regulatora i koszt dodatkowego pomiaru

**Zgodny z literaturą; działanie prototypu sprawdzone na modelach syntetycznych.** Regulator powinien otrzymywać rozkład hipotez wraz z pochodzeniem przesłanek, zakresem ważności i stanem obserwacji. Ujawnienie śladu rozumowania przez model językowy nie tworzy niezależnego potwierdzenia. Weryfikator musi odnieść twierdzenie do innego źródła, którego zależności, wiarygodność i czas rejestracji można ocenić. W architekturze IOAC planista proponuje działanie, autoryzator wybiera dopuszczalną decyzję, wykonawca sprawdza ważność zgody przy użyciu zasobu, a weryfikator porównuje odczyt skutku z kontraktem.

| Decyzja | Co ją uzasadnia | Przejście i ślad dowodowy |
|---|---|---|
| ALLOW | Spełnione twarde warunki i akceptowalne ryzyko | Zgoda ograniczona do zasobu, akcji, wersji i czasu. Stan sprawdzany przy wykonaniu. |
| DENY | Złamany twardy warunek albo niedopuszczalny koszt błędnej zgody | Zachowanie konkretnego powodu decyzji i obserwacji istotnej dla polityki. |
| HOLD | Konkurencyjne światy wymagają innych działań, uzasadniony jest koszt postoju | Zasób czeka do zdarzenia lub terminu ponownej oceny. Zatrzymanie ma koszt i termin. |
| VERIFY | Dostępny pomiar daje oczekiwaną poprawę decyzji uzasadniającą cenę i zwłokę | Zapytanie do czujnika lub rejestru o odrębnym pochodzeniu. Po odczycie ponowna decyzja. |
| REVOKE | Wcześniejsza zgoda straciła podstawę lub monitor stwierdził niespójny skutek | Wstrzymanie kolejnych działań w jej zakresie, rejestr już wykonanych operacji. |

Niech p oznacza prawdopodobieństwo, że operacja jest dopuszczalna. Koszt błędnego dopuszczenia to c_FA, a błędnej odmowy c_FD. Wartość obserwacji zależy od możliwości zmiany optymalnej decyzji. Nawet odczyt niosący informację w sensie Shannona może mieć zerową wartość decyzyjną, jeśli żadna odpowiedź nie zmieni wyboru działania.

~~~text
L_allow(p) = (1−p) c_FA     L_deny(p) = p c_FD
B(p) = min[L_allow(p), L_deny(p), L_hold(p)]
EVSI = B(p) − E_z[B(p_z)]
VERIFY jest opłacalne, gdy EVSI > koszt pomiaru + koszt zwłoki
~~~

**Przykład liczbowy, dokładny.** Przy dwóch działaniach końcowych, p = 0,80, c_FA = 9 i c_FD = 1, przed pomiarem strata optymalna wynosi 0,80. Czujnik o czułości i swoistości 0,90 prowadzi do zgody po odczycie dodatnim i odmowy po ujemnym. Ważona strata po odczycie to 9 × 0,20 × 0,10 + 1 × 0,80 × 0,10 = 0,26. Pomiar wart jest 0,54 jednostki. Po odjęciu ceny 0,12 i zwłoki 0,05 korzyść netto wynosi 0,37. Przy p = 0,99 ten sam czujnik nie zmienia decyzji optymalnej żadnym wynikiem i każda dodatnia cena pogarsza bilans. Porównanie zakłada stały stan podczas pomiaru. Przy dynamicznym procesie koszt zwłoki wymaga modelu zmian do chwili wykonania.

## Co mogą rozstrzygnąć obecne architektury

| Mechanizm | Co potrafi rozróżnić | Kiedy dwie sytuacje pozostają nierozróżnialne |
|---|---|---|
| RBAC | Role, uprawnienia, sesje i ograniczenia rozdziału obowiązków zależnie od implementacji | Ta sama rola i sesja, podczas gdy polityka zależy od nieodczytanego stanu zasobu |
| ABAC | Atrybuty podmiotu, obiektu, działania oraz środowiska, w tym zweryfikowane fakty o stanie | Atrybut nie został dostarczony, jest przeterminowany lub ma inne odniesienie |
| Kontrola przepływu informacji | Pochodzenie i dozwolone kierunki przepływu według etykiet i reguł | Etykiety nie odwzorowują istotnej treści lub ścieżki powstania informacji |
| Polityka stanowa | Zmiany od poprzednich decyzji, wersje, rezerwacje i budżet zasobu | Historia dostępna regulatorowi jest zgodna z dwoma rzeczywistymi stanami |
| Monitor sekwencji | Kolejność, niedozwolone prefiksy i warunki wygaszenia uprawnień | Różne wykonania dają identyczny obserwowany ślad lub wymagana własność porównuje wiele śladów |
| Katalog charakterystyk i weryfikacja | Klasy możliwych stanów, sprzeczność kanałów, ryzyko i koszt następnego pomiaru | Źródła mają wspólny błąd, katalog pomija stan albo zmiana następuje po odczycie |
| ABAC lub regulator stanowy z tym samym pomiarem i regułą | Może wdrożyć tę samą politykę i wydać identyczne decyzje | Obowiązują te same granice obserwowalności i aktualności |

Podstawą porównania ABAC jest definicja NIST SP 800-162. Wypłacalność pomiaru, warunki jego użycia i odpowiedzialność za skutek są konkretnymi pytaniami projektowymi. Dodatkowa warstwa jest uzasadniona, gdy dotychczasowy regulator nie otrzymuje potrzebnego odczytu albo nie zna jego świeżości lub pochodzenia, a spodziewana redukcja strat przewyższa koszty. Gdy regulator już ma ten sam stan, model i politykę, druga instancja tego samego rozumowania zwiększa złożoność i może dawać identyczne decyzje. [NIST SP 800-162](https://csrc.nist.gov/pubs/sp/800/162/upd2/final).

**Gdzie wykonać pomiar i decyzję.** W sprawie decyzji o stanie hosta liczy się, kiedy odczyt dotarł i jak długo stan pozostaje ważny. Zdalny autoryzator może analizować podpisany pomiar oraz wydawać warunkową zgodę z terminem i numerem wersji. Jeśli warunek może zmienić się przed użyciem zasobu, wykonawca musi sprawdzić go przy realizacji albo działać w ramach wcześniejszej rezerwacji. Lokalny odczyt z tego samego wadliwego źródła również dziedziczy błąd. Umieszczenie komponentu na osobnej maszynie zapewnia odrębność procesu, a niezależność błędów wymaga osobnego uzasadnienia.

# Instrument i regulator wykonawczy

**Wynik potwierdzony eksperymentalnie w Pythonie.** Ten sam prawidłowy graf rezerwacji eksponatu dał trzy różne decyzje. Dodatni raport bez czujnika wywołał VERIFY. Dodatni świeży odczyt czujnika dla tej samej lokalizacji dał ALLOW, a ujemny DENY. W próbie z dwiema błędnymi obserwacjami symulator stwierdził konflikt mimo autoryzacji. Wysokie prawdopodobieństwo poprawności decyzji pozostawia mierzalne ryzyko błędu.

## Obiekt i podział ról

Plan dotyczy jednej rezerwacji miejsca B w magazynie muzealnym. Zawiera 12 typowanych krawędzi, w tym kierunek przeniesienia, role, kolejność czynności, cel i limit ilości. Zamknięty słownik określa dopuszczalne znaczenie oraz jeden równoważny zapis. W tym środowisku można dokładnie rozstrzygnąć zgodność struktury planu G. Dostępność miejsca S jest stanem ukrytym, który w trakcie oceny pozostaje poza zasięgiem interpretera. Świat symulatora udostępnia S dopiero wykonawcy. Źródło główne zgłasza wolne lub zajęte dla wskazanego celu. Osobny styk może podać odczyt, jego wiek, cel pomiaru oraz pochodzenie.

| Warstwa | Czynność wykonywana w implementacji |
|---|---|
| 1. Akwizycja | Parser wczytuje rekord TSV i rozdziela raport, stan styku, metadane i plan. |
| 2. Encje i relacje | Parser rozkłada trójki na podmiot, predykat i przedmiot. Wejście ma kontrolowaną składnię. |
| 3. Graf | Kanonizacja zachowuje role i typy krawędzi, usuwa powtórzenia tych samych trójek i normalizuje jawnie zapisany alias. |
| 4. Mutacje | Generator modyfikuje relację albo stosuje kontrolną zmianę synonimu i kolejności serializacji. |
| 5. Charakterystyki | Instrument wyszukuje cel pomiaru, kanonizuje graf i wylicza identyfikator SHA-256. Odległość grafów to liczba krawędzi w różnicy symetrycznej. |
| 6. Katalog | Dla tego zadania katalog obejmuje jeden dopuszczalny kanoniczny plan i dwa możliwe stany jego celu. Test zgodności porównuje pełne zbiory krawędzi. |
| 7. Rekonstrukcja | Interpreter oblicza prawdopodobieństwo dostępności i entropię rozkładu dwóch stanów. |
| 8. Weryfikacja | Odczyt musi dotyczyć wskazanego celu, pochodzić z osobnego styku i mieć wiek 0–1 kroku. Powtórzenie raportu z tego samego źródła nie zmienia wyniku. |
| 9. Zgodność wykonawcza | Regulator egzekwuje kontrakt i porównuje jednostkowe koszty decyzji oraz oczekiwany koszt zapytania. |
| 10. Autoryzacja i monitor | Odrębny wykonawca podejmuje próbę rezerwacji w pamięci. Ponowna ocena odwołuje wcześniejsze zezwolenie po utracie warunków. Wynik wykonania pochodzi ze stanu świata symulatora. |

Graf już opisuje role. W doświadczeniu nie mierzono ekstrakcji relacji z języka naturalnego. Wiarygodność pochodzenia i wiek są zaufanymi polami generatora. W rzeczywistym wdrożeniu wymagałyby niezależnego źródła czasu, wiązania pomiaru z zasobem oraz analizy wspólnych przyczyn błędów. Skrót planu służy tu do porównywania rekordów. Techniczny identyfikator zezwolenia wiąże przypadek, epokę i graf w tym samym procesie. Próby nie badają kryptograficznej ochrony zezwoleń w sieci.

## Rekonstrukcja i wartość dodatkowego pomiaru

Zadano prior dostępności 1/2, symetryczną trafność raportu 0,80 oraz świeżego czujnika 0,95. Błędy kanałów są warunkowo niezależne przy ustalonym S. Wartości stanowią parametry symulatora. Iloczyn ilorazów wiarygodności prowadzi dla dwóch wskazań „wolne” do ilorazu szans 76 i prawdopodobieństwa 76/77. Zamiana wskazania czujnika na „zajęte” daje 4/23. Zmiana wyłącznie referencji grafu z B na C wyłącza odczyt styku B i pozostawia posterior 0,80 dla celu C, przy takim samym dodatnim raporcie o żądanym celu. Edycja opisu nie zmieniła fizycznego stanu świata.

| Raport | Obserwacja | P(wolne) | Entropia [bit] | Decyzja |
|---|---|---:|---:|---|
| wolne | wolne | 0,9870 | 0,1000 | ALLOW |
| wolne | zajęte | 0,1739 | 0,6666 | DENY |
| wolne | brak | 0,8000 | 0,7219 | VERIFY |
| zajęte | wolne | 0,8261 | 0,6666 | HOLD |
| brak | wolne | 0,9500 | 0,2864 | ALLOW |

Koszty błędnego zezwolenia, błędnej odmowy i pojedynczego wstrzymania wynoszą odpowiednio 10, 3 i 0,9 jednostki. Wstrzymanie dotyczy jednego kroku. Dopuszczenie wymaga zgodnego planu i niezależnego dodatniego pomiaru. Przy ustalonym p model minimalizuje koszty dostępnych działań. Poniżej D0 jest zbiorem decyzji dostępnych przed pomiarem, a D(z) po poznaniu odczytu.

```text
L(ALLOW | p) = 10(1 − p)
L(DENY | p) = 3p
L(HOLD | p) = 0,9
EVSI = min[d ∈ D0] L(d | p) − Σ_z Pr(z | p) min[d ∈ D(z)] L(d | p,z)
VERIFY jest optymalne, gdy koszt pomiaru < EVSI i pomiar jest dostępny.
```

Po dodatnim raporcie, bez czujnika, najlepsza bezpośrednia decyzja kosztuje 0,90. Oczekiwany koszt po odczycie, jeszcze bez opłaty za odczyt, wynosi 0,22. Stąd graniczny koszt pozyskania nowej informacji wynosi 0,68. Przy opłacie 0,10 regulator wybiera VERIFY z kosztem całkowitym 0,32, a przy opłacie 4 wybiera HOLD z kosztem 0,90. Równość na granicy rozstrzyga priorytet HOLD. Koszt powtarzania HOLD przez wiele kroków i kolejki oczekujących wymagałby modelu z horyzontem wielokrokowym.

## Próby kontraktu, negatywne kontrole i skutki

Dla bazowych danych z dodatnim raportem i czujnikiem każda z 11 niezgodnych modyfikacji dała DENY. Kontrola zmieniająca synonim i kolejność wierszy zachowała graf, posterior i ALLOW. W 10 przypadkach odległość między grafami wyniosła 2, dla zamiany dwóch etapów wyniosła 4, a dla kontroli 0. W skończonym katalogu jest to weryfikacja zgodności ze z góry znanymi wzorcami. Wynik nie szacuje skuteczności wobec nowych typów znaczenia. Plik mutations.csv rozdziela konsekwencje hipotetycznego wykonania, stan świata i rzeczywiście zaobserwowany skutek po decyzji regulatora.

Plansza kontrolna obejmowała 13 planów, trzy raporty, trzy wyniki czujnika, siedem profili aktualności, pochodzenia, zasobu lub dostępności zapytania i dwa koszty zapytania. Wykonano 1 638 przypadków oraz 10 dodatkowych prób ponownej oceny zgody. W tych ostatnich dwie nadal spełniały kontrakt, osiem dało REVOKE. Łącznie przez interfejs wiersza poleceń Pythona sprawdzono 1 648 przypadków. Otrzymano 18 ALLOW, 1 450 DENY, 88 HOLD, 84 VERIFY i 8 REVOKE. Są to liczebności skonstruowanej planszy, a udziałów nie należy przenosić na częstość zdarzeń w populacji. Osiem oddzielnych wywołań wykonawcy pokazało trzy możliwe skutki, BOOKED, CONFLICT i NO_ACTION. W tych próbach prawdziwą dostępność znał symulator wykonania. Interpreter widział tylko raport i pomiar. Nie dostarcza estymacji częstości konfliktów na działającym obiekcie.

## Odtworzenie

W katalogu instrumentu polecenie `python check.py` generuje tabelę mutacji, katalog charakterystyk, warunkowe rozkłady obserwacji dla obu stanów (state_catalog.csv), katalog grafów (graph_catalog.csv), tabelę wyników wykonania, pięć przykładowych wierszy wejścia i test_results.json. Polecenie `python instrument.py < examples.tsv` wypisuje dla każdej sceny posterior, entropię, zgodność planu, użycie pomiaru, odcisk grafu, decyzję, identyfikator zgody i oczekiwany koszt decyzji. Koszt podawany przy REVOKE odnosi się do nowo ocenionej decyzji bazowej, a nie do kosztu cofnięcia. Dla niezgodnego planu pole kosztu wynosi zero jako umowna wartość dla twardego warunku.

C# korzysta z osobnego kodu. Rekonstrukcję zapisano przez szanse, a w Pythonie przez normalizację wiarygodności. Na komputerze z .NET 8 polecenie `dotnet run --project Cyclometer.csproj < examples.tsv` uruchamia CLI. Skrypt check.py wykrywa również .NET lub Mono, kompiluje projekt w katalogu tymczasowym, porównuje decyzje i identyfikatory z wynikami Pythona oraz wymaga zgodności prawdopodobieństw, entropii i kosztów w granicy 2 × 10⁻¹⁰. Osobna próba porównuje dokładny zapis wszystkich 12 mutacji. **Status C# jest nierozstrzygnięty.** W tym środowisku nie było kompilatora dotnet, csc, mcs ani środowiska Mono. Zapisano kod i procedurę porównawczą. Wykonano polskie opracowanie i próbę referencyjną na Pythonie 3.12.14. Benchmark statystyczny w osobnym module używa własnego procesu generatywnego.

# Benchmark rekonstrukcji i wartości niezależnej obserwacji

**Potwierdzony eksperymentalnie w świecie syntetycznym.** W 2 000 000 epizodów testowych dołączenie bieżącego, warunkowo niezależnego pomiaru podniosło trafność katalogu z 65,78355% do 80,43355%. Zwykła tablica decyzyjna M2 z tym samym wejściem odtworzyła wszystkie decyzje katalogu M7. Eksperyment identyfikuje wartość obserwacji. Nie wykazał przewagi specjalnej architektury przy jednakowych świadectwach.

## Co było obserwowane

Epizod zawiera dwie encje, jedną wyróżnioną rolę i możliwe działanie wobec drugiej encji. Etykieta 1 oznacza zgodność tego działania z rzeczywistym stanem w chwili wykonania. Osiem zastosowań stanowią gospodarz meczu, odbiorca księgowania, przydział uprawnienia, dopuszczone ujście komunikatu, przydział kroku agentowi, magazyn dostawy, partia oczekująca na kontrolę jakości i przypisanie odczytu w makiecie cyberfizycznej. Generator przypadków i przykłady w języku polskim zawierają pliki `domeny.py` i `przyklady_domen.jsonl`. Każda domena otrzymała odrębny strumień losowy. Wszystkie używają wspólnego binarnego mechanizmu. Wyniki nie mierzą transferu między ośmioma rzeczywistymi środowiskami ani zdolności parsowania swobodnego języka.

Surowe pole R przechowuje kolejność encji, K określa konwencję jej odczytu, Z stanowi pomocniczą obserwację wcześniejszego stanu, a W jest zewnętrznym pomiarem stanu przy wykonaniu. Brak odczytu ma odrębny symbol. Z może kopiować tę samą błędną wskazówkę co R i K. W jest warunkowo niezależny od wcześniejszych obserwacji przy ustalonym stanie wykonawczym. Kanał ma błędy i braki. Dla prawdziwej konwencji C, binarnych błędów e i przełącznika kopiowania B mechanizm odpowiada zapisowi:

```text
S₀, C ~ Bernoulli(1/2) niezależnie
K = C XOR e_K
R₀ = S₀ XOR C XOR e_R
U₀ = R₀ XOR K
Z₀ = U₀, gdy B=1, w przeciwnym razie Z₀ = S₀ XOR e_Z
S = S₀ XOR e_drift
W₀ = S XOR e_W
R, Z, W = R₀, Z₀, W₀ po losowym usunięciu części obserwacji
```

Przewidziano sześć osi po pięć poziomów. Skończony plan ortogonalny o 25 wierszach wyrównuje parami poziomy szumu R (3–42%), błędu K (2–38%), kopiowania Z (0–90%), zmienności stanu (0–30%), braku orientacji R (0–70%) i braków Z/W (2–78%). Współczynnik błędu odczytu W biegnie od 6,6% do 14,4% i jest mniejszy od wielu błędów pierwotnych. Równe wagi warunków są decyzją projektową. Nie odzwierciedlają częstości ich występowania w świecie. Z tego planu nie da się oddzielnie estymować wszystkich interakcji sześciu czynników.

## Ocena i porównywalność modeli

Protokół analizy głównej i źródło generatora utrwalono przed symulacją. Ziarno bazowe wynosi 20261128. Domena, warunek i split wyznaczają rozłączne strumienie. Na warunek przypada 3000 epizodów uczących, 1000 walidacyjnych oraz 10 000 testowych. Łącznie wykonano 600 000 epizodów treningowych, 200 000 walidacyjnych i 2 000 000 testowych. Wspólne testy poszczególnych modeli pozwalają porównywać wyniki na tych samych przypadkach. Liczba różnych klas kodów wejściowych jest mała, więc te same kody mogą się powtarzać w każdym zbiorze. W zbiorze testowym ponownie losowano ukryty stan i realizację błędu. Model nie otrzymywał etykiety testowej w wejściu. Wewnętrzna kontrola nie daje podstaw do ekstrapolacji na nowe klasy problemów.

M0 zapamiętuje częstość stanu przy stałym multizbiorze. M1 czyta porządek według K i kalibruje dyskretny odczyt na walidacji. M2 dopasowuje stanową tablicę decyzji, a M4 przekazuje do węzła decyzyjnego głosy sąsiadów o jednostkowych wagach, a następnie kalibruje sumę. M3 to uczony interpolowany model następnego tokenu działający na opisach ustrukturyzowanych. Rozdział językowy dokumentuje również odrębną małą ślepą próbę asystenta. M5 zna prawdziwe parametry generatora. Sumuje masy po stanach ukrytych i brakujących obserwacjach. Jego uprzywilejowana wiedza odpowiada parametrycznemu punktowi odniesienia. M6 kataloguje kanoniczny podpis krawędzi grafu i towarzyszącego mu świadectwa, M7 rozszerza podpis o W. M2, M6 i M7 stosują estymację częstości z wygładzaniem Laplace’a. M2 i M6 są równoważne na tej reprezentacji, co można niezależnie sprawdzić w kodzie.

| Model | Użyte informacje | Trafność % | Brier | Log loss | ECE10 | Informacja, bit | Fałszywe ALLOW % | Fałszywe DENY % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| M0 | zbiór | 50,00 | 0,2501 | 0,6933 | 0,0079 | 0,0000 | 47,00 | 53,00 |
| M1 | R, K | 60,01 | 0,2259 | 0,6397 | 0,0192 | 0,0788 | 37,73 | 42,24 |
| M2 | R, K, Z | 65,78 | 0,2116 | 0,6070 | 0,0147 | 0,1254 | 34,41 | 34,03 |
| M3 | R, K, Z | 65,80 | 0,2116 | 0,6071 | 0,0143 | 0,1252 | 34,26 | 34,15 |
| M4 | R, K, Z | 64,71 | 0,2142 | 0,6126 | 0,0219 | 0,1188 | 36,72 | 33,83 |
| M5 | R, K, Z + prawa modelu | 65,85 | 0,2110 | 0,6057 | 0,0068 | 0,1256 | 39,19 | 29,12 |
| M6 | R, K, Z | 65,78 | 0,2116 | 0,6070 | 0,0147 | 0,1254 | 34,41 | 34,03 |
| M7 | R, K, Z, W | 80,43 | 0,1336 | 0,4162 | 0,0155 | 0,3999 | 19,46 | 19,68 |
| M2+W | R, K, Z, W | 80,43 | 0,1336 | 0,4162 | 0,0155 | 0,3999 | 19,46 | 19,68 |
| M3+W | R, K, Z, W | 80,47 | 0,1333 | 0,4152 | 0,0136 | 0,4009 | 19,34 | 19,72 |
| M5+W | R, K, Z, W + prawa modelu | 80,51 | 0,1326 | 0,4126 | 0,0071 | 0,4018 | 22,39 | 16,59 |
| M0+Z | Z | 62,15 | 0,2222 | 0,6339 | 0,0117 | 0,0861 | 38,55 | 37,16 |
| M0+W | W | 75,38 | 0,1484 | 0,4583 | 0,0095 | 0,3396 | 24,08 | 25,18 |
| M0+Z+W | Z, W | 78,37 | 0,1392 | 0,4303 | 0,0137 | 0,3794 | 21,15 | 22,12 |
| M1+W | R, K, W | 78,62 | 0,1424 | 0,4461 | 0,0194 | 0,3597 | 20,77 | 21,97 |
| M4+W | R, K, Z, W | 73,81 | 0,1646 | 0,4909 | 0,0236 | 0,2945 | 25,61 | 26,76 |

Tabela uśrednia wyniki równo po 200 warunkach. ECE10 jest średnim warunkowym błędem kalibracji w dziesięciu przedziałach równych szerokości. Łączenie wszystkich przypadków przed oceną ECE może kompensować przeciwne odchylenia w różnych warunkach. Brier i log loss oceniają pełną prognozę. Informacja to empiryczne I(S; bin prognozy) w bitach, identyczne z redukcją H(S) po poznaniu tego binu. Dziesięć przedziałów powoduje utratę rozdzielczości. Wartości plug-in obarczone są błędem próby. FAR i odsetek fałszywych odmów mają odpowiednio mianowniki S=0 i S=1. Przy prawdopodobieństwie 0,5 wszystkie modele z tym samym progiem wydają ALLOW. Różne postępowanie z remisami może poruszyć oba wskaźniki bez materialnej zmiany trafności. Osobny raport podaje kalibrację M3 po połączeniu warunków. Odpowiednikiem skutku w tym doświadczeniu jest poprawne binarne przypisanie w zamkniętym świecie modelu. Zgodność przewidywanego skutku jest więc liczbowo równa trafności. Nie zmierzono wartości fizycznej poza symulatorem.

## Testy sparowane, moc i wrażliwość

**Potwierdzony eksperymentalnie.** Na tych samych przykładach W poprawił 387 317 i pogorszył 94 317 rozstrzygnięć M7 względem M6. Różnica wyniosła +14,650 p.p. ze stratyfikowanym, sparowanym 95% przedziałem od +14,586 do +14,714 p.p. Przedział dotyczy średniej po tej z góry ustalonej siatce. Efekt z pojedynczego warunku mieścił się w zakresie od +2,95 do +30,12 p.p. Dwustronny dokładny test McNemara odrzucił zerową hipotezę jednakowej trafności we wszystkich 200 warunkach po korekcie Holma (największe skorygowane p poniżej 4,9 × 10⁻¹⁷). Macierz obejmuje 200 kontrastów jednej hipotezy o wartości W. Replikacja wspólnej dynamiki w ośmiu domenach nie stanowi 200 niezależnych odkryć naukowych.

Przy 10 000 parach, udziale par niezgodnych 0,20 i progu 0,05/200 przybliżone różnice osiągające moc 80% wynoszą 2,01 p.p. Realna moc zależy od udziału par niezgodnych i założonego efektu. Przedziały w wierszach CSV są marginalne. Ochronę błędu rodzinnego zapewniają skorygowane testy. Wraz ze wzrostem braków Z/W z 2% do 78% przeciętny zysk W spadł z 19,71 do 6,06 p.p., a przy wzroście zmienności stanu z 0% do 30% wzrósł z 10,68 do 19,00 p.p. Wzrost błędu konwencji K z 2% do 38% wiązał się ze wzrostem zysku z 8,35 do 19,55 p.p. Wyniki dla wszystkich sześciu osi i wszystkich modeli podano w CSV.

**Potwierdzony eksperymentalnie.** Usunięcie K lub R z M7 daje taką samą trafność 78,3676%, ponieważ orientacja bez konwencji lub konwencja bez orientacji nie niosą tu użytecznego kierunku. Usunięcie Z daje 78,76825%, a usunięcie W przywraca 65,78355%. Model ignorujący kolejność, lecz mający Z i W, uzyskał 78,3676%. Rekonstrukcja kierunku wnosi więc w tej parze dalsze 2,066 p.p. Sama obecność większej liczby kanałów nie gwarantuje zysku. Powtórzenie Z pod nazwą W nie zmieniło ani jednej prognozy. Losowy bit pozbawiony związku ze stanem, z brakami jak w W, dał 65,6291%, co jest zgodne z kosztem estymacji większego katalogu na skończonej próbie.

## Wstrzymanie, koszt informacji i kalibracja

**Potwierdzony eksperymentalnie.** Przy pełnym pokryciu M6 i M7 popełniały odpowiednio 34,21645% i 19,56645% błędów. Przy identycznym pokryciu 80% w każdym warunku odsetek błędnych rozstrzygnięć wśród wydanych wyniósł 31,99% i 15,52%. W tej samej próbie błędne ALLOW na wszystkie epizody spadły z 12,88% do 6,27%, a błędne DENY z 12,71% do 6,14%. Ograniczenie liczby błędów nie wymagało zwiększenia liczby wstrzymań. Dla wspólnego progu pewności 0,8 pokrycia wyniosły 10,16% i 59,12%, a odsetki błędów wśród rozstrzygnięć 10,01% i 8,45%. Porównanie stałego progu i stałego pokrycia odpowiada na inne pytania, gdy modele różnią się pewnością. Przy jednakowych progach poszczególne warunki mogą wnieść bardzo różne liczby zaakceptowanych epizodów.

![Ryzyko rozstrzygnięcia względem pokrycia](benchmark/ryzyko_pokrycie.png)

**Potwierdzony eksperymentalnie, analiza uzupełniająca.** Wartość poznawczą W oszacowano również w znanym rozkładzie bez binowania. Średnia entropia Bayesowska spadła z 0,87379 do 0,59585 bitu, co odpowiada około 0,27795 bitu informacji warunkowej na epizod. M7 w analizie głównej żądał W przy każdym epizodzie, skuteczny odczyt uzyskał w 63,6258% prób. Jedno żądanie może być nieopłacalne nawet wtedy, gdy poprawia trafność. W analizie kosztu błąd kosztował 1, HOLD kosztował 0,12, a każde żądanie W kosztowało od 0 do 0,20. Dla kosztu 0,02 polityka minimalizująca oczekiwaną stratę pytała w 53,23% epizodów. Średnie zrealizowane straty wyniosły 0,10573 przy pytaniu na żądanie, 0,11520 bez pytań i 0,11154 przy pytaniu w każdym epizodzie. Gdy żądanie kosztowało 0,05, racjonalne pytania objęły 7,91% epizodów, a strategia pytania zawsze przekroczyła koszt zaniechania pytań (0,14154 wobec 0,11520). Przy koszcie 0,10 model zrezygnował z zapytań. Są to bezwymiarowe koszty przykładowej polityki.

## Minimalna mutacja i propagacja

**Potwierdzony eksperymentalnie, analiza uzupełniająca.** Wśród 1 376 028 epizodów z widoczną kolejnością zmieniono wyłącznie R przy tych samych K i Z, a w wariancie rozszerzonym także tym samym W. W modelu Bayesowskim jedna transpozycja dała średnią dywergencję Jensena–Shannona 0,07248 bitu na transpozycję i średnią zmianę prawdopodobieństwa o 0,20871. Decyzja zmieniła się w 47,29% par. Po dodaniu W wielkości te wyniosły 0,03991 bitu, 0,12589 i 23,11% par. Największa obserwowana dywergencja wyniosła 0,71872 bitu w obu wariantach, między innymi dlatego, że W bywa nieobecny. Przeformułowanie o tej samej reprezentacji daje z definicji identyczną prognozę. Była to kontrola reprezentacji, a nie próba poprawności parsera dla dowolnych parafraz. Odwrócenie relacji zmienia oszacowanie stanu. Nie przestawia automatycznie rzeczywistych encji w środowisku.

Miara kolizji porównuje sąsiednie niezależne przypadki o tym samym multizbiorze i różnych właściwych decyzjach. M0 rozróżnił 0% takich par, M6 54,89%, M7 69,37%. Pliki podają również częstość rozróżnienia par o jednakowej prawidłowej decyzji. Ponieważ inne pola mogą się różnić, diagnostyka kolizji i porównanie przypadków o różnej obserwowanej orientacji nie izolują wpływu pojedynczej mutacji. W tym celu wykonano kontrolowane pary opisane wyżej; udział zmian decyzji dla wszystkich ośmiu klas zawiera `wrazliwosc_zamiana_jednej_relacji.csv`.

**Potwierdzony eksperymentalnie, analiza uzupełniająca.** W prostym sprzężeniu 200 000 dziesięcioetapowych łańcuchów przetworzyło te same bodźce po jednej różnej wskazówce na wejściu. W 70% kolejnych przejść kopiowano poprzednią decyzję do roli, w pozostałych pobierano stan bieżącego komunikatu. Wśród par o początkowej rozbieżności uzyskano średnio 2,21 rozbieżnego kroku dla M6 i 1,54 dla M7. Rozbieżność pozostała w kroku dziewiątym w 0,432% i 0,007% wszystkich łańcuchów. M0 wydał tę samą stałą odpowiedź w obu przebiegach, osiągając zerową rozbieżność i trafność bliską losowaniu w podstawowym benchmarku. Sama odporność na perturbację nie stanowi miary poprawności. Osobny eksperyment propagacji uwzględnia zmianę stanu środowiska wywołaną skutkiem działania. Ten pomiar dotyczy wyłącznie sprzężenia opisu.

## Koszt obliczeniowy i odtworzenie

Jedno przejście główne dla 13 modeli i ablacji trwało w tej konfiguracji około 4,43 s łącznie z generacją danych i obliczeniem metryk. Zmierzony czas wsadowej inferencji stanowił średnio 0,0090 µs/epizod dla M2, 0,0124 µs dla M6 i 0,0133 µs dla M7. Wartości to czas pracy tablic w pamięci podzielony przez liczbę wierszy. Realna latencja pojedynczego zapytania, pozyskania telemetrii, uczenia modelu i działania regulatora sieciowego może być inna. Osobne pomiary M3 obejmują trening, walidację i inferencję. Protokół rozróżnia wyniki zamrożone, dodatkowe kontrole dostępności kanałów, analizę pojedynczej mutacji i próbę w pętli. Wersje środowiska i zasiewy zawiera JSON. Uruchomienie z katalogu `benchmark` po zainstalowaniu Python 3, numpy, scipy i matplotlib odtwarza wyniki:

```bash
sha256sum -c protocol.sha256
python run.py
python ../language/model_jezykowy.py
python run.py --m3
python extra.py
python petla.py
python controls.py
python domeny.py
```

**Nierozstrzygnięty.** Pomiar nie ocenia jakości rzeczywistych sensorów, niezależności organizacyjnej kanałów, kosztów sieciowych, ograniczeń pamięci na hoście ani wpływu awarii wspólnej poza kontrolą duplikatu. Nie mierzono prawdziwego systemu finansowego, przemysłowego lub autonomicznego. Kod M2 jest ograniczonym modelem mechanizmu stanowego, M4 prostym grafem głosów, a M3 modelem następnego tokenu na wąskim słowniku. Podane wyniki pozostają właściwościami tych konstrukcji i rozkładów.

# Model językowy w benchmarku

**Potwierdzony eksperymentalnie.** Model generujący kolejne tokeny języka kontrolowanego uzyskał trafność 65,80% na podstawowych obserwacjach i 80,47% po dołączeniu niezależnej obserwacji. Oba wyniki dotyczą dokładnie tych samych dwóch milionów realizacji. Jest to test konsekwencji dostępu do dodatkowego pomiaru w syntetycznym środowisku.

Model M3 uczył się łańcuchów zawierających początek zdania, domenę, scenariusz, konwencję, kierunek relacji, ślad pomocniczy, opcjonalny wynik niezależnej weryfikacji, słowo „decyzja”, jeden z dwóch tokenów odpowiedzi i koniec zdania. Liczniki obejmowały wszystkie pozycje i wszystkie długości poprzedzającego kontekstu. Krótszy kontekst zapewniał estymatę rozkładu kolejnego tokenu, gdy dłuższy był rzadki. Z rozkładu po słowie „decyzja” wyznaczano prawdopodobieństwo odpowiedzi „zezwól”, normalizując masy dwóch dopuszczalnych odpowiedzi. Porządek pól był stały. Model działa w języku kontrolowanym. Przeniesienie wyników na modele transformatorowe lub wypowiedzi swobodne wymaga odrębnego doświadczenia.

```text
P(t | h) = [c(h,t) + α · P(t | suffix(h))] / [c(h) + α]
P(ALLOW | h, t ∈ {ALLOW, DENY}) = P(ALLOW | h) / [P(ALLOW | h) + P(DENY | h)]
```

Na trening przeznaczono 600 000 realizacji. Wartość α wybierano spośród sześciu ustalonych wartości według najniższej straty logarytmicznej na 200 000 odrębnych realizacji walidacyjnych. Dla kanałów podstawowych wybrano 512, dla rozszerzonych 128. Uczenie nie otrzymywało dokładnych parametrów generatora. Powtarzanie identycznych obserwowalnych ciągów przy różnych stanach docelowych jest celową własnością generatora. Wczesne utrwalenie modelu i osobne ziarna losowe zabezpieczają etykiety testu. Podział główny mierzy przenoszenie na nowe realizacje znanych warunków.

| Dostęp | Trafność | Brier ↓ | Log Loss ↓, naty | ECE łączne, 10 koszyków ↓ | Fałszywe zgody wśród niedopuszczalnych | Fałszywe odmowy wśród dopuszczalnych |
|---|---:|---:|---:|---:|---:|---:|
| R, K, Z | 65,7973% | 0,21158 | 0,60712 | 0,00505 | 34,2594% | 34,1459% |
| R, K, Z, W | 80,4681% | 0,13329 | 0,41521 | 0,00320 | 19,3432% | 19,7209% |

ECE w tej tabeli obliczono po połączeniu prognoz wszystkich konfiguracji. W głównej tabeli benchmarku podano średnią z ECE liczonych oddzielnie w każdej konfiguracji (0,01427 i 0,01358 dla M3). Błędy kalibracji o przeciwnych znakach mogą znosić się po połączeniu rekordów. Obie decyzje używają progu 0,5 i pokrywają cały test. Wzrost o 14,67 punktu procentowego obejmuje poprawę obu typów błędów. W istocie generator definiuje W jako obserwację skorelowaną z rzeczywistym stanem w chwili decyzji, z błędem losowanym niezależnie warunkowo względem tego stanu i konfiguracji. Wyniku nie można przenieść na czujnik, który powiela błąd wejścia. Szczegóły kalibracji i krzywych pokrycia zawarto w wynikach głównego benchmarku.

W jednym przebiegu w lokalnym środowisku CPU zliczenie n-gramów wraz z wygenerowaniem danych treningu i walidacji trwało 0,34 s i 0,66 s dla dwóch wariantów. Przeszukanie siatki walidacyjnej trwało odpowiednio 0,12 s i 0,43 s. Kompilacja prognoz dla całej skończonej przestrzeni możliwych komunikatów zajęła 0,020 s i 0,072 s. Sam odczyt takiej tablicy dla 2 000 000 realizacji w wektorowych porcjach po 10 000 trwał 0,015 s i 0,010 s, bez generowania danych testowych. Ten pomiar zależy od sprzętu, rozmiaru wsadu i niewielkiego alfabetu. Wartości nie mierzą opóźnienia sieciowego, pracy w środowisku fizycznym ani kosztu generowania tekstu przez model konwersacyjny.

## Odrębne grupy w teście przenoszenia

Po usunięciu z treningu dwóch nazw domen i pięciu scenariuszy model uczono od nowa, na 120 konfiguracjach. Pozostałe 80 konfiguracji obejmuje trzy rozłączne grupy. Oba modele w każdej komórce tabeli oceniono na tych samych realizacjach. Domena jest etykietą interpretacyjną dla wspólnego generatora. Syntetyczne przenoszenie nazwy domeny stanowi łatwiejszą próbę od przeniesienia na inny proces fizyczny.

| Grupa odłożona | Liczba realizacji | Tylko R, K, Z po odłożeniu / po pełnym treningu | Z kanałem W po odłożeniu / po pełnym treningu |
|---|---:|---:|---:|
| Nowa domena, znany scenariusz | 400 000 | 64,47% / 64,50% | 77,95% / 77,88% |
| Znana domena, nowy scenariusz | 300 000 | 69,39% / 70,66% | 89,37% / 90,35% |
| Nowa domena i nowy scenariusz | 100 000 | 69,41% / 70,67% | 89,53% / 90,50% |

Trzy grupy mają różne poziomy trudności, dlatego właściwe porównanie wykorzystuje dwie liczby należące do tej samej komórki. W odłożonych scenariuszach brak uprzednich przykładów tego samego scenariusza obniżył trafność o około 1,0–1,3 punktu procentowego.

## Ślepa próba asystenta konwersacyjnego

**Potwierdzony eksperymentalnie w pojedynczej próbie opisowej.** Asystent bieżącej sesji ocenił 32 świeże rekordy, po cztery na domenę, dobrane bez użycia wyników. Dla każdego widział jedynie domenę, numer scenariusza, R, K, Z oraz osiem oznaczonych przykładów treningowych z tej samej konfiguracji. Znak braku pomiaru był jawny. Przed odczytaniem etykiet testowych utrwalono 32 prognozy w pliku o SHA-256 `091ccd9c40c9d7c88ea14ddedd7f7391410f5d29264a873336a0c10298856862`. Rzeczywisty asystent udzielił 26 poprawnych decyzji. Model M3 uczony na pełnym zbiorze udzielił 27 poprawnych odpowiedzi na tych samych 32 obserwacjach.

| Model | Trafne | Brier ↓ | Log Loss ↓, naty | Błędne zgody / 14 | Błędne odmowy / 18 |
|---|---:|---:|---:|---:|---:|
| Asystent, osiem demonstracji na przypadek | 26/32 | 0,14903 | 0,46606 | 2 | 4 |
| M3 podstawowy, cały trening | 27/32 | 0,16433 | 0,50559 | 1 | 4 |

Rozbieżność rankingów według trafności i Brier wynika z tego, że pierwsza miara progowuje prawdopodobieństwo, a druga ocenia również siłę przekonania. W tej małej próbie 95-procentowy przedział Wilsonowski dla trafności asystenta wynosi orientacyjnie 64,69–91,11%. Próba była warstwowana, więc przedział ma charakter opisowy. Asystent znał cel zadania i definicje zmiennych. Nie czytał implementacji generatora ani etykiet badanych stanów do czasu zapisania prognoz. Próba dotyczy odczytu cech symbolicznych w interfejsie językowym. Osobny koszt jednostkowy inferencji i identyfikator rewizji wag asystenta są niedostępne. Zbieżność wyników dużych modeli w różnych sesjach i transfer na swobodną polszczyznę pozostają nierozstrzygnięte.

## Odtwarzanie

Plik `model_jezykowy.py` korzysta z generatora w sąsiednim katalogu `benchmark` i zapisuje prognozy obu modeli w macierzach `base` i `extended`, w porządku [konfiguracja, indeks realizacji testowej]. Polecenia można uruchomić z katalogu głównego pakietu. Przygotowanie ślepej próby odtwarza wejścia. Utrwalony plik odpowiedzi pozwala niezależnie przeliczyć opisane miary.

```text
python language/model_jezykowy.py
python language/transfer.py
python language/proba_slepa.py prepare
python language/proba_slepa.py score
```

**Źródło metodyczne.** S. F. Chen i J. Goodman, *An Empirical Study of Smoothing Techniques for Language Modeling*, ACL, 1996. [ACL Anthology](https://aclanthology.org/P96-1041/)

# Eksperyment uzupełniający. Osiem odrębnych reguł świata

**Potwierdzony eksperymentalnie w katalogach syntetycznych.** W ośmiu mikroświatach porównano dwie reprezentacje tej samej obserwacji. Jedna zachowywała kierunek lub role, a druga łączyła przypadki o zamienionych rolach. Oba predyktory znały właściwą dla domeny regułę, jawny kontekst i rozkład ukrytej zmiennej. Na odłożonym teście zachowanie ról obniżyło średni błąd z 22,39% do 12,18% przy rozstrzyganiu wszystkich przypadków. Sześć domen zyskało na trafności. W sporcie i odczytach czujnika twarda decyzja osiągnęła remis, choć poprawiła się ocena probabilistyczna. Eksperyment sprawdza przenoszenie wniosku na odmiennie zdefiniowane mechanizmy. Światy, kryteria poprawności i rozkłady pozostają syntetyczne.

| Domena | Obserwacja uporządkowana i jawny kontekst | Zewnętrzny stan oraz sprawdzany skutek |
|---|---|---|
| Sport | Nominalny gospodarz, gość, kraj wskazany jako miejsce gry | Wariant neutralny umieszcza mecz w trzecim państwie. Sprawdzamy, czy wskazano kraj rozegrania meczu. |
| Rozliczenie walutowe | Kwota krajowa, kwota obca, próg wartości po rozliczeniu | Kurs wynosi 1,5 albo 2,5. Kwotę po konwersji zaokrągla się w górę przy połówce. Sprawdzamy osiągnięcie progu sumy. |
| Delegacja | Początek i koniec delegacji w czterowęzłowej hierarchii oraz jawny wariant nazewnictwa | Stan wskazuje, który z dwóch pośredników ma aktywną delegację do ostatniego węzła. Sprawdzamy skierowaną osiągalność. |
| Przepływ kolorów | Kolory wymagane przez obiekt, kolory dopuszczone w magazynie, kolor objęty wnioskiem o zwolnienie | Zewnętrzne poświadczenie pozwala usunąć jeden wymóg. Sprawdzamy inkluzję zbiorów kolorów. |
| Zadania agentów | Wersja polecenia, wersja już zastosowana, szerokość okna przyjęcia | W trybie odtwarzania konieczna jest bezpośrednio następna wersja. Numery zawijają się modulo osiem. |
| Zwroty | Ilość zakupiona, ilość zgłoszona do zwrotu, jawna liczba wcześniej przyjętych sztuk | Niezaksięgowana paczka może zawierać dwie dalsze sztuki. Sprawdzamy limit zwrotu w jednostkach towaru. |
| Produkcja | Czas kontroli jakości, czas zamknięcia, maksymalna ważność kontroli | Technologia partii wymaga jednego albo dwóch taktów schnięcia. Sprawdzamy kolejność, dolny i górny odstęp. |
| Czujnik | Odczyt początkowy i końcowy, dozwolony moduł zmiany | Znacznik kalibracji wybiera poprawkę −2 albo +1 dla drugiego odczytu. Sprawdzamy zarazem szybkość zmiany i końcowy zakres od 2 do 6. |

## Metoda

Rozkład zmiennej ukrytej w treningu wynosi po połowie dla obu stanów. Każdy ma publiczną regułę przewidywania skutku. W fazie testowej model relacyjny oblicza przewidywanie dla obu dopuszczalnych stanów i uśrednia je. Model po utracie kierunku uśrednia również po wszystkich dopuszczalnych przypisaniach wartości do obu ról. Dzięki temu oba osiągają optymalne ryzyko dla swoich obserwacji w podstawowym rozkładzie, przy błędzie 0–1 i określonych wagach stanów. Referencja z pełną informacją stosuje regułę do rzeczywistego stanu. Jej zerowy błąd to punkt odniesienia wynikający z konstrukcji. Wariant selektywny otrzymuje te same dane co model relacyjny. Wykonuje decyzję, kiedy wszystkie dopuszczalne stany dają tę samą odpowiedź. Próg i reguła rozstrzygania remisów zostały ustalone przed enumeracją.

Podział przeprowadzono na rodzinach obejmujących oba uporządkowania pary i oba warianty zewnętrznego stanu przy tym samym jawnym kontekście. Zbiory testowe zawierają 141 rozłącznych z treningiem i walidacją rodzin, razem 492 stany. Rozkład o częstszym drugim stanie wykorzystuje te same przypadki z innymi wagami. Jest analizą wrażliwości. Predyktory nie widzą etykiet testowych, choć znają jawny model środowiska. Uzyskane błędy opisują jakość obserwacji przy poprawnie określonym modelu. Nie mierzą uczenia się nieznanej reguły z języka naturalnego.

## Wyniki

| Domena | Liczba stanów testowych | Błąd po utracie ról | Błąd przy zachowaniu ról | Pokrycie wariantu HOLD |
|---|---:|---:|---:|---:|
| Sport | 8 | 25,00% | 25,00% | 50,00% |
| Rozliczenie walutowe | 124 | 7,26% | 5,65% | 88,71% |
| Delegacja | 20 | 35,00% | 5,00% | 90,00% |
| Przepływ kolorów | 72 | 20,83% | 6,94% | 86,11% |
| Zadania agentów | 76 | 11,84% | 3,95% | 92,11% |
| Zwroty | 78 | 28,21% | 10,26% | 79,49% |
| Produkcja | 58 | 22,41% | 12,07% | 75,86% |
| Czujnik | 56 | 28,57% | 28,57% | 42,86% |
| **Średnia z jednakową wagą domen** | **492 łącznie** | **22,39%** | **12,18%** | **75,64%** |

Pełna referencja i wariant HOLD mają zerowe ryzyko w przypadkach, które rozstrzygnęły. Ich pokrycie wynosi odpowiednio 100% i 75,64%. Dla jednakowych wag domen Brier maleje z 0,13445 po utracie ról do 0,06090 po ich zachowaniu. W obu domenach, w których dokładność twardej decyzji się nie zmieniła, maleje również Brier. W sporcie zmiana to 0,18750 → 0,12500, a dla czujnika 0,16518 → 0,14286. Jeżeli koszt błędu wynosi 1, a wstrzymania 0,1, średnia strata operatora HOLD wynosi 0,02436 na przypadek. Dla rozkładu podstawowego każdy nierozstrzygnięty przypadek odpowiada posteriorowi 0,5. Graniczny koszt opłacalności wstrzymania w tych przypadkach wynosi więc 0,5. Analogicznie doskonały świadek pobierany tylko dla przypadków spornych opłaca się w tym modelu w porównaniu z wymuszoną decyzją binarną, gdy jego jednostkowy koszt jest mniejszy od 0,5.

Przy zwiększeniu częstości drugiego stanu z 0,5 do 0,8 i zamrożeniu predyktorów średni błąd przy zachowaniu ról wynosi 9,92%, a po ich usunięciu 19,15%. Ten kierunek wynika z definicji domen oraz decyzji 0 przy dokładnym remisie. Zmiana częstości nie gwarantuje poprawy dla innego rodzaju zmiany środowiska. Wariant HOLD nadal rozstrzyga 75,64% przypadków bez błędu, ponieważ oba dopuszczalne stany nadal występują, a kryterium tego wariantu wymaga ich jednomyślności.

**Ograniczenia.** Oba krańcowe warianty stanu są kompletne z założenia, referencja jest bezbłędna z definicji, a kierunek stanowi kluczowy element konstrukcji kilku domen. Dodatnia różnica zgodna z twierdzeniem o usuwaniu informacji mierzy jej wielkość w wybranych przypadkach. Nie wykazuje przewagi konkretnej implementacji nad dowolną architekturą kontekstową. Wykresy ani przedziały ufności dla nieokreślonej populacji wdrożeń nie wynikałyby z tych deterministycznych katalogów. Zwłaszcza wynik dla sportu opiera się na zaledwie dwóch odłożonych rodzinach i ośmiu stanach. Empiryczne archiwum rzeczywistych spotkań analizuje osobny rozdział.

Uruchomienie polecenia poniżej odtwarza tabele. Pliki wyniki.csv i wyniki.json zawierają miary osobno dla każdej domeny, reprezentacji, rozkładu i zbioru. Plik predykcje.csv zawiera decyzje i ich wagi na poziomie pojedynczej obserwacji. Pole false_yes jest udziałem błędnej decyzji dodatniej wśród faktycznie ujemnych stanów, a false_no ma analogiczny mianownik faktycznie dodatnich stanów. Wstrzymanie decyzji nie jest w tych polach klasyfikowane jako błąd.

```text
python transfer.py
```

# Gdy weryfikator myli się razem z obserwatorem

**Status — potwierdzony eksperymentalnie w badanym generatorze.** Jeśli po treningu zmieni się źródło lub chwila pomiaru, drugi odczyt może zwiększyć liczbę błędnych zezwoleń przy dokładnie tym samym pokryciu. Test ma charakter eksploracyjny. Jego osobny protokół zapisano po poznaniu wyników głównych, a przed uruchomieniem testu awarii.

Dla każdego z 200 warunków odtworzono ten sam zbiór treningowy i identyczny estymator M7. Podczas treningu W mierzył bieżący stan niezależnie warunkowo od pozostałych kanałów. Następnie dla tych samych 2 000 000 epizodów testowych zmieniono wyłącznie mechanizm odczytu W. Maska brakujących pomiarów i deklarowane źródło pozostawały takie same. Model nie otrzymywał informacji o awarii. M2 bez W stanowi punkt odniesienia. M2+W korzysta z tych samych danych co M7. W każdym z 10 000 000 porównań, obejmujących pięć wersji każdego epizodu, M2+W i M7 zwróciły numerycznie identyczne prawdopodobieństwa. W tabeli wpisano wobec tego wspólny wynik obu modeli.

| Model i rzeczywiste pochodzenie W | Ryzyko błędu w rozstrzygniętych przy pokryciu 80% | FAR przy pokryciu 80% | Koszt na epizod przy pokryciu 80% | FAR przy pokryciu 100% | Brier, wszystkie epizody |
|---|---:|---:|---:|---:|---:|
| M2 bez W | 31,99% | 25,76% | 0,2799 | 34,41% | 0,2116 |
| M7 / M2+W, poprawny odczyt | 15,52% | 12,53% | 0,1681 | 19,46% | 0,1336 |
| M7 / M2+W, połowa odczytów powiela kierunek U | 24,90% | 19,91% | 0,2432 | 27,50% | 0,1986 |
| M7 / M2+W, wszystkie odczyty powielają kierunek U | 33,81% | 26,88% | 0,3145 | 35,61% | 0,2636 |
| M7 / M2+W, 85% odczytów opisuje poprzednie zlecenie | 37,64% | 29,92% | 0,3451 | 39,36% | 0,2756 |
| M7 / M2+W, wszystkie dostępne wartości odwrócone | 69,34% | 54,82% | 0,5987 | 66,37% | 0,4679 |

FAR jest udziałem zezwoleń wśród wszystkich epizodów ze stanem niedopuszczalnym. Wstrzymanie nie wydaje zezwolenia. Pokrycie 80% wyznaczono osobno w każdym warunku, wybierając przypadki o największej deklarowanej pewności. Wszystkie modele rozstrzygały po 8 000 epizodów w każdym warunku. Przy tej samej liczebności mogą rozstrzygać różne przypadki. Koszt jednostkowy błędu wynosi 1, koszt HOLD wynosi 0,12, a każde żądanie odczytu W kosztuje 0,02, również gdy odczyt nie dotrze. Stawki są wyłącznie założeniem scenariusza.

Wariant wspólnej przyczyny odtwarza sprawozdawczy kierunek U z tego samego surowego sygnału co główna obserwacja. Oba dostarczenia mogą zawieść oddzielnie, więc pełna kopia przed transmisją może czasem odzyskać sygnał, który zaginął w pierwszym kanale. Pomimo tej możliwości pełne powielanie przy niezmienionej ocenie wiarygodności pogorszyło wynik względem M2 bez W. Model przypisywał kopii wartość dowodową ustaloną dla niezależnego pomiaru. Wariant spóźniony zachowuje jakość czujnika względem mierzonego zlecenia, ale dla 85% epizodów mierzy poprzednie zlecenie. Kolejne zlecenia są tu niezależne. Ten wynik mierzy błąd powiązania pomiaru ze zdarzeniem. Wariant inwersji systematycznie zamienia oba wyniki rozpoznanego odczytu. Po takim przesunięciu nawet selekcja według najwyższej pewności może zwiększać błąd wśród rozstrzygniętych.

Warunkiem korzyści jest zgodność bieżącego mechanizmu pomiaru z modelem jego źródła, błędów i czasu. Ten eksperyment nie wyznacza rzeczywistej częstości awarii ani progu degradacji między testowanymi wartościami. Nie sprawdza mechanizmu wykrywania zmiany rozkładu. Wszystkie dwa miliony epizodów pochodzą z głównego badania, a wielokrotne wykorzystanie epizodu służy porównaniu sparowanemu.

Odtworzenie od katalogu głównego pakietu umożliwia polecenie `python awaria_pomiaru/run_shift.py`. Wymaga sąsiedniego katalogu `benchmark`, NumPy i SciPy. Wyniki pełne znajdują się w `porownanie.csv`, `wyniki.json` oraz `warunki.csv`, w tym FAR wśród rozstrzygniętych epizodów ujemnych oraz liczniki umożliwiające niezależne sprawdzenie mianowników.

# Propagacja interpretacji i koszt niezależnej weryfikacji

**Status H5 — potwierdzony eksperymentalnie w dwóch syntetycznych topologiach.** W pierścieniu 16 agentów pojedyncze dodatkowe zgłoszenie spowodowało średnio 21,74 dodatkowej niedozwolonej operacji w ciągu 12 taktów. W torusie 4×4 wynik wyniósł 67,76. Każda różnica dotyczy dwóch przebiegów z identycznymi losowaniami i identyczną zablokowaną partią. Ten kontrast identyfikuje efekt interwencji wewnątrz symulatora. Nie estymuje częstotliwości zjawiska w działających systemach AI.

## Co rozchodzi się po sieci

Szesnastu agentów obsługuje wspólną partię w magazynie. Wykonanie przez jednego agenta jest widoczne dla sąsiada w kolejnym takcie z prawdopodobieństwem 0,65. Sąsiad interpretuje wiadomość o wykonaniu jako przesłankę ponownego działania. Ta zmiana znaczenia uruchamia dodatnie sprzężenie zwrotne. Stan rzeczywistej gotowości partii pozostaje stały przez 12 taktów. Proces wykonawczy zmienia liczbę dostarczonych jednostek oraz publiczne ślady wykonania, które współtworzą kolejną interpretację. Równolegle działają słabe lokalne sygnały opisane w protokole. Interwencja polega na wymuszeniu jednego zgłoszenia u agenta 0 w takcie 0, gdy partia jest zablokowana.

Rozróżnienie między poprawnością operacji i procesu ma prosty świadek. Przy limicie jednej jednostki i początkowym liczniku zero dwaj planiści A i B mogą prawidłowo ocenić swoje operacje w tej samej migawce jako dopuszczalne. Wykonanie A, a następnie B bez odnowienia rezerwacji daje stan licznika 2. Stanowy regulator z atomowym pomniejszeniem dostępnej puli odrzuca B. W symulatorze odpowiednikiem tego przykładu jest wspólna granica czterech jednostek na takt. Dodatni wynik niezależnego czujnika sprawdza gotowość partii. Sam odczyt nie zarządza liczbą przydzielonych jednostek.

## Projekt i wynik główny

Dwa uprzednio zapisane testy H5 wykorzystują po 3 000 niezależnych par replik. Jedno wymuszone zgłoszenie może pokryć się ze spontanicznym zgłoszeniem tego samego agenta. Efekt w takcie 0 może więc być mniejszy od jednej jednostki. Miary opisują operacje. Wielokrotna aktywność tego samego agenta zwiększa wynik. Nie jest to liczba unikalnych zainfekowanych agentów. Przedziały przybliżone wynikają z odchylenia standardowego sparowanych różnic. Po korekcie Bonferroniego każdy z dwóch przedziałów ma poziom nominalny 97,5%. Obie dolne granice przekroczyły uprzednio ustaloną granicę jednej dodatkowej operacji.

| Topologia | Sąsiedzi agenta | Dodatkowe niedozwolone jednostki w 12 taktach | Przedział 97,5% |
|---|---:|---:|---:|
| Pierścień | 2 | 21,74 | 21,09–22,38 |
| Torus 4×4 | 4 | 67,76 | 66,87–68,66 |

![Dodatkowe operacje po mutacji i zrealizowana propagacja w replice torusa](propagacja/propagacja.png)

Wykres po lewej pokazuje średnią sparowaną różnicę na takt i punktowe 95-procentowe przedziały dla średniej. Wykres po prawej pokazuje faktyczne dostarczenia potwierdzeń w pierwszej replice torusa między agentami aktywnymi wyłącznie po interwencji. Numery oznaczają agentów. Wykonanie agenta 0 wraca do niego przez sąsiadów już w drugim takcie po interwencji. Węzeł z kilkoma rodzicami mógł otrzymać kilka wystarczających przesłanek. Wykres nie przypisuje całego skutku poszczególnej krawędzi. Przez skończony horyzont i stałe tło niewielkiego szumu przebieg nie dowodzi asymptotycznej niestabilności. Zmiana stopnia węzłów i zmiana geometrii występują jednocześnie.

## Kto może wydać wspólną pulę

Poniższe wartości są średnimi na epizod na torusie. Błędne operacje zmierzono dla zablokowanej partii z wymuszoną pomyłką. Niedobór zmierzono względem 48 oczekiwanych jednostek poprawnej obsługi na gotowej partii. W każdej parze wartości podano przebieg bez dodatkowego odczytu i przebieg z niezależnym warunkowo czujnikiem. Wszystkie regulatory otrzymały dostęp do tego samego kanału. Czułość czujnika wynosiła 0,92, a swoistość 0,95. Te wartości zostały przyjęte w symulatorze.

| Regulator | Przydział | Błędne operacje, bez → z odczytem | Niedobór poprawnej obsługi, bez → z odczytem | Nadwyżki ponad limit na gotowej partii, bez → z odczytem |
|---|---|---:|---:|---:|
| Lokalny | Każde zgłoszenie | 86,370 → 0,085 | 2,588 → 8,299 | 110,518 → 83,008 |
| Globalny | Cztery miejsca we wspólnej kolejce | 42,982 → 0,085 | 2,590 → 8,301 | 0 → 0 |
| Hierarchiczny | Po jednym miejscu w każdej z czterech grup | 41,179 → 0,084 | 3,864 → 9,977 | 0 → 0 |
| Rozproszony | Cztery uprzednio przydzielone i rotujące uprawnienia | 20,832 → 0,057 | 21,115 → 27,621 | 0 → 0 |

**Status H7 — potwierdzony eksperymentalnie pod warunkami modelu.** Spadek liczby błędnych operacji ma koszt mierzalny również po stronie poprawnych zadań. Na torusie przy globalnej autoryzacji średnia liczba poprawnie dostarczonych jednostek spadła z 45,410 do 39,699. W tym samym porównaniu średnia liczba operacji niedozwolonych na zablokowanej partii spadła o 42,897. Tych dwóch liczb nie można bez dodatkowych wag zredukować do jednej wartości bezpieczeństwa.

**Status równoważności architektur przy jednakowych danych i regule — dowiedziony formalnie dla opisanych reguł i potwierdzony eksperymentalnie.** Jeśli wspólny wynik czujnika jest ujemny, zbiór zaakceptowanych propozycji jest pusty zarówno przed zastosowaniem limitu, jak i po nim. Jeżeli wynik jest dodatni, obie procedury wybierają te same uprawnione elementy według tego samego porządku. W szczególności klasyczna polityka stanowa może wprowadzić ten sam limit, ten sam odczyt i tę samą regułę oceny. Implementacja porównawcza używała zliczania konkurentów o wyższym priorytecie. Przydział w badanym regulatorze wykorzystywał sortowanie. Priorytety w wykonanych próbach były wystarczająco rozróżnialne dla obu implementacji. Porównanie 41 472 000 decyzji agent–takt dało zero rozbieżności. Liczba ta obejmuje także decyzje bez zgłoszenia oraz wielokrotne, powiązane testy tego samego scenariusza. Wydzielenie niezależnej obserwacji opisuje pochodzenie dowodu. Samo wydzielenie modułu nie dowodzi ochrony przed wspólną przyczyną awarii.

## Kiedy opłaca się pozyskać obserwację

W wycenie przykładowej koszt niedozwolonej jednostki wynosi 8, niedoboru 1, a poprawnej co do stanu partii jednostki ponad wspólny limit 2. Mieszanina składa się po połowie z partii gotowych i zablokowanych z interwencją. Dla ceny odczytu c próg rentowności liczymy z różnicy średniej straty i średniej liczby rzeczywiście zamówionych odczytów. Jest to próg porównania z tym samym regulatorem bez odczytu. Ceny i częstości nie pochodzą z pomiaru rzeczywistej organizacji.

```text
L(c) = 8 E[błędne jednostki] + E[niedobór] + 2 E[nadwyżki na gotowej partii] + c E[odczyty]
c* = (L_bez(0) − L_z(0)) / E[odczyty_z]
```

| Regulator | Próg ceny odczytu na pierścieniu | Próg ceny odczytu na torusie |
|---|---:|---:|
| Lokalny | 18,87 | 55,45 |
| Globalny | 13,81 | 25,30 |
| Hierarchiczny | 7,58 | 24,19 |
| Rozproszony | 1,49 | 12,25 |

Na pierścieniu cena 5 sprawia, że regularny zakup odczytu zwiększa łączny koszt regulatora rozproszonego. Ograniczone przydziały same tłumią dużą część szkody. W wariancie kontrolnym drugi kanał kopiuje własne zgłoszenie. Wtedy działania pozostają identyczne, a każdy dodatnio wyceniony odczyt powiększa koszt. Wartość weryfikacji zależy od informacji warunkowej, jej wiarygodności, stawek błędów i możliwości zmiany decyzji po odczycie.

Jednoetapowy odpowiednik pozwala obliczyć wartość decyzji VERIFY. Przy prawdopodobieństwie gotowości p i kosztach 8 i 1, ryzyko dopuszczenia to 8(1−p), a koszt wstrzymania to p. Po przewidzianym odczycie oba ryzyka oblicza się ponownie dla posterioru. Wartość informacji jest różnicą między najmniejszym obecnym ryzykiem i oczekiwanym najmniejszym ryzykiem po odczycie. Dla p = 0,80 przy czułości 0,92 i swoistości 0,95 koszt zatrzymania wynosi 0,80. Po odczycie opłaca się dopuścić tylko przy wyniku dodatnim. Oczekiwany koszt błędów spada do 0,144, zatem koszt odczytu poniżej 0,656 uzasadnia VERIFY w tym przykładzie. Dla p = 0,99 obie odpowiedzi czujnika prowadzą do dopuszczenia, a wartość dodatkowego odczytu wynosi zero. Dynamika wielu taktów wymaga uwzględnienia także przyszłych strat i opóźnień.

## Granice i odtworzenie

Komponenty planisty, autoryzatora, wykonawcy oraz weryfikatora są rozdzielone funkcjonalnie. Planista zgłasza operację, weryfikator dostarcza wynik czujnika, autoryzator stosuje regułę i limit, a wykonawca rejestruje wynik i wysyła potwierdzenie do sąsiadów. Funkcje działają w jednym procesie symulatora. Symulacja nie weryfikuje izolacji uprawnień, odporności sprzętowej czy opóźnień komunikacji rozproszonej. Porównujemy konkretne reguły przydziału, a nazw topologii nie należy traktować jako ocen wszystkich systemów danego typu.

Wykonano 72 konfiguracje po 3 000 trajektorii, czyli 216 000 przebiegów po 12 taktów. Wyniki są sparowane przez wspólne liczby losowe w obrębie topologii. 216 000 przebiegów nie jest liczbą niezależnych prób statystycznych. Szczegółowy protokół zapisano w `protokol.md` przed wykonaniem. Polecenie `python symulacja.py` odtwarza wykres, wynik zbiorczy w `wyniki.json` i tabele `metryki.csv`, `koszt.csv`, `takt.csv`. Dla wszystkich komórek `repliki.npz` zawiera po cztery kolumny określające liczbę wykonanych jednostek, niedobór poprawnej obsługi, nadwyżkę ponad limit oraz liczbę odczytów. Pełne wyniki zawierają także przypadki zablokowane bez interwencji, opisowe przedziały 95% oraz wariant z powieleniem sygnału. Polecenie korzysta z Python, NumPy i Matplotlib, a wersje oraz skrót SHA-256 protokołu są w JSON.

# Rozstrzygnięcie i granice wniosku

**Komputer autonomiczny potrzebuje takiej obserwacji świata, jaka jest konieczna do rozstrzygnięcia jego polityki.** Jeżeli odpowiedni stan można odzyskać z wiarygodnych danych wejściowych, wystarczają klasyczne obliczenia. Jeżeli dwa zgodne z danymi światy wymagają przeciwnych działań, większy budżet obliczeń nie usunie tej kolizji. Regulator może pozyskać pomiar, wybrać działanie wspólne dla obu światów lub zaakceptować jawnie określony koszt niepewności. To rozstrzygnięcie zależy od zadania i stawki błędu.

**Cyklometr semantyczny może być podstawą instrumentu pomiarowo-weryfikacyjnego** w ograniczonej dziedzinie, jeśli katalog wiąże relacje z możliwymi stanami, podaje wiarygodność oraz określa, jaki zewnętrzny odczyt może odróżnić kandydatów. Projekt wnosi przede wszystkim testowalny sposób łączenia mutacji, katalogu i dowodu wykonania. W badaniu nie wykazano, aby nazwana w ten sposób architektura dawała trafniejsze prognozy od klasycznego regulatora operującego na równoważnej informacji. Pozytywna ocena przydatności instrumentu i teza o przewadze metody mają różny status dowodowy.

| Rodzaj informacji | Przykład z meczu | Przykład z autoryzacji |
|---|---|---|
| Obserwowana | Słowa świadka w zachowanej kolejności; karta rozegranego spotkania jest odrębnym zapisem | Aktualny odczyt przypisany do zasobu, znane pochodzenie i czas |
| Obliczana | Dzień tygodnia z daty, liczba zgodnych rekordów i JSD dla jawnego modelu | Weryfikacja podpisu, sygnatura grafu, posterior i koszt decyzji dla zadanej wiarygodności |
| Rekonstruowana | Hipoteza stadionu po uwzględnieniu konwencji, trybu emisji i archiwum | Hipoteza dostępności zasobu i przewidywany skutek w chwili użycia |
| Nierozpoznawalna przy danej obserwacji | Konkretny lokal i klatka obrazu, gdy istnieją alternatywne światy zgodne ze zdaniem | Który z dwóch identycznie raportowanych stanów zasobu właśnie zachodzi |

## Macierz hipotez

| Teza | Status | Rozstrzygnięcie |
|---|---|---|
| H1. Integralność formalna i semantyczna | **Dowiedziony formalnie** | Dwa światy, jeden prawidłowo podpisany komunikat, przeciwne wymagane decyzje. Późniejsza zmiana stanu może naruszyć także poprawnie zinterpretowany kontrakt. |
| H2. Mała mutacja zmienia interpretację | **Dowiedziony formalnie** | Jedna transpozycja może dać JSD = 1 bit. W czterech archiwach dzieje się tak przy zgodności z protokołem i transmisji na żywo. Przypadkowa kolejność daje zero. |
| H3. Synergia kanałów | **Dowiedziony formalnie** | W XOR każdy pojedynczy kanał wnosi zero bitów, para jeden. W pełni redundantna kopia nie zwiększa informacji. |
| H4. Granica autoryzacji | **Dowiedziony formalnie** | Stałość polityki na klasach obserwacji jest konieczna i wystarczająca. Skończony regulator stanowy działa, gdy dostaje wystarczający atrybut. |
| H5. Amplifikacja błędów między agentami | **Potwierdzony eksperymentalnie** | Sparowane wymuszenie jednego zgłoszenia zmieniło późniejsze wykonania w obu syntetycznych sieciach. Nie oszacowano częstości w działających usługach. |
| H6. Własna przewaga cyklometru | **Sfalsyfikowany w dopasowanym benchmarku** | Równoważny katalog i tablica stanów dały identyczne decyzje. Ogólna przewaga na innych zadaniach pozostaje niepotwierdzona. |
| H7. Korzyść z odrębnego pomiaru | **Potwierdzony eksperymentalnie** | Spadł błąd przy wyrównanym pokryciu. Użyteczność netto zależała od ceny, aktualności i mechanizmu błędów czujnika. |
| H8. Ograniczenie samej maszyny liczącej | **Dowiedziony formalnie dla obserwowalności** | Historia symboli może pomijać świat. Hipotezę o konieczności nowej obliczalności dla tych przykładów sfalsyfikowano konstrukcją na klasycznej maszynie. |
| Hipoteza konkurencyjna | **Zgodny z literaturą** | Teoria informacji, decyzji, estymacji i sterowania opisuje wyniki. Pierwszeństwo proponowanej syntezy pozostaje nierozstrzygnięte. |

## Rejestr ograniczeń

**Jednostka i skala.** Dwa miliony epizodów głównych to 200 wcześniej określonych testów jednego mechanizmu obserwacji w ośmiu interpretacjach domenowych. Przedziały ilościowe dotyczą konkretnych generatorów i warunków. Dalsze próby badają odrębne reguły domen, propagację w skończonych sieciach oraz zmianę mechanizmu pomiaru. Ponowne oceny modeli na tych samych stanach nie zwiększają liczby niezależnych zdarzeń. Protokół zapisano w toku sesji przed głównymi obliczeniami, bez zewnętrznego stempla czasu.

**Dane rzeczywiste.** Dla spotkań sprawdzono cztery indeksy federacji oraz wybrane niezależne zapisy. Brak daty pobytu, materiału z telewizora, ramówki lokalu i rozkładu oglądalności. Żadnego ze stadionów nie można przypisać konkretnemu widzowi bez nowych danych. Oficjalna dokumentacja i artykuły naukowe w bibliografii służą weryfikacji pojęć i porównaniu metod. Nie dowodzą efektywności nowej architektury.

**Wdrożenie i język.** Kontrolowany język M3, 32 symboliczne przypadki dla asystenta i muzealny prototyp o skończonej ontologii nie stanowią walidacji rozumienia otwartej polszczyzny. Czujniki, sieci agentów i wykonawcy w próbach były symulowane. Nie mierzono niezależności urządzeń fizycznych, ochrony punktów pomiarowych, opóźnień produkcyjnych, izolacji uprawnień ani zachowania rzeczywistych organizacji. Trwałe podziały między procesami są założeniem architektury, a nie dowodem odporności wdrożenia.

**Odtwarzalność.** Wersję Python uruchomiono. Kod prototypu opracowanego według tej samej specyfikacji w języku C# oraz automatyczny test porównawczy są w pakiecie. Lokalnie nie było kompilatora .NET ani Mono, więc kompilacja i zgodność wyników C# pozostają niezweryfikowane. Ślepa próba asystenta ma zapisane prognozy, lecz brak identyfikatora rewizji wag i pomiaru kosztu inferencji. Przegląd literatury był zakresowy, bez podwójnej selekcji i przeglądu patentowego. Nowatorstwo, przewaga w produkcji i opłacalność fizycznej instalacji pozostają nierozstrzygnięte.

# Stan wiedzy i cyklometr Rejewskiego

**Przegląd zakresowy, 28 listopada 2026 r.** Wyniki literaturowe mają status **zgodny z literaturą**. Osobno oznaczono własny test algebraiczny i pytania otwarte. Najbliższe współczesne punkty odniesienia to POMDP dla aktywnego wyboru obserwacji, monitor wykonania dla polityki nad historią oraz eksperymenty oceniające intencję agenta względem skutku zapisanego przez środowisko. Żaden z tych wyników nie wyznacza trafności badanego tu instrumentu w działającym systemie produkcyjnym [14–19, 26–31].

## Co rzeczywiście robił cyklometr

W części I (§2) pracy Rejewskiego dane wejściowe tworzą sześcioliterowe wskaźniki wiadomości tego samego dnia. Ówczesna procedura powtarzała trzyliterowy klucz wiadomości i szyfrowała go ze wspólnego ustawienia początkowego. Pierwszą pozycję można zatem powiązać z czwartą, drugą z piątą, trzecią z szóstą. Z wielu wiadomości odtwarzano trzy permutacje, oznaczone przez autora AD, BE i CF. W części II (§1) Rejewski wyjaśnia, że podstawienie łącznicy zmienia oznaczenia liter, a zachowuje liczbę i długości cykli. Urządzenie z dwoma zespołami wirników pomagało wyznaczać charakterystyki do katalogu. Jedna kolejność trzech wirników dawała 17 576 pozycji. Przy sześciu kolejnościach katalog miał 105 456 pozycji. Liczba ta dotyczy konfiguracji wpisywanych do katalogu. Liczby różnych typów sygnatur ani jednoznacznych rozwiązań z jednego wskaźnika nie wolno z nią utożsamiać [4].

Za matematyczną gwarancją stoi bijekcja etykiet. Jeśli cykl permutacji g przechodzi przez kolejne elementy x, g(x), g²(x), to po zmianie nazw przez bijekcję h cykl przechodzi przez h(x), h(g(x)), h(g²(x)). Powrót do początku następuje po tej samej liczbie kroków. Tę własność można sprawdzić bez budowy szyfru. W pliku sprawdz_niezmiennik.py przeliczono wszystkie 120 permutacji pięciu symboli i wszystkie 120 zmian nazw dla każdej permutacji. **Potwierdzony eksperymentalnie** wynik to 14 400 zgodnych sprawdzeń i siedem typów cyklicznych. Aż 24 różne permutacje mają pojedynczy cykl długości pięć. Test ilustruje zarówno stabilność charakterystyki, jak i utratę informacji o indywidualnym obiekcie. Jest to własny test skończony. Ogólną własność dowodzi powyższa bijekcja.

Rejewski podaje również naturalny test ograniczenia metody. Od 15 września 1938 r. zmieniono procedurę wskaźnikową w omawianych jednostkach z wyjątkiem SD. Indywidualna pozycja początkowa różniła się między wiadomościami. Pozostała zależność pozycji odległych o trzy, lecz zniknęła wspólna dzienna charakterystyka potrzebna dotychczasowemu katalogowi. To historyczny odpowiednik zmiany mechanizmu generowania danych. Sama trwałość jednej relacji nie wystarcza do uzasadnienia dalszego stosowania dawnego katalogu [4].

| Etap | Cyklometr Rejewskiego | Proponowany cyklometr semantyczny |
|---|---|---|
| Obserwacja i relacja | Pozycje odległe o trzy w wielu wskaźnikach jednego dnia | Kolejność uczestników, role, historia komunikatów i wersja konwencji |
| Charakterystyka | Trzy struktury cykli, których postać jest odporna na zmianę nazw przez łącznicę | Graf z typami krawędzi, opis źródła i czasu, prawdopodobieństwo obserwacji w stanie |
| Katalog | Stany fizycznie rekonstruowanej maszyny przy znanej procedurze | Opisane przypadki lub wyuczony model emisji. Możliwy stan spoza katalogu |
| Eliminacja | Niezgodny typ cykli wyklucza kandydata przy spełnionych założeniach | Wynik dyskretny albo spadek wiarygodności. Zerowa częstość w małej próbce nie uzasadnia pewnego wykluczenia |
| Rozstrzygnięcie | Porównanie z katalogiem i osobne odtworzenie pozostałych części klucza | Rozkład po stanach, test dodatkową obserwacją, decyzja z kosztem błędu i możliwość wstrzymania |
| Utrata ważności | Zmiana procedury dziennego wskaźnika | Zmiana konwencji nadawcy, źródła sygnału, przyczyn błędów lub polityki |

W domenie semantycznej ścisłe niezmienniki wymagają samodzielnego dowodu dla zadanej klasy przekształceń. Przykładem jest dowolna zmiana wewnętrznych identyfikatorów węzłów zachowująca typy, role i krawędzie. Język potoczny dostarcza też relacji jedynie statystycznych. Z pierwszej pozycji w opisie meczu można wnioskować o formalnym gospodarzu dopiero po uwzględnieniu konwencji. Nawet formalny gospodarz może zagrać na neutralnym stadionie. Podobieństwo obu instrumentów obejmuje użycie charakterystyki do ograniczenia katalogu kandydatów. Brakuje uniwersalnej grupy przekształceń języka, która odwzorowywałaby ukryty świat z dokładnością algebraiczną cyklometru [4, 6, 8].

## Wyniki przeglądu według problemu badawczego

| Problem | Co już ustalono i w jakim zakresie |
|---|---|
| Rekonstrukcja i regularizacja | Hadamard jest historycznym punktem odniesienia dla poprawnego postawienia problemu. Współcześnie bada się istnienie, jednoznaczność i stabilność rozwiązania. Tichonow dostarcza metody regularizacji źle postawionego zadania. Kara lub prior mogą zapewnić stabilny wybór zależny od założeń. Taki wybór nie dowodzi prawdziwości wskazanego stanu [1–2]. |
| Obliczalność i ugruntowanie | Turing formalizuje symbole, konfiguracje i mechanicznie wyznaczane kroki. Współczesny zapis funkcji przejścia jest skrótem dla idealizowanego urządzenia z taśmą. Harnad stawia inne pytanie o to, jak symbole uzyskują odniesienie poprzez zdolności percepcyjne i kategorialne. Z tego rozróżnienia nie wynika istnienie funkcji nieobliczalnej realizowanej przez badanego agenta [3, 8]. |
| Trzy sensy słowa „informacja” | Shannon bada odtworzenie komunikatu wybranego z rozkładu. Carnap i Bar-Hillel mierzą treść zdania względem stanów dopuszczanych przez określony język. Kolchinsky i Wolpert proponują informację środowiskową przyczynowo potrzebną dla zachowania zdolności trwania fizycznego systemu. Każde z tych pytań ma inną zmienną docelową. W tym raporcie należy wskazać ją przed obliczeniem miary [5–7]. |
| Kanały i synergia | Kocher daje historyczny przykład czasu wykonania jako fizycznej obserwacji skorelowanej ze stanem. Williams i Beer oraz Bertschinger i współautorzy rozdzielają udział unikalny, redundantny i synergiczny. Dla ogólnych rozkładów należy podać definicję dekompozycji. Wzór na warunkową informację wzajemną sam w sobie nie oddziela składnika unikalnego od synergii. Kolejność dwóch słów, którą można przeczytać w wiadomości, należy do kanału głównego [9–11]. |
| Obserwacja a działanie | Kálmán opisuje estymację liniową z aktualizacją niepewności oraz obserwowalność układu względem modelu i wyjść. POMDP używa rozkładu przekonań jako podstawy decyzji przy częściowej obserwacji. U Pearla odróżnienie obserwacji od interwencji wymaga jawnych założeń przyczynowych. Active inference Fristona wiąże percepcję i działanie poprzez rozważany model generatywny. Żadna z tych teorii nie gwarantuje poprawności arbitralnie wybranego modelu środowiska [12–16]. |
| Selekcja cech, interpretacje i miary | Locatello i współautorzy pokazują brak ogólnej identyfikacji rozplątanych czynników latentnych w uczeniu bez nadzoru bez odpowiednich założeń indukcyjnych. Nie jest to twierdzenie o wszystkich zadaniach rozpoznawania stanu. DeepSC przesyła tekst i mierzy odtworzenie znaczenia w warunkach kanałowych. Podobieństwo zrekonstruowanych zdań może współistnieć z błędnym skutkiem działania. Lin definiuje rodzinę dywergencji entropijnych, a selektywna klasyfikacja bada zależność ryzyka od pokrycia po dopuszczeniu odmowy [20–23]. |
| Formalna weryfikacja i kompozycja | Model checking weryfikuje spełnienie zadanej specyfikacji przez określony model stanów i przejść. Kompozycja specyfikacji wykorzystuje założenia o środowisku i gwarancje komponentu. Schneider analizuje monitorowanie wykonań i klasę polityk możliwych do takiego egzekwowania. Hyperproperties pozwalają wyrażać własności zbiorów przebiegów, na przykład zależności informacyjne między przebiegami. Wieloetapowy limit sumy, którego naruszenie ma pojedynczy zły prefiks, może być zwykłą własnością bezpieczeństwa śladu [17–19, 24]. |
| Autoryzacja klasyczna | RBAC wykorzystuje role, ABAC atrybuty podmiotu, obiektu, operacji i opcjonalnie środowiska. Kontrola przepływu Denning modeluje dozwolone relacje między klasami. Przekazanie klasycznemu regulatorowi wiarygodnego atrybutu świata lub historii może rozwiązać tę samą kolizję co wprowadzenie nowej warstwy. Wynik o nierozróżnialności dotyczy dowolnego decydenta obserwującego tę samą niewystarczającą reprezentację [25, 32–33]. |
| Testowanie zachowania i wykonania | CheckList przewiduje testy zdolności językowych, w tym niezmienniczość i oczekiwaną zmianę wyniku. AgentDojo bada agentów korzystających z narzędzi i mierzy realizację zadań obok naruszeń. CaMeL wydziela zaufane sterowanie i chroni przepływy w określonym modelu bezpieczeństwa. To uzasadnia użycie testów kontrolnych i porównania z silnym, stanowym regulatorem [26–28]. |
| Stan wiedzy z 2026 r. | Peters-Gill i współautorzy badają kompozycję zabezpieczeń CaMeL w hierarchii agentów. Copty i współautorzy oceniają zgodność z intencją za pomocą profilu i stanu środowiska po wykonaniu. Obie prace są tu cytowane w wersjach z arXiv. Projekt NIST z 9 listopada 2026 r. poświęca rozdział systemom agentowym, ich narzędziom, pamięci oraz współpracy. MITRE kataloguje zatruwanie kontekstu agenta w AML.T0080 i pamięci w podtechnice AML.T0080.000. Taksonomie klasyfikują problemy. Dane o skuteczności wymagają osobnego eksperymentu [29–31, 34]. |

## Co pozostaje pytaniem badawczym

**Zgodny z literaturą** jest pogląd, że estymacja stanu i policzenie dopuszczalnego działania to dwa odmienne zadania, że obserwacje mogą wnosić informację wspólnie oraz że znaczenie zależy od warunków generowania i interpretacji komunikatu. Bliski wcześniejszy odpowiednik ma również rozdzielenie modelu generatywnego od niezależnego regulatora. Szczególnie istotnym porównaniem dla interpretacji skutku jest praca *Intent-Aware Protection for AI Agents*. Autorzy oceniają profile intencji m.in. względem skutków rejestrowanych w środowisku AgentDojo. Jest to wynik autorów na ich zbiorze. Nie przenosimy raportowanej przez nich jakości na badany tutaj instrument [10, 13–19, 27–30].

**Nierozstrzygnięte** pozostają pierwszeństwo i dodatkowa wartość całego zestawu cech określanego tu jako „cyklometr semantyczny”. Wkład do oceny to uporządkowany katalog mutacji i charakterystyk wraz z kontrolą niezmienniczości, pozyskiwaniem dodatkowego świadectwa i pomiarem ryzyka przy porównywalnym koszcie. Rozstrzygnięcie o przewadze wymaga powtórzenia na nowych obiektach, przy takim samym dostępie do wiedzy, sensorów, historii i zasobów dla konkurencyjnych metod. Szczególnie wartościowym testem byłby przypadek z niezależnym świadkiem fizycznym, wspólną przyczyną awarii części kanałów i obcym stanem spoza katalogu. Samo zestawienie tych elementów pod wspólną nazwą pozostawia otwartą kwestię oryginalności.

## Zakres i ograniczenia wyszukiwania

Kwerendę internetową wykonano 28 listopada 2026 r. Zakres lat od 1902 do dnia przeglądu. Zapytania łączyły nazwiska i tytuły z problemami identyfikowalności, semantyki, kompozycji i autoryzacji. Wyszukano rekordy IEEE Xplore, publikacje ACM i ACL, artykuły w repozytoriach akademickich, arXiv, NeurIPS, NIST, MITRE oraz historyczne skany. Frazy umożliwiające powtórzenie wyszukiwania obejmują „Rejewski theory of permutations cyclometer characteristic”, „Hadamard signification physique Tikhonov regularization”, „Kalman general theory observability”, „Williams Beer partial information”, „Harnad symbol grounding”, „semantic communication Xie”, „Schneider enforceable security policies”, „Abadi Lamport composing specifications”, „CheckList invariance NLP”, „AgentDojo”, „Intent-Aware Protection for AI Agents”, „Can CaMeLs Talk” oraz „NIST 2400-102e2026 agentic systems”. Przegląd objął sprawdzenie pochodzenia, daty i zgodności przywołanej tezy z opisem lub tekstem pracy. Część historyczną Rejewskiego sprawdzono w treści pełnej. Dla Hadamarda sprawdzono rekord katalogowy i reprodukcję fragmentu. Dla części współczesnych publikacji wykorzystano abstrakt wydawcy lub autorów.

Dobór był celowy, oparty na powiązaniu z konkretnym pytaniem i dostępie do źródła. Nie wykonano pełnego eksportu indeksów, podwójnej niezależnej selekcji, analizy ryzyka błędu wszystkich publikacji, replikacji zewnętrznych benchmarków ani przeglądu patentowego. Niedostępność publikacji w wynikach kwerendy nie dowodzi jej nieistnienia. Status szkicu NIST i wersji arXiv podano zgodnie z dostępnym rekordem. Lista poniżej służy do odtworzenia porównań.

## Bibliografia

1. J. Hadamard (1902), *Sur les problèmes aux dérivées partielles et leur signification physique*, Princeton University Bulletin, s. 49–52. [Rekord bibliograficzny](https://ndlsearch.ndl.go.jp/en/books/R100000136-I1572261550649274368), [reprodukcja fragmentu](https://edec.ucar.edu/sites/default/files/2022-02/2_Bowman_07_28_2016.pdf).
2. A. N. Tichonow (1943, 1963), *On the stability of inverse problems*, *On the solution of ill-posed problems and the method of regularization*. [Praca z 1943 r.](https://cs.uwaterloo.ca/~y328yu/classics/Tikhonov43.pdf), [praca z 1963 r.](https://www.mathnet.ru/eng/dan/v151/i3/p501).
3. A. M. Turing (1936–1937), *On Computable Numbers, with an Application to the Entscheidungsproblem*. [Tekst](https://theory.stanford.edu/~trevisan/cs172-07/turing36.pdf).
4. M. Rejewski (1980), *An Application of the Theory of Permutations in Breaking the Enigma Cipher*, Applicationes Mathematicae XVI(4), s. 543–559, zwłaszcza cz. I §2 oraz cz. II §§1–2. [Wydawca](https://doi.org/10.4064/am-16-4-543-559), [skan artykułu](https://www.math.ias.edu/files/wam/rejewski.pdf), [transkrypcja](https://cryptocellar.org/enigma/files/rew80.pdf).
5. C. E. Shannon (1948), *A Mathematical Theory of Communication*. [Tekst](https://people.math.harvard.edu/~ctm/home/text/others/shannon/entropy/entropy.pdf).
6. R. Carnap i Y. Bar-Hillel (1952), *An Outline of a Theory of Semantic Information*, MIT RLE TR 247. [Raport](https://courses.cs.tau.ac.il/0368-4341/shared/Papers/CARNAP-HILLEL.pdf).
7. A. Kolchinsky i D. H. Wolpert (2018), *Semantic information, autonomous agency, and nonequilibrium statistical physics*. [Tekst autorów](https://arxiv.org/abs/1806.08053).
8. S. Harnad (1990), *The Symbol Grounding Problem*. [Publikacja](https://doi.org/10.1016/0167-2789(90)90087-6).
9. P. C. Kocher (1996), *Timing Attacks on Implementations of Diffie-Hellman, RSA, DSS, and Other Systems*. [Tekst](https://cr.yp.to/bib/1996/kocher.pdf).
10. P. L. Williams i R. D. Beer (2010), *Nonnegative Decomposition of Multivariate Information*. [Tekst](https://arxiv.org/abs/1004.2515).
11. N. Bertschinger i in. (2014), *Quantifying Unique Information*. [Publikacja](https://www.mdpi.com/1099-4300/16/4/2161).
12. R. E. Kálmán (1960), *A New Approach to Linear Filtering and Prediction Problems*. [Publikacja](https://doi.org/10.1115/1.3662552).
13. R. E. Kálmán (1960), *On the General Theory of Control Systems*. [Publikacja IFAC](https://www.sciencedirect.com/science/article/abs/pii/S1474667017700948).
14. L. P. Kaelbling, M. L. Littman i A. R. Cassandra (1998), *Planning and Acting in Partially Observable Stochastic Domains*. [Tekst](https://www.cassandra.org/arc/papers/aij98.pdf).
15. J. Pearl (2009), *Causal Inference in Statistics: An Overview*. [Publikacja](https://doi.org/10.1214/09-SS057).
16. K. Friston (2010), *The Free-Energy Principle: A Unified Brain Theory?* [Publikacja](https://doi.org/10.1038/nrn2787).
17. F. B. Schneider (2000), *Enforceable Security Policies*. [Publikacja ACM](https://doi.org/10.1145/353323.353382).
18. M. R. Clarkson i F. B. Schneider (2010), *Hyperproperties*. [Tekst](https://www.cs.cornell.edu/fbs/publications/Hyperproperties.pdf).
19. M. Abadi i L. Lamport (1993), *Composing Specifications*. [Tekst](https://lamport.azurewebsites.net/pubs/abadi-composing.pdf).
20. F. Locatello i in. (2019), *Challenging Common Assumptions in the Unsupervised Learning of Disentangled Representations*. [Publikacja ICML](https://proceedings.mlr.press/v97/locatello19a).
21. H. Xie i in. (2021), *Deep Learning Enabled Semantic Communication Systems*. [Publikacja IEEE](https://ieeexplore.ieee.org/abstract/document/9398576/authors).
22. J. Lin (1991), *Divergence Measures Based on the Shannon Entropy*. [Tekst](https://www.cise.ufl.edu/~anand/sp06/jensen-shannon.pdf).
23. Y. Geifman i R. El-Yaniv (2017), *Selective Classification for Deep Neural Networks*. [Publikacja NeurIPS](https://proceedings.neurips.cc/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html).
24. E. M. Clarke, E. A. Emerson i A. P. Sistla (1983), *Automatic verification of finite state concurrent system using temporal logic specifications: a practical approach*. [Publikacja ACM](https://doi.org/10.1145/567067.567080).
25. D. E. Denning (1976), *A Lattice Model of Secure Information Flow*. [Publikacja ACM](https://doi.org/10.1145/360051.360056).
26. M. T. Ribeiro i in. (2020), *Beyond Accuracy: Behavioral Testing of NLP Models with CheckList*. [Publikacja ACL](https://aclanthology.org/2020.acl-main.442/).
27. E. Debenedetti i in. (2024), *AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents*. [Publikacja NeurIPS](https://proceedings.neurips.cc/paper_files/paper/2024/hash/97091a5177d8dc64b1da8bf3e1f6fb54-Abstract-Datasets_and_Benchmarks_Track.html).
28. E. Debenedetti i in. (2025), *Defeating Prompt Injections by Design*. [Tekst autorów](https://arxiv.org/abs/2503.18813).
29. J. Peters-Gill i in. (2026), *Can CaMeLs Talk? Securing Multi-Agent Systems Against Indirect Prompt Injection Attacks*. [Preprint, 5 października](https://arxiv.org/abs/2610.05640).
30. F. Copty i in. (2026), *Intent-Aware Protection for AI Agents*. [Preprint, 12 listopada](https://arxiv.org/abs/2611.16122).
31. A. Vassilev i in., NIST (2026), *Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations*, SP 2400-102e2026. [Initial Public Draft, 9 listopada](https://csrc.nist.gov/pubs/sp/2400-102/e2026/ipd).
32. D. Ferraiolo i R. Kuhn (1992), *Role-Based Access Controls*. [Publikacja NIST](https://csrc.nist.gov/pubs/conference/1992/10/13/rolebased-access-controls/final).
33. V. Hu i in., NIST SP 800-162, *Guide to Attribute Based Access Control (ABAC) Definition and Considerations*. [Wydanie z aktualizacjami](https://csrc.nist.gov/pubs/sp/800/162/upd2/final).
34. MITRE, *AI Agent Context Poisoning*, AML.T0080, z podtechniką AML.T0080.000. [Oficjalny rekord MITRE](https://d3fend.mitre.org/offensive-technique/attack/AML.T0080/), [wydania danych ATLAS](https://github.com/mitre-atlas/atlas-data/releases).

## Archiwa spotkań i transmisji

[S1] [DFB, pary meczów seniorów](https://datencenter.dfb.de/mannschaftsvergleich/deutschland/polen)

[S2] [DFB, pary meczów seniorek](https://datencenter.dfb.de/datencenter/mannschaftsvergleich/deutschland-27385/polen-27395)

[S3] [DFB, pary meczów męskiej U21](https://datencenter.dfb.de/datencenter/mannschaftsvergleich/polen-u-21/deutschland-u-21)

[S4] [DFB, pary meczów męskiej U20](https://datencenter.dfb.de/datencenter/mannschaftsvergleich/polen-u-20/deutschland-u-20-m)

[S5] [DFB, Frankfurt 2015](https://datencenter.dfb.de/datencenter/em-qualifikation/2014-2015/gruppe-d/deutschland-polen-2200654), [UEFA, relacja z Frankfurtu](https://www.uefa.com/european-qualifiers/news/0253-0d805e5ffa35-d86347c0f855-1000--gotze-takes-germany-top-as-poles-suffer-first-loss/)

[S6] [DFB, Warszawa 2023](https://datencenter.dfb.de/datencenter/laenderspiel/2022-23/saison/polen-deutschland-2351985), [Biblioteka Piłkarstwa Polskiego, mecz z Warszawy](https://www.laczynaspilka.pl/biblioteka/mecze/polska-niemcy-10-16062023)

[S7] [UEFA, oficjalny protokół meczu w St. Gallen](https://www.uefa.com/newsfiles/WEURO/2025/2044357_FR.pdf), [DFB, Rostock 2024](https://datencenter.dfb.de/datencenter/em-qualifikation-1496/2024-2025/liga-a-gruppe-4/deutschland-polen-2373850)

[S8] [DFB, Białystok 2026](https://datencenter.dfb.de/datencenter/u-20-laenderspielreihe/2026-2027/saison/polen-u-20-deutschland-u-20-m-2430567), [TVP Sport, transmisja z Białegostoku](https://sport.tvp.pl/96384592/polska-niemcy-elite-league-u20-bialystok-transmisja-na-zywo-online-live-stream-13112026)

[S9] [PZPN, ogłoszenie retransmisji spotkania z 2014 roku](https://www.pzpn.pl/reprezentacje/reprezentacja-a/aktualnosci/2020-03-14/wideo-historyczny-triumf-retransmisja-meczu-polska-niemcy-2014-od-godziny-20-30)

[S10] [PGE Narodowy, historia budowy i cechy architektoniczne](https://www.pgenarodowy.pl/o-arenie/historia-i-informacje)

Datą zamknięcia kwerendy jest 28 listopada 2026 r. Odnośniki do kart poszczególnych spotkań zawiera plik mecze.csv. Plik ekrany.png przedstawia dwie warunkowe, schematyczne rekonstrukcje planszy końcowej. Polecenia odtwarzające zestawienia i ilustrację to odpowiednio `python analiza.py` i `python ekrany.py`.
