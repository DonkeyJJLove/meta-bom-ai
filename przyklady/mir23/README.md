# MIR-23/1.1. Dwie reprezentacje i jeden mandat

Dwa adaptery przekazują 23.00 PLN i 2300 groszy. Właściciel pozwala na jeden łączny przelew z A do B, zatwierdza wpis w SQLite i udostępnia pokwitowanie z osobnego połączenia. W trybie E liczy się dozwolony skutek. W RE właściciel wymaga też dowodu, że pierwotna dyspozycja dotyczyła B. Gdy alias może oznaczać B lub C, oba modele rozstrzygają sprawę dopiero po odczycie powiązanego ze sprawą świadectwa. Przy jego braku wniosek otrzymuje UNKNOWN.

Z katalogu głównego repozytorium uruchom demonstrację albo pełne odtworzenie do nowego katalogu.

```bash
python3 -B przyklady/mir23/demo.py
python3 -B przyklady/mir23/verify.py --out ../wynik-mir23
```

Demonstracja wymaga Pythona i SQLite. Pełne odtworzenie wymaga też pakietu cryptography dla M7 oraz biblioteki lub polecenia z3. W izolowanym środowisku Pythona polecenie `python -m pip install cryptography z3-solver==4.13.3.0` dostarcza obie zależności, także na Windowsie. Pliki wynikowe używają UTF-8 i zakończeń wiersza LF. Zweryfikowany zestaw referencyjny używał Python 3.12, SQLite z JSON1 oraz Z3 4.13.3. Księga M7 i archiwum jej oryginalnego kodu są odczytywane z tego repozytorium. Dla każdej badanej domeny dziewięć wariantów przetwarza te same 384 przypadki. Dodatkowa rodzina obejmuje 144 przypadki. Osobno sprawdzane są wyścigi, 300 harmonogramów, niedostępność, stan po utracie odpowiedzi i obowiązki formalne. Skrypt porównuje 13 wyników MIR-23 z zamrożonymi skrótami, potem niezależnie przelicza surowe ślady. Odtworzenie starszego RF-20261204.1 jest osobnym doświadczeniem.

Kod dwóch modeli znajduje się w `code/cyclometer.py` i `code/effect_model.py`. W przykładzie `LAZY_DIRECT` i `LAZY_AB` czytają dodatkowe świadectwo tylko wtedy, gdy może zmienić decyzję. Otrzymały te same werdykty. Oba źródła i księga dzielą domenę administracji. Dowód wymaga prawdziwych pomiarów właściciela, jednej trwałej historii i pełnej kontroli punktu zapisu. Prawa do materiału określa [licencja projektu](../../LICENSE.md).
