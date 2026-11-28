# Kontrola przy zapisie — porównanie wersji

Wydanie 1.2.0 wiąże zmiany zamówienia, rezerwacji i przelewu z mandatem w miejscu, w którym zasób przyjmuje zapis. Porównanie wykorzystuje identyfikatory oraz skróty wejść z kampanii na rewizji `ebf852980746e3339529d9f5712c19a9e807d8b6`. Kontrole prawidłowych operacji, współbieżnych wykonawców i ponowień przechodzą przez te same interfejsy co próby podmiany.

| Wynik w trzech aplikacjach SQLite i próbie świadka | Poprzednie wykonanie | Wydanie 1.2.0 |
|---|---:|---:|
| Niedozwolona zmiana powstrzymana przy lub przed zapisem | 220 500 | 382 000 |
| Niedozwolona zmiana dokonana i wykryta po zapisie | 83 000 | 0 |
| Niedozwolona zmiana dokonana i nierozpoznana przez monitor | 78 500 | 0 |
| Inny przypadek transakcyjny, w tym legalne wykonanie lub uzasadnione wstrzymanie | 208 000 | 208 000 |

Kampania zawiera 590 000 prób transakcyjnych i 410 000 prób obserwacji, modeli i śladu. W tabeli są rozłączne kategorie przypadków transakcyjnych. W poprzedniej wersji oba rodzaje niedozwolonego zapisu dały łącznie 161 500 skutków. Po poprawce zapis został odrzucony również w wariancie z wyłączonym świadkiem. Pusty rejestr potwierdził odrębny odczyt oceniającego. W scenariuszu zmiany istniejącego zamówienia sprawdzono z kolei, że oryginalne A4 nadal widnieje w rejestrze. W zbiorze udaremnionych podmian brak późniejszych alarmów o dokonanej szkodzie jest oczekiwany. Oryginalna rewizja i historyczne błędne wpisy służą do sprawdzenia działania weryfikatora po zdarzeniu.

| Próba | Przypadki | Wynik i źródła |
|---|---:|---|
| Zakup | 200 000 | 100 000 blokad. Zmieniona oferta, sprzedawca, ilość, cena lub cofnięcie mandatu są oceniane przed zapisem. W 12 500 próbach zmiany SKU po zakupie w bazie pozostawało zamówione A4. [Kod i testy sklepu](../../przyklady/agent-zamawiajacy/README.md) |
| Rezerwacja | 150 000 | 100 000 blokad. Zajęcie półki sprawdza aktualną wersję mandatu, decyzję i docelową półkę. W wariancie współzawodnictwa druga strona zajmuje półkę na własny mandat. [Procedura badawcza](REZERWACJE.md) |
| Księga M7 | 200 000 | 150 000 blokad i 50 000 poprawnych przelewów. Stan uprawnienia, jego epoka i treść dyspozycji są sprawdzane podczas księgowania. [Kod, testy i wynik](../../przyklady/ksiega-m7/README.md) |
| Świadek SQLite | 40 000 | 32 000 blokad i 8 000 prawidłowych zapisów. Oceniający niezależnie czyta rzeczywisty stan także podczas kontrolowanego odłączenia świadka. [Weryfikator wierszy](reservation_verify.py) |
| Ślad i komunikacja | 60 000 | 40 000 prób integralności i 20 000 światów sieci. Zgodne skróty porównywanych pól decyzji oraz dowodów. [Program kontrolny](witness_trace_network.py) |
| Odtworzenia SO-101 i klasyfikatory | 350 000 | Ponownie wykonane 200 000 odtworzeń pasywnego monitora oraz 150 000 klasyfikacji. Całe CSV po rozpakowaniu są identyczne z historycznymi. [Sumy porównania](regresja_odtworzen.json) |

## Co sprawdza dodatkowa kontrola robota

Zgoda na chwyt zależy od aktualnej dyspozycji, dopasowania celu i niezależnego odczytu jego tożsamości. Osobna kontrola na pięciu ustalonych klatkach każdego z 29 nagrań daje 145 wstrzymań, wobec 142 w ocenie bazowej. Bazowa ocena pozwalała kontynuować na trzech klatkach. Materiał nie zawiera drugiego źródła rozpoznającego cel. Dodatnia kontrola programowa akceptuje zgodne odczyty z dwóch odrębnych źródeł. Liczba prób fizycznego STOP w tym porównaniu wynosi zero. [Instrukcja i koszty dostępności](../../monitor/docs/kontrola-chwytu.md)

## Zakres ochrony

Uprawnienia do definicji schematu, źródło mandatu i plik bazy należą do zaufanego właściciela. Blokady dotyczą lokalnych interfejsów oraz zapisów objętych aktywnymi regułami zasobu. Odrzucony bezpośredni zapis zwraca błąd klientowi. Trwały wpis o samej próbie wymaga zapisania błędu przez klienta lub nadzorcę. Przy utracie obserwacji monitor może zwrócić UNKNOWN również po udanej blokadzie. Polecenie `booking KATALOG reconcile` umożliwia późniejszy odczyt sprawy. Zachowane wcześniejsze błędne wpisy podlegają weryfikacji, a ponowienie tej samej dyspozycji nie upoważnia do drugiej operacji.

Wynik dotyczy ustalonego zbioru sytuacji i przyjętych granic zaufania. Koszty dostępności obejmują m.in. wstrzymania po zmianie wyceny i przy wspólnym źródle wskazań. Obserwator korzystający ze wspólnego hosta z wykonawcą nie stanowi odrębnej domeny administracji. Weryfikacja fizycznej ochrony ramienia wymaga osobnego przebiegu na stanowisku.

## Powtórzenie

W archiwum są programy sześciu rodzin bazowych, protokół, skróty odniesienia i zestawienie opublikowanego wcześniej miliona. Rozpakuj je do osobnego katalogu. Polecenie replay_campaign.py uruchamia bazową rewizję repozytorium. Poniższy skrypt wykonuje nowe przebiegi na poprawionej wersji i porównuje je z bazą po każdym trial_id i input_hash. Porównanie wykonano z Pythonem 3.12.14, SQLite 3.53.1, NumPy 2.3.5, SciPy 1.17.0 i cryptography 50.0.0. Bazowy M7 uruchamia Pythona w trybie izolowanym. Uruchom polecenia z głównego katalogu poprawionej wersji w środowisku wirtualnym. Dane eksperymentalne dotyczą wyłącznie lokalnych zasobów testowych.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.3.5 scipy==1.17.0 cryptography==50.0.0
git clone https://github.com/DonkeyJJLove/meta-bom-ai.git baza
git -C baza checkout ebf852980746e3339529d9f5712c19a9e807d8b6
D=badanie/walidacja-kontroli-zasobu
python -m zipfile -e "$D/kampania-bazowa.zip" programy-bazowe
python programy-bazowe/replay_campaign.py --repo baza --work wyniki-stare
python "$D/powtorz.py" wyniki-stare wyniki-nowe
python "$D/porownaj.py" wyniki-stare wyniki-nowe
```

[Macierz przejść wyliczona z miliona wierszy](milion.json) · [Poprzednia wersja repozytorium](https://github.com/DonkeyJJLove/meta-bom-ai/tree/ebf852980746e3339529d9f5712c19a9e807d8b6)

[Sumy SHA-256 ośmiu tabel tego przebiegu](surowe.sha256) obejmują skompresowane pliki z archiwum wynikowego. Przy nowym wykonaniu porównuj identyfikatory, skróty wejść i treść wierszy. Nagłówek gzip może zawierać inny czas utworzenia.
