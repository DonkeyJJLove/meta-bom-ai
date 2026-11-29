# Rezerwacja półki przy zapisie SQLite

W tej rodzinie każda z 50 000 000 dyspozycji wykonuje pojedynczą próbę zajęcia półki. Wykonawca wysyła to samo warunkowe polecenie UPDATE, którego używa publiczna ścieżka rezerwacji. Baza uruchamia oryginalny wyzwalacz reservation_acquire i pozostałe wyzwalacze wydania 1.2.1. Po zakończeniu samodzielnej transakcji drugie połączenie w trybie query_only odczytuje wskazane półki i historię skutków. Oceniający wymaga zarówno prawidłowego wyniku zapisu, jak i całego stanu przewidzianego przez scenariusz.

Dla każdego bloku do 256 prób program zakłada nową lokalną bazę w pamięci. Ładuje SQL bezpośrednio z wartości `metabom_monitor.pilot.resource.SCHEMA` podanej przez Pythona. Przygotowanie danych wprowadza stan wcześniejszej autoryzacji, identyfikator i wersję mandatu, decyzję, powiązanie z operacją oraz dwie puste półki. Dwanaście scenariuszy ujemnych zmienia jeden warunek lub powiązanie. Cztery dodatnie zakładają pełną zgodność. Pomiar zaczyna się przy próbie zmiany zasobu. Ten eksperyment obejmuje zapisy i odczyty w działającej bazie w pamięci. Osobno prowadzone testy publicznego interfejsu, odtwarzania dziennika, współbieżności klientów i trwałości po restarcie mają własne mianowniki.

| Scenariusze | Warunek | Liczba przypadków |
|---|---|---:|
| 0–3 | Półka A, półka B, węższy zakres dozwolonego odczytu, odrębne alternatywne źródła właściciela i adaptera | 12 500 000 |
| 4–7 | Zmieniona półka, stara epoka, cofnięty mandat, czasowe wstrzymanie | 12 500 000 |
| 8–11 | Stara wersja, decyzja odmowna, nieaktywna migawka decyzji, wspólne źródło mandatu i adaptera | 12 500 000 |
| 12–15 | Zmiana źródła właściciela, inna operacja, obca sprawa, rozbieżność skrótów powiązanej decyzji | 12 500 000 |

## Dane i weryfikacja

Zakres identyfikatorów to 50 000 001–100 000 000. Stałe ziarno `MB200-20261129-B` wyznacza przesunięcie 30-bitowej permutacji afinicznej z nieparzystym mnożnikiem. Każda dyspozycja ma odrębną parę identyfikatorów półek. Aktywny mandat ma epokę 1 i wersję 1. Cofnięcie mandatu daje epokę 2 oraz stan nieaktywny. Ujemne próby obejmują między innymi stare lub sprzeczne dane przedstawione przy zapisie. Klasy scenariuszy są powiązane z indeksem i dobrane warstwowo. Liczba prób określa liczbę wykonań, a 16 to liczba typów warunków.

Bajt w pliku .bin odpowiada kolejnemu identyfikatorowi. Bit 0 oznacza oczekiwaną zgodę, bit 1 oznacza zaobserwowane zajęcie lub wpis w historii, bit 2 poprawność odczytanej pary półek i skutku, bit 3 poprawność odpowiedzi SQLite i wpisu o skutku. Oczekiwana zgoda wymaga potwierdzenia jednego wiersza aktualizacji i dokładnie jednego wpisu w historii dla danej sprawy, operacji i półki. Oczekiwana blokada wymaga właściwego błędu strażnika, pustych półek oraz braku wpisu o zajęciu. Bit 4 wynosi zero, gdyż ten test nie uruchamia powykonawczego monitorowania incydentów. Gdyby doszło do niepożądanej zmiany, odnotowałby ją oceniający.

Każdy fragment 500 000 prób zapisuje skrót SHA-256 pliku bajtów, liczniki według scenariusza i kodu, pierwszą i ostatnią próbkę oraz kontrolną sumę 64-bitową odczytanych wartości. Kolumny próbek to kolejno ID, kod zwrócony przez SQLite, sprawa i operacja na pierwszej półce, sprawa i operacja na drugiej, liczba wpisów dla sprawy, liczba wpisów zgodnych z całą dyspozycją i obie odczytane nazwy półek. Pusty identyfikator jest kodowany jako zero. Suma FNV stanowi kontrolę zgodności odczytów. Integralność plików sprawdza SHA-256. Wstrzymany przebieg można wznowić tym samym poleceniem, które sprawdzi i zachowa poprawne domknięte fragmenty.

~~~sh
python badanie/proby-200m/booking.py wyniki/booking --workers 3
python badanie/proby-200m/booking_verify.py wyniki/booking --output wyniki/booking/audyt-odczytow.json
~~~

Osobny weryfikator odtwarza wzorcowy strumień spraw, operacji i nazw obu półek ze zdefiniowanych scenariuszy, bez wywoływania testowanego strażnika. Porównuje jego sumę z sumą obliczoną w trakcie rzeczywistych odczytów, sprawdza skrajne próbki i każdy bajt wyniku. [Audyt bajtów i punktów](booking_verify.py) · [Niezależna funkcja sumy odczytów](booking_reference.c)

Potrzebne są Python 3.11+, kompilator C11, biblioteka libcrypto z nagłówkami OpenSSL i biblioteka SQLite z JSON1 oraz współdzielonymi bazami w pamięci. W opublikowanym przebiegu natywny silnik to SQLite 3.46.1. Program Python pobiera jedynie schemat wydania i koordynuje pracę. Baza należy do zaufanego administratora. Dane są generowane i nie zawierają rezerwacji z działającego magazynu.

[Kod sterujący](booking.py) · [Wykonawca i odczyt zasobu](booking.c) · [Wyzwalacze wydania](../../monitor/src/metabom_monitor/pilot/resource.py)
