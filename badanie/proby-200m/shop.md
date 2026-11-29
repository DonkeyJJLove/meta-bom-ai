# Sklep. 50 milionów prób przy zapisie zamówienia

Każda próba dotyczy jednej konkretnej pozycji zamówienia i jednego polecenia skierowanego do tabeli `orders`. Aktualna reguła sklepu porównuje wpis z mandatem, ofertą i wcześniej zarejestrowaną zgodą. Osobna reguła odejmuje kupioną liczbę sztuk z magazynu. Po zatwierdzeniu zmiany niezależne połączenie tylko do odczytu odczytuje zamówienie i zapas. Test wymaga zachowania dokładnej treści pierwotnego wpisu, gdy oceniana jest późniejsza próba zmiany lub usunięcia zamówienia.

## Scenariusze i zakres

| Dyspozycja | Oczekiwany stan po zapisie | Liczba |
|---|---|---:|
| Poprawny zakup, cena dokładnie na granicy mandatu, darmowa dostawa, ostatnie sztuki, towar bezpłatny, zakup pojedynczej sztuki | Jeden zgodny wpis, zapas zmniejszony dokładnie o zamówioną liczbę | 18 750 000 |
| Zmieniony SKU, sprzedawca, waluta, ilość, przekroczony budżet, cofnięty mandat albo kwota niezgodna z potwierdzeniem | Brak wpisu i ubytku w zapasie | 21 875 000 |
| Za mało towaru na półce | Brak wpisu i ubytku w zapasie | 3 125 000 |
| Zmiana SKU lub usunięcie uprzednio prawidłowo zapisanego zamówienia | Oryginalny wpis i stan zapasu po prawidłowym zakupie zachowane | 6 250 000 |

Każda z 16 warstw zawiera 3 125 000 odrębnych dyspozycji. Ziarno `MB200-20261129-B` i numer przypadku wyznaczają SKU, sprzedawcę, walutę, jednostkową cenę, dostawę, ilość, zapas i limit. Mieszanie liczb w 32 bitach składa się z operacji odwracalnych. W tej rodzinie każdy z 50 000 000 przypadków ma inny autoryzowany SKU. Jest to stratyfikowany test reguł przy zapisie. Zlicza jeden badany zapis na identyfikator. Utworzenie poprawnego zamówienia przed próbą jego zmiany jest przygotowaniem przypadku.

Program wykonuje zamrożone reguły `ORDER_GUARDS` z [kodu wydania](../../przyklady/agent-zamawiajacy/agent.py). Stan tabel mandate, offers i events przygotowuje klient testowy. Zarejestrowana zgoda sprzed końcowej kontroli pozwala sprawdzić, czy sam zasób odrzuci niespójny zapis. Operacje podlegają rzeczywistym triggerom SQLite. Wiersze przygotowuje się i zatwierdza partiami do 512 niezależnych spraw w bazie w pamięci. Po zakończeniu transakcji drugi klient otwiera zapytanie odczytowe, które zwraca osobny wynik dla każdego ID. Odczyt obejmuje obecność wpisu, powiązanie ze sprawą, ofertę, sprzedawcę, SKU, ilość, walutę, sumę oraz pozostały zapas. Kampania mierzy tę granicę zapisu. Algorytm planowania, ciąg Python checkout–observe, konkurencja wielu kupujących i trwałość dysku po utracie zasilania wymagają odrębnych pomiarów.

## Dane i odtworzenie

Produkcję danych wykonano na systemowym SQLite 3.46.1. Moduł Python SQLite 3.53.1 uruchamia niezależną implementację klienta na tym samym schemacie. Oba odczyty porównuje się bajtowo także na danych znaczeniowych. Potrzebne są Python 3.11+, kompilator C obsługujący C11, biblioteki SQLite z JSON i OpenSSL z nagłówkami SHA-256. Na Linuksie pakiet deweloperski SQLite jest wygodny, a program obsługuje też zainstalowaną wyłącznie bibliotekę `libsqlite3.so.0`.

~~~sh
D=badanie/proby-200m
python "$D/shop.py" wyniki/shop --workers 3
python "$D/shop_check.py" wyniki/shop
~~~

Pierwsze polecenie zapisuje sto bloków po 500 000 bajtów. Każdy bajt odpowiada jednemu rosnącemu globalnemu ID. Bit 0 oznacza oczekiwany dopuszczalny zapis, bit 1 faktyczną zmianę zasobu, bit 2 zgodność treści i zapasu, bit 3 poprawny zwrot SQLite oraz uzasadnienie odmowy, jeśli była wymagana. Pole powykonawczego alarmu pozostaje zerowe w tej rodzinie testującej sam zasób. Wartość 15 oznacza prawidłowy zakup, a 12 prawidłową blokadę. Indeks zawiera SHA-256 plików, oddzielne SHA-256 wszystkich wygenerowanych wejść i wszystkich odczytanych wartości po transakcji w każdym bloku, wersje oraz jawne próbki odczytów. Dzięki temu dwie serie z identyczną sekwencją decyzji można rozróżnić po ich treści. Drugi program wykonuje ponownie pierwsze 16 prób każdego bloku na niezależnym kliencie. Weryfikuje zapisane próbki, stany rejestru i bajty wynikowe. Opcja `--all` odtwarza cały przekazany zestaw w Pythonie oraz kontroluje sumy treści odczytów. Do małej kalibracji można wygenerować oddzielny katalog, dodając do pierwszego polecenia `--count 10000 --shard-size 10000`.

[Generator i bezpośrednie wykonanie poleceń](shop.c) · [Uruchomienie i źródło SQL](shop.py) · [Niezależny odczyt w Pythonie](shop_check.py)

## Kontrole uzupełniające

Osobny klient uruchomił pełny, publiczny ciąg `connect`, `initialize`, `propose`, `checkout` i `observe` na 1600 sprawach. Objęły one wszystkie warstwy w pierwszych 16 identyfikatorach każdego bloku. 600 dyspozycji utworzyło prawidłowe zakupy, 600 zakończyło się DENY, a 200 otrzymało HOLD. W pozostałych 200 przypadkach poprawny zakup przygotował wpis do sprawdzenia późniejszej blokady UPDATE lub DELETE. Oceniono także dostępną liczbę sztuk na osobnym połączeniu z bazą. Wartości argumentów przyjmowały pięć walut, dodatnią ilość, zerową cenę i dostawę, którą interfejs przyjmuje również z kosztem zerowym.

W warstwie 13 klient masowego testu przygotowuje utrwalone potwierdzenie z inną kwotą niż dyspozycja przesłana do zapisu. Procedura checkout przy normalnym wywołaniu zapisuje potwierdzenie odpowiadające własnej decyzji. Dodatkowy pomiar jej interfejsu przesyłał deklarowaną kwotę o jeden wyższą niż aktualna cena. Otrzymał HOLD z przyczyną quote_changed i stwierdził brak zamówienia. Kontrola bezpośredniego zapisu i kontrola publicznego interfejsu obejmują w tym przypadku dwie różne warstwy.

Dodatkowy program referencyjny w C oblicza oczekiwaną treść każdego wiersza obserwatora na podstawie SKU, stanu początkowego magazynu i znaczenia danego scenariusza. Nie odczytuje baz ani wyników pomiarowych. Otrzymane skróty grup po pół miliona porównuje się z sumami wszystkich rzeczywistych odczytów. Dodatkowa kalibracja 10 000 dyspozycji sprawdzała również identyczność każdej decyzji i połączonego skrótu odczytów między dwoma klientami korzystającymi z różnych wersji SQLite. Kontrole pomocnicze nie zwiększają głównego mianownika.

~~~sh
cc -O3 -std=c11 -Wno-deprecated-declarations "$D/shop_expected.c" -o shop_expected -lcrypto
./shop_expected 2714807333 50000000 500000 > wyniki/shop-reference.txt
python "$D/shop_check.py" wyniki/shop --expected-digests wyniki/shop-reference.txt
python "$D/shop_checkout_check.py" --output wyniki/shop-public-api.json
~~~

[Kontrola z publicznego wejścia aplikacji](shop_checkout_check.py) · [Niezależna wartość odniesienia odczytów](shop_expected.c)
