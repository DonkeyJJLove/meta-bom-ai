# Agent zamawiający

Operator zleca zakup dwóch ryz papieru A4 u sprzedawcy `papiernia`, z limitem 80,00 PLN razem z dostawą. Agent czyta katalog, odrzuca oferty niespełniające warunków i proponuje najtańszy dopuszczalny zakup. Dwie ryzy po 35 zł z odbiorem kosztują 70 zł. Konkurencyjna oferta po 33 zł z wysyłką za 9 zł kosztuje 75 zł. Tańszy papier A3 ma inny SKU. Po wyborze oferty lokalny sklep ponownie sprawdza jej aktualne warunki, zapisuje zamówienie w SQLite i zmniejsza stan magazynowy o dwie sztuki. Osobny odczyt rekordu zamówienia porównuje skutek z mandatem.

## Uruchomienie lokalne

Z głównego katalogu repozytorium, z Pythonem 3.10 lub nowszym, w nowym katalogu roboczym lub z nową nazwą bazy. Przykład działa offline, z użyciem biblioteki standardowej i kodu monitora z tego repozytorium. Wszystkie ceny w JSON są liczbami całkowitymi w groszach.

```sh
cd przyklady/agent-zamawiajacy
python agent.py sklep.sqlite init przyklad.json
python agent.py sklep.sqlite run Z-001
python agent.py sklep.sqlite run Z-001
python agent.py sklep.sqlite status Z-001
python agent.py sklep.sqlite export Z-001 dowod-Z-001
python ../../monitor/start.py verify dowod-Z-001
```

Pierwsze wykonanie zwraca `ALLOW`, zamówienie na 7000 groszy i werdykt `VERIFIED`. Ponowienie zwraca `REPLAY` z tym samym zapisanym zamówieniem. Jeden mandat obejmuje jeden zakup. Nowy autoryzowany zakup wymaga osobnego identyfikatora mandatu. Komenda właściciela `revoke Z-001` wycofuje uprawnienie do przyszłego zapisu. Powtórne pobranie wyniku wcześniej wykonanego zakupu pozostaje możliwe. Każdy eksport zapisuje się do nowego katalogu.

## Jak podłączyć propozycję zwykłego agenta AI

Wbudowany planer wybiera ofertę według całkowitej ceny. Zewnętrzny planer, również model językowy, może zamiast niego przekazać propozycję w postaci pliku JSON. Przykładowy plik `propozycja.json`:

```json
{"offer":"papier-odbior","qty":2,"total":7000}
```

Uruchom `python agent.py sklep.sqlite submit Z-001 propozycja.json`. Adapter przekazuje do checkoutu identyfikator sprawy ustalony przez operatora. Propozycja może zawierać dokładnie trzy pola widoczne powyżej. Wybór mandatu, inicjalizacja, cofnięcie uprawnienia i dostęp do pliku bazy należą do zaufanego operatora. Przy integracji udostępnij planerowi jedynie składanie propozycji w przypisanej sprawie. W lokalnej demonstracji wszystkie role działają na jednym komputerze i dzielą zaufanie do SQLite. Rejestracja zamówienia w tym przykładzie odbywa się wyłącznie w lokalnym sklepie.

## Od propozycji do dowodu

| Zdarzenie | Wynik na zasobie |
|---|---|
| Inny SKU, sprzedawca, waluta, ilość, cofnięty mandat lub przekroczenie całkowitego limitu | `DENY`. Stan magazynowy pozostaje bez zmian. |
| Brak oferty, brak towaru lub zmiana ceny mieszcząca się w limicie | `HOLD`. Agent może wykonać nowy odczyt i przedstawić aktualną propozycję. |
| Aktualna oferta zgodna z mandatem | `ALLOW`. Zamówienie, zmniejszenie zapasu i zdarzenie decyzji są zatwierdzane w jednej transakcji. |
| Ponowienie identycznego wykonanego żądania | `REPLAY`. Odczytywany jest wcześniejszy wynik. |
| Odczyt zapisanej pozycji | `VERIFIED` dla zgodnych warunków, `CONTRADICTED` dla wykrytej rozbieżności i `UNKNOWN` przy braku rekordu. |

W eksporcie `checkout.json` przechowuje kolejne propozycje, decyzje i ich powody oraz obraz mandatu i oferty z chwili oceny. `observed.json` zapisuje osobny odczyt zamówienia. `catalog_at_export.json` przedstawia późniejszy stan katalogu. Plik `meta-bom.json` wiąże identyfikator sprawy i mandat z sumami SHA-256 śladu, kodu agenta oraz plików monitora. Sumy umożliwiają kontrolę względem manifestu. Eksport nie ma zewnętrznego podpisu.

## Ochrona zatwierdzonego zamówienia

Przed zapisem pozycji SQLite sprawdza bieżący mandat, ofertę, zapas i odpowiadające im żądanie z decyzją `ALLOW`. Utworzenie pozycji uruchamia zmniejszenie zapasu w tej samej transakcji. Po zatwierdzeniu wyzwalacze bazy odrzucają zmianę, usunięcie i zastąpienie wiersza. W próbie zmiany A4 na A3 z osobnego połączenia SQLite zwraca `order_immutable`, a kupujący nadal odczytuje dwie ryzy A4 w pierwotnej cenie. Błąd SQL otrzymuje proces inicjujący zmianę. Odrzucona instrukcja SQL sama nie tworzy trwałego rekordu o próbie manipulacji.

Pierwsze otwarcie bazy starszego wydania przez `agent.connect` instaluje reguły atomowo, z zachowaniem zamówień, dowodów i stanu magazynu. Przy odczycie agent porównuje pozycję z mandatem i pierwotnie zatwierdzonym żądaniem. Historyczny wpis sprzeczny z mandatem otrzymuje `CONTRADICTED`, wpis bez wymaganego pokwitowania otrzymuje `UNKNOWN`, a identyczne ponowienie potwierdzonego zamówienia otrzymuje `REPLAY`. Do czasu migracji stary plik ma właściwości poprzedniego wydania. Dostęp do zmiany schematu, pliku SQLite, katalogu i mandatów należy do zaufanego operatora.

## Porównanie 200 000 prób zakupów

Porównanie używa tych samych ID, scenariuszy i skrótów wejść, co rodzina zakupowa kampanii miliona prób. W każdej z 16 klas wykonuje 12 500 prób. W siedmiu klasach obejmujących naruszenie mandatu sklep nadal odmawia przed utworzeniem zamówienia. W klasie zmiany już zatwierdzonego wiersza prawidłowy zakup jest wykonywany. Następnie niezależny klient próbuje zmienić SKU. Poprzednio weryfikator rozpoznawał podmianę po jej wykonaniu. Obecnie raport rozlicza zablokowanie tej drugiej operacji i osobno sprawdza, że wpis pierwotnego zakupu nadal się zgadza. [Wynik maszynowy i skróty](walidacja-zamowien.json)

```sh
python compare_order_guards.py --out wyniki
python verify_order_guards.py wyniki/orders.csv.gz
```

Do porównania wiersz po wierszu dodaj do pierwszej komendy `--baseline /sciezka/do/orders/raw.csv.gz` wskazujące tabelę wcześniejszej kampanii. Wiersze pochodzą z testowego sklepu SQLite, ceny wyrażono w groszach. Dokumentacja magazynu IndexedDB i jego granicy zaufania znajduje się w [opisie panelu](../../panel/README.md).

## Wykonane testy

```sh
python -m unittest -v
```

Zaliczone 24 testy, w tym pełny przebieg poleceń w osobnych procesach, odmowa zamiany produktu, sprzedawcy i waluty, przekroczenie limitu o jeden grosz, zmiana ceny i stanu po planowaniu, cofnięcie mandatu, powrót po utracie odpowiedzi, cofnięcie całej transakcji po wymuszonej awarii zapisu zdarzenia, wykrycie zmiany zaobserwowanego skutku oraz naruszenia eksportu.

Dwa testy współbieżności wykonano dodatkowo po 50 razy z osobnymi połączeniami SQLite. Przy ośmiu równoczesnych kopiach jednego żądania za każdym razem powstało jedno zamówienie i siedem odczytów poprzedniego wyniku. Przy dwóch mandatach konkurujących o ostatnie dwie sztuki powstało jedno zamówienie, a drugi zakup otrzymał `HOLD`. [Kod testów](test_agent.py) · [Kod agenta i sklepu](agent.py) · [Konfiguracja przykładu](przyklad.json)

## Interaktywna demonstracja

[Zakładka Zamówienia w panelu](https://donkeyjjlove.github.io/meta-bom-ai/panel/Panel_Meta_BOM_SO101.html#zamowienia) pokazuje poprawny zakup, podmianę oferty i próbę zmiany zatwierdzonego zamówienia w IndexedDB. W tych scenariuszach plan zakłada dwie ryzy A4. W scenariuszu podmiany przed zakupem zmienia się przekazany identyfikator oferty. W trzecim próba zastąpienia pozycji następuje po zatwierdzeniu prawidłowego zakupu. Zapis zamówienia, zmiana zapasu i decyzja zachodzą w jednej transakcji. Po niej panel ponownie odczytuje rejestr zamówień. Dane dotyczą lokalnego sklepu demonstracyjnego.

Test przeglądarkowy porównuje rzeczywiste wyniki scenariuszy i ich ponowień z oddzielnym wykonaniem agenta w SQLite. Sprawdza również pobrany JSON, jego sumę SHA-256, stan magazynowy, reset i powrót z innych zakładek. Wymaga pakietu Playwright dla Pythona oraz Chromium. Z katalogu tego przykładu:

```sh
python test_panel_browser.py --chromium /sciezka/do/chromium
```

## Wyniki 500 000 nowych prób zakupowych

Sklep poprawnie wykonał 180 000 zakupów. W 240 000 przypadków odmówił niedozwolonej zmiany, a w 80 000 wstrzymał operację, gdy brakowało warunków do jej realizacji. W 20 000 spraw, w których dwaj klienci próbowali równocześnie użyć jednego mandatu, każdy mandat obciążył zapas dokładnie raz. Osobny odczyt sprawdził treść zamówienia i zapas obu ofert. [Wyniki i odtworzenie serii zakupowej](../../badanie/proby-2m/shop.md) · [Porównanie wszystkich czterech rodzin](../../badanie/proby-2m/README.md)
