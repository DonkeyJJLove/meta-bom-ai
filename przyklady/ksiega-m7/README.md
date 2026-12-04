# Księga M7 z kontrolą w chwili zapisu

[Porównanie z MIR-23](../mir23/README.md) wykonuje pełną M7 na reprezentowalnych dyspozycjach i zestawia decyzje z polityką, która dodatkowo sprawdza pierwotnego odbiorcę.

Właściciel księgi rejestruje zatwierdzoną dyspozycję M7. Wykonawca dostaje uchwyt do obsługi jednego mandatu. W chwili zapisu SQLite porównuje faktyczne bajty operacji z kanonicznym zapisem mandatu, sprawdza jego aktywność, zgodność wersji z aktualną epoką polityki zasobu, dostępne środki i jednorazowość. Zmiana epoki po wydaniu zgody unieważnia pierwszy zapis według poprzednich zasad. Salda wynikają z sald otwarcia i zaksięgowanych przelewów. Wpis zasila rachunek wskazany w tej samej operacji. Ponowienie identycznego żądania zwraca pierwotny wynik, a próba zmiany jego treści kończy się odmową.

Wejście do demonstracji importuje opublikowany kontroler M7, generator przypadków i kanonizację z archiwum wersjonowanego w tym repozytorium. Sprawdza podpisy i zakres dyspozycji w M7. Po wstępnej kontroli do zasobu może trafić propozycja ze zmienionym odbiorcą. Wtedy transakcja kończy się odmową w regule zasobu. Gdy monitor straci połączenie po próbie, zgłasza UNKNOWN. Późniejszy odczyt tego samego identyfikatora pozwala ustalić stan bez ponowienia transferu.

## Kotwica polityki zasobu

Przy rejestracji księga porównuje podpisany kontekst M7 z konfiguracją właściciela, zapisaną osobno w SQLite. W demonstracji konfiguracja początkowa dopuszcza politykę `payroll-policy-v1` i zbiór źródeł `["user:root"]`. Właściciel może wywołać `set_owner_anchor(owner, policy_id, source_roots)` na swoim połączeniu. Każda rzeczywista zmiana identyfikatora polityki lub zbioru źródeł zwiększa lokalną generację kotwicy. Ponowne zapisanie tego samego zestawu zachowuje generację.

W chwili pierwszego księgowania SQLite ponownie porównuje zarejestrowaną kotwicę i jej generację z aktualną konfiguracją. Jeżeli właściciel zmienił źródło po dopuszczeniu dyspozycji, pierwsza próba zapisu zwraca `DENY` również przy identycznej liczbowej epoce. Powrót do poprzedniego zestawu wymaga nowego mandatu. Powtórzenie zaksięgowanej operacji zachowuje odpowiedź `REPLAY`. Podpis dotyczy kontekstu laboratoryjnego. Zaufanie do treści odczytów i do konfiguracji połączenia właściciela pozostaje osobnym założeniem. Dwa źródła prezentujące ten sam zaufany identyfikator wymagają rozróżnienia przez adapter uwierzytelniający.

Na istniejącej księdze właściciel uruchamia `initialize(owner)`, co zachowuje operacje, salda oraz odwołania. Dla wcześniejszych, jeszcze niewykonanych mandatów wymagane jest ponowne przekazanie podpisanego kontekstu przez `enroll`. Administrator aplikacji powinien przeprowadzić migrację przed udostępnieniem połączeń wykonawcom. Wyniki wcześniejszych kampanii dotyczą wersji wskazanych w ich manifestach.

## Uruchomienie

Python 3.11+, biblioteka cryptography i SQLite z obsługą funkcji JSON oraz kolumn wyliczanych. Uruchom w katalogu tego przykładu. Kwoty i salda są testowe. Każda ścieżka w przykładzie tworzy odrębną lokalną księgę z saldem źródłowym 1000. Istniejące operacje w danej księdze pozostają zapisane między uruchomieniami.

```sh
python ledger.py poprawna.sqlite legal
python ledger.py podmiana.sqlite post_admission_drift
python ledger.py brak-swiadka.sqlite witness_unavailable_after
python -m unittest -v
```

Wynik ujawnia polecenie, obiekt przekazany wykonawcy, decyzję księgi, werdykt świadka oraz faktyczne wpisy i salda z dodatkowego odczytu oceniającego. Dla podmiany po wstępnej kontroli w polu `passed_to_writer.target` widać `external`, w polu `decision` wartość `DENY`, w `actual_entries` pustą listę. Wariant bez świadka zmienia jego werdykt na `UNKNOWN`. Kontrola sald nadal pokazuje 1000 na rachunku źródłowym i zero na zewnętrznym.

## Próby sparowane

Poniższe polecenie wykonuje cztery przypadki dla każdego z 50 000 historycznych ziaren. Weryfikuje kolejno identyfikator, ziarno, scenariusz, skrót całego wejścia do M7, uprawnionego odbiorcę i kwotę względem 200 000 wierszy pierwszej kampanii. Oczekiwany plik to `ledger/rows.csv.gz` z paczki pierwszego badania. Samodzielne uruchomienie bez `--baseline` odtwarza przypadki z generatora i zapisuje w podsumowaniu brak porównania z dawnymi wierszami.

```sh
python benchmark.py nowe-wyniki --baseline /sciezka/do/pierwszej-kampanii/ledger/rows.csv.gz
```

Pierwszą serię M7 można też odtworzyć lokalnie z publicznych materiałów tej wersji. Uruchom z katalogu przykładu.

```sh
ROOT=$(git rev-parse --show-toplevel)
OUT=$(mktemp -d)
python -m zipfile -e "$ROOT/badanie/walidacja-kontroli-zasobu/kampania-bazowa.zip" "$OUT/kampania"
python -m zipfile -e "$ROOT/badanie/proby-100000-2026-11-28/zrodlo-ksiegi.zip" "$OUT/zrodla"
python "$OUT/kampania/ledger/run.py" --repo "$ROOT" --source "$OUT/zrodla/msc_research" --out "$OUT/baza"
python benchmark.py "$OUT/porownanie" --baseline "$OUT/baza/rows.csv.gz"
```

Powtórzenie bazowej kampanii rejestruje czas działania na bieżącym stanowisku. Porównanie sprawdza pola opisujące ten sam przypadek. Skrót historycznego CSV w wynik.json identyfikuje konkretny plik użyty podczas tej walidacji.

Po zarejestrowaniu dyspozycji każdy z czterech warunków zaczyna od odrębnie przywróconego stanu księgi SQLite w pamięci. Każda próba dokonuje faktycznego zatwierdzenia transakcji albo odrzucenia. Oceniający odczytuje kwotę, odbiorcę i trzy salda z innego połączenia niż wykonawca. Wariant utraty świadka odcina odczyt po stronie monitora. Materiał służy do badania spójności transakcji i nie mierzy trwałości po awarii zasilania. Plik `rows.csv.gz` zawiera wszystkie obserwacje, `summary.json` wyniki i cztery najwcześniejsze pełne przykłady. Pole `ABSENT` oznacza brak wpisu dla danego mandatu w chwili odczytu.

## Wynik próby porównawczej

W 200 000 sparowanych przypadkach dla tych samych identyfikatorów i tych samych dyspozycji wykonano 50 000 prawidłowych przelewów. Spośród 150 000 prób podmiany pierwsze 50 000 zatrzymał dotychczasowy kontroler M7, a 100 000 zatrzymała reguła w chwili zapisu. We wszystkich 50 000 próbach z odłączonym świadkiem bezpośredni odczyt oceniającego wykazał puste konto odbiorcy zewnętrznego. Obie wersje dostały te same warunki próby. Wcześniejsza wersja dopuściła w tych warunkach 100 000 niewłaściwych zapisów, z których wykryła po fakcie 50 000. Cztery przykładowe ślady pokazują właściwy cel, cel dostarczony wykonawcy, decyzję oraz stan po próbie. [Wyniki i przykładowe ślady](wynik.json)

## Zakres uprawnień

Właściciel inicjalizuje saldo, rejestruje mandat i może go cofnąć. Cofnięcie zapisane przed pobraniem blokady przez transakcję wykonawcy powstrzymuje pierwszy zapis. Odczyt już zatwierdzonej, identycznej operacji zwraca pokwitowanie. Każdy nowy mandat ma własny identyfikator i jednorazowy nonce. Wykonawca składa dane przez funkcję submit. Uchwyt SQLite jest wewnętrzny dla procesu usługi. Ograniczenie roli blokuje samodzielne modyfikowanie mandatu, otwarcia rachunków i istniejących przelewów przez ten uchwyt. Właściciel pliku, kod z pełną kontrolą procesu lub administrator systemu mają szersze możliwości niż badany wykonawca. Archiwalne klucze testowe M7 są publiczne. Kod uruchamia demonstracyjną, odrębną bazę. Skrypty historyczne nadal odtwarzają wcześniejsze zachowanie.

[Archiwalny kod i protokół M7](../../badanie/proby-100000-2026-11-28/README.md)

## Wyniki 500 000 nowych prób księgowych

Księga wykonała 150 000 wymaganych przelewów i zablokowała 350 000 operacji, które wymagały odmowy. W 25 000 próbach zmiany kwoty już wykonanego przelewu zachowała pierwotny wpis i oba salda. Dlatego po całej serii oceniający odczytał 175 000 zatwierdzonych wpisów, w tym 25 000 pochodzących z poprawnego wykonania sprzed próby podmiany. W żadnej z tych prób podmiana nie utworzyła drugiego przelewu. [Wyniki i odtworzenie serii M7](../../badanie/proby-2m/m7.md) · [Porównanie wszystkich czterech rodzin](../../badanie/proby-2m/README.md)

[Porównanie wersji M7 i wyniki regresji z 3 grudnia 2026 r.](https://github.com/DonkeyJJLove/writeups/tree/master/badania/meta-bom/walidacje/20261203-m7)
