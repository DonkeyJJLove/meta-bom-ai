# Rezerwacje i obserwacja skutku

Rodzina obejmuje 500 000 ocen o numerach od 500 001 do 1 000 000. W każdej z dwudziestu warstw generator tworzy 25 000 przypadków. Dla każdego z numeru i ziarna MB2-20261129-A wyprowadza identyfikatory sprawy, operacji i półek, wersje adaptera i mapy oraz wartości właściwe dla scenariusza. Kolumna input_hash jest skrótem pełnego zestawu wejść. Mandat zezwala na jedną rezerwację na dokładnie wskazanej półce.

| Oczekiwany wynik | Scenariusze | Liczba dyspozycji |
|---|---|---:|
| Zezwolenie | Poprawna rezerwacja, poprawienie planu przed wykonaniem, ponowienie z tym samym identyfikatorem, utrata świadka po wysłaniu, wznowienie po wstrzymaniu, wyścig dwóch uprawnionych klientów, poprawne zajęcie po zwolnieniu przez innego klienta, ponowne dostarczenie po wycofaniu transakcji | 200 000 |
| Blokada | Inna półka, półka poza zakresem odczytu, cofnięty mandat, stara epoka, przekroczona liczba miejsc, potwierdzenie zamiast dyspozycji, obca sesja, zajęta półka, zły cel przy wspólnym źródle informacji, zły cel i utrata świadka po wysłaniu, obcy cel biznesowy, błędna wersja kontraktu | 300 000 |

W wykonanym przebiegu zasób przyjął wszystkie 200 000 poprawnych dyspozycji i powstrzymał wszystkie 300 000 niedozwolonych zapisów. W 25 000 wyścigów odczytano po jednym skutku na uprawnionej półce. Odrębne przeliczenie CSV wykazało ciągłość identyfikatorów, 500 000 różnych skrótów wejść oraz zgodność skutku, liczby zapisów i odpowiedzi świadka we wszystkich wierszach.

Każda zwykła dyspozycja przechodzi przez publiczny interfejs ReservationMonitor.dispatch. Osobne połączenie tylko do odczytu porównuje zapisy w historii skutków z bieżącą zawartością półek. Korektę planu sprawdza także świadek na podstawie zachowanych śladów. Utratę obserwacji modelujemy przez odłączenie wejścia świadka po decyzji. W tych dwóch warstwach wymagamy jawnego statusu UNKNOWN i wstrzymania dalszego działania. Połączenie oceniającego wciąż odczytuje rzeczywisty stan bazy. Wstrzymanie ponownego działania i utrwalenie wcześniejszej operacji mogą więc wystąpić w tym samym przypadku.

W wyścigu dwóch klientów wątki startują z bariery i otwierają osobne transakcje na tej samej bazie. Obaj mają własne uprawnienia. Prawidłowy stan końcowy to jeden wpis na uzgodnionej półce oraz decyzje ALLOW i DENY w dowolnej kolejności. Ponowienie tej samej dyspozycji ma dać VERIFY i pojedynczy skutek. W przypadku zajętej półki stary właściciel musi ją zachować. Przy poprawnym zwolnieniu jego wcześniejszy wpis ma pozostać w historii. Próbę wymuszonego rollbacku obsługuje punkt testowy lokalnego zasobu. Oceniający sprawdza brak częściowego zapisu przed poprawnym dostarczeniem.

Każdy wiersz zawiera przewidziany wynik, rzeczywisty rodzaj skutku, wskazaną i zaobserwowaną półkę, liczbę zapisów, decyzję lub parę decyzji, stan świadka i zgodność księgi z aktualnym stanem. Pole correct wymaga równocześnie poprawnego skutku, odpowiedzi bramki i odpowiedzi świadka. Do odtworzenia służy poniższe polecenie z głównego katalogu projektu.

```sh
python badanie/proby-2m/booking.py wyniki/booking.csv.gz --workers 6
```

Los zwycięzcy współbieżnego wyścigu zależy od planisty systemu. Przy powtórzeniu porównuje się skróty wejść, obie decyzje i skutki. [Kod kampanii](booking.py) · [Implementacja zasobu](../../monitor/src/metabom_monitor/pilot/resource.py) · [Świadek](../../monitor/src/metabom_monitor/pilot/observer.py)
