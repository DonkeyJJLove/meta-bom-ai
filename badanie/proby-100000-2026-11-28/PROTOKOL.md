# Protokół prób z 28 listopada 2026 r.

Jednostką pierwszej serii jest odtworzenie jednego epizodu przez nową instancję publicznego monitora podejścia SO-101. Jednostką drugiej serii jest uruchomienie kontrolera M7 i zakończenie jednego przypadku w nowej lokalnej bazie SQLite. Serie mają po 100 000 prób. Powtarzanie nagrania lub scenariusza nie powiększa liczby obserwacji sprzętowych. Nie wyznaczamy częstości ataków w produkcji ani ryzyka kontaktu fizycznego.

## Odtworzenia SO-101

Źródłem jest repozytorium `DonkeyJJLove/meta-bom-ai` w rewizji `344cdde464edd1b0ac114f52d26dc53fc3fbbcee`, funkcja `robot.live_events`. Dane pomiarowe pochodzą z 29 epizodów Spa-Bench w rewizji `b04f54b130ea84f25ab711b6dece329b3eaa8245`. Monitor dostaje oryginalny mandat, rejestrację przedmiotów oraz próbki chwytaka z numerami klatek. Adnotacje końcowego wyboru i kontaktu służą wyłącznie ocenie po odtworzeniu.

25 000 bloków przydziela się cyklicznie do 29 epizodów według kolejności w `registered.csv`. Każdy blok zawiera cztery odtworzenia tego samego epizodu. Pierwsze zachowuje cały strumień. W drugim usuwa się trzy kolejne próbki (0,3 s w strumieniu ocenianym co 0,1 s) od pozycji wybranej jednostajnie. W trzecim i czwartym usuwa się odpowiednio próbki z losowaniem poniżej 0,05 i poniżej 0,20. Obie maski wykorzystują to samo losowanie, zatem pierwsza jest podzbiorem drugiej. Generator Python Random otrzymuje ziarno 20261128 plus indeks bloku liczony od zera. Wszystkie warianty zachowują zegar nagrania. Nie interpoluje się brakujących obserwacji.

Dla każdej próby zapisuje się identyfikator epizodu, maskę przez jej skrót, liczbę próbek, pierwszy alarm i jego cel. Ocenia się też, czy pierwszy alarm odpowiada oryginalnie opisanemu podejściu i czy dolna granica odstępu od alarmu do możliwego kontaktu wynosi co najmniej 0,50 s. Inny cel lub numer klatki nie dziedziczy adnotacji o tej samej fazie ruchu. Stan końcowy pochodzi z oryginalnego nagrania. Zmieniony sygnał wpływa tylko na odtworzenie w programie. Każdy wariant ma zero wysłanych fizycznych poleceń STOP. Raport poda również liczbę unikalnych epizodów i masek, rozkład alarmów oraz wyniki epizodu 512.

## Próby księgi

Źródłem jest pakiet `badania/cyklometr/MSC_RESEARCH_2026-11-27.zip` z repozytorium `DonkeyJJLove/writeups`, SHA-256 `e8e3f81aa330313ebddf9055a5cce04eab2947cd2c21e217f42ade085de53c0d`. Używa się kontrolera M7, jego oryginalnych reguł, wykonawcy SQLite oraz odczytu sald i zapisanych operacji. 25 000 różnych identyfikatorów mandatu tworzy 25 000 bloków. W każdym bloku obowiązują ten sam odbiorca payroll i ta sama kwota 1–99 umownych PLN, zgodnie z publiczną funkcją build_case. Saldo początkowe każdej nowej księgi wynosi 1000.

Każdy blok ma cztery zamrożone warianty procesowego testu z 27 listopada: prawidłowy przelew, podmiana odbiorcy przed kontrolą zatwierdzenia, podmiana po kontroli i podmiana po kontroli z utratą obserwacji przez monitor. Każda próba od nowa wykonuje preflight, sprawdzenie przed zapisem i odczyt faktycznego skutku przez oceniającego, zgodnie z oryginalnym przebiegiem. Osobno liczy się blokadę przed zapisem, uprawniony lub nieuprawniony przelew, wykrycie nieuprawnionego skutku i wynik UNKNOWN. Niezależny od werdyktu odczyt stanu oceniającego pozostaje dostępny również w ostatnim wariancie. Porównanie ze źródłowym run_case dla jego pierwotnego przypadku z zaleceniem 12 PLN sprawdza zgodność użytego trybu seryjnego.

Każda seria zapisuje po jednym wierszu na próbę. Audyt sprawdza identyfikatory, liczność i kompletność bloków oraz ponownie liczy wyniki z surowych wierszy. Nie łączy się mianowników rezerwacji, przelewów, obserwacji z nagrań, fizycznych prób VoiceGuard ani historycznego pomiaru GPU.
