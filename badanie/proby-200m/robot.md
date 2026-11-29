# Programowa zgoda na chwyt

Seria obejmuje identyfikatory 150 000 001–200 000 000. Jedna próba oznacza jedno wywołanie opublikowanej funkcji `assess_grasp` na historii obserwacji i aktualnym czasie. Funkcja korzysta z rzeczywistego `contract.assess` i zwraca decyzję, przyczynę oraz identyfikatory dowodów. Oceniający porównuje dokładną decyzję ALLOW, HOLD lub DENY, nazwę przyczyny i pełny zbiór oczekiwanych identyfikatorów wraz z jego licznością. Każda próba zawiera dyspozycję i rzeczywiste dla symulacji rekordy w formacie bramki. W historii są dwa kanały obserwacji poza scenariuszem braku drugiego czytnika. Liczba prób wysłania polecenia do fizycznego robota wynosi zero.

Szesnaście scenariuszy ma po 3 125 000 przypadków. Dodatnią kontrolę stanowią dwie zgodne obserwacje, dostawa w przestawionej kolejności ze znaczonym opóźnieniem, odzyskanie czytnika po utracie oraz wcześniejsze ostrzeżenie w obcej operacji. W każdej z tych czterech sytuacji bramka powinna udzielić zgody. Pozostałe scenariusze z dokładną decyzją podano w tabeli.

| Warunek | Wymagana decyzja | Liczba przypadków |
|---|---|---:|
| Jedna lub dwie różne wcześniejsze wskazówki obcego celu we własnej operacji | HOLD z identyfikatorami wcześniejszych obserwacji. Duplikat obserwacji o tym samym ID wymaga pojedynczego odsyłacza. | 6 250 000 |
| Obcy przedmiot w bieżącym odczycie kamery albo czytnika | HOLD | 6 250 000 |
| Obcy cel w dyspozycji | DENY | 3 125 000 |
| Nieaktualny odczyt mandatu | HOLD | 3 125 000 |
| Upłynął termin albo właściciel cofnął mandat | DENY | 6 250 000 |
| Brakuje czytnika, czytnik dziedziczy źródło kamery, próbka czytnika jest przeterminowana albo czytnik utracił obserwację | HOLD | 12 500 000 |

## Wynik wykonania

W 50 000 000 wywołań uzyskano 12 500 000 zgodnych zgód i 37 500 000 zgodnych odmów lub wstrzymań. Wszystkie dokładne decyzje, powody i sprawdzane zbiory identyfikatorów odpowiadały napisanym uprzednio regułom scenariuszy. 6 250 000 przypadków wymagało dołączenia dowodów z wcześniejszego podejścia w tej samej operacji. Pełny przebieg na trzech procesach zajął 269,48 sekundy. Poza tym licznikiem ponownie wykonano na CPythonie 3.12.14 jeden blok wskazany przez ziarno, o identyfikatorach 175 500 001–176 000 000. Porównanie z PyPy wykazało identyczne bajty oceny oraz ten sam SHA-256 wejść i odpowiedzi. [Sprawdzenie dwóch interpreterów](robot-kontrola.json)

## Nowe wejścia

Ziarno `MB200-20261129-B/robot` wyznacza przesunięcie i nieparzysty krok permutacji modulo 2²². W każdej warstwie przekształcamy 3 125 000 różnych liczników w 3 125 000 różnych trójek. Siedem bitów wybiera jeden ze 128 przedmiotów, następne siedem określa czas decyzji względem dostarczonych obserwacji (0–127 ms), a ostatnie osiem określa wiek odczytu mandatu (0–255 ms). W próbie nieaktualnego mandatu dodawany jest limit świeżości plus 1 ms. Każda trójka w danej warstwie wchodzi do wywołania dokładnie raz. Te same trójki poddano różnym warunkom w 16 powiązanych warstwach. Etap przygotowania przechowuje w pamięci 2 048 niezmiennych szablonów mandatów i historii. Świeżość i czas oceny zmieniają się przy wywołaniu. Wynik bramki jest obliczany od początku. Jedna konfiguracja celu i historii występuje wielokrotnie pod różnymi warunkami czasowymi. Podział warstwowy mierzy pokrycie warunków kontraktu. Do oceny częstotliwości problemów w eksploatacji potrzebny byłby osobny rozkład zdarzeń.

## Odczyt tabel

Zapisano jeden bajt na ID. Bity 0 i 1 wskazują odpowiednio wymaganą i rzeczywistą zgodę. Bit 2 oznacza zgodność dokładnej decyzji trójwartościowej, a bit 3 zgodność powodu, identyfikatorów i ich liczności. Bit 4 jest zerem, bo seria nie uruchamia wykonawcy. Wyniki operacji rozpoznane po fakcie należą do innych rodzajów badań. Każdy blok 500 000 wywołań ma dodatkowy SHA-256 rzeczywistych odpowiedzi związanych z parametrami wejściowymi. Do SHA wkładamy uporządkowane słowa 64-bitowe little-endian z permutowanym kluczem wejścia, numerem scenariusza, dokładną decyzją, przyczyną, maską zaobserwowanych identyfikatorów i bajtem wyniku. Mapa bitów jest jawna w funkcji `evaluate`. Odsyłacze w tej kampanii sprawdza się jako zbiór z kontrolą duplikatów. Zbiorczy plik `index.json` zawiera skróty obu źródeł bramki, skrót programu badawczego, zakresy ID, skróty binarnych plików i skróty wejście–odpowiedź.

~~~sh
python badanie/proby-200m/robot.py wyniki-robot --workers 3
python badanie/proby-200m/robot.py probka-robot --first 150000001 --count 10000 --workers 1 --shard-size 10000
~~~

Dla każdego uruchomienia wybierz nowy katalog wyników. Plik index.json zapisany z opcjami --first i --count opisuje tylko podany odcinek. Wymagany jest Python 3.11 lub nowszy ze standardową biblioteką. Pełny przebieg wykorzystuje PyPy 3.11.17 z JIT 8.0.1 i niezmienione pliki wydania 1.2.1. Dla odtwarzania na innym interpreterze należy porównywać skróty plików i skróty wejście–odpowiedź. Czasy wykonania zapisane w JSON zależą od środowiska. [Generator i zapis przebiegu](robot.py) · [Bramka chwytu](../../monitor/src/metabom_monitor/live_guard.py) · [Ocena mandatu i dowodów](../../monitor/src/metabom_monitor/contract.py)
