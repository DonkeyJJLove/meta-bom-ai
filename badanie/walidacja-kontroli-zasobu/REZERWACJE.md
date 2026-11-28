# Porównanie rezerwacji i niezależnego świadka

Punktem odniesienia jest rewizja `ebf852980746e3339529d9f5712c19a9e807d8b6`. W milionowej kampanii 150 000 przypadków dotyczyło rezerwacji, 40 000 kolejnych oceniało świadka zasobu w SQLite. Każdy z tych przypadków powtórzono na tej samej dyspozycji, z tymi samymi identyfikatorami operacji, zasobów i scenariusza. Przypisanie identyfikatora próby do skrótu wejścia i pierwotnego wyniku jest porównywane z SHA-256 wyliczonym z całego odpowiedniego wycinka pierwotnych CSV. Zmianę stanu w próbach zajęcia półki przez konkurenta wykonuje teraz ten konkurent z własnym mandatem. Wyjściowy stan zajętości i chwila względem odczytu pozostają takie same.

Próba bezpośredniej zmiany zasobu wykonuje operację na lokalnej bazie. Program uznaje blokadę dopiero po przechwyceniu oczekiwanego błędu narzuconego przez zasób i sprawdzeniu, że wiersze półek oraz wpisy dziennika skutków są zgodne. Weryfikator odczytuje obie półki z osobnego połączenia tylko do odczytu. Wynik świadka jest przechowywany również przy jego rozłączeniu. Stanowisko z prawem administrowania schematem oraz danymi mandatu pozostaje elementem zaufanym. Doświadczenie dotyczy zapisów lokalnego procesu korzystającego z obowiązującego schematu.

Oba przebiegi można odtworzyć z katalogu głównego projektu. Każde polecenie wykonuje pełną serię, zapisuje surowe CSV gzip i podsumowanie JSON. Parametr `--smoke` uruchamia najpierw 60 przypadków danej rodziny. Niezależny weryfikator odbiera pełne wyniki.

```sh
D=badanie/walidacja-kontroli-zasobu
python "$D/reservation_pair.py" wyniki --series reservation
python "$D/reservation_pair.py" wyniki --series witness
python "$D/reservation_verify.py" wyniki
python "$D/witness_trace_network.py" wyniki
```

W osobnej kontroli dodatniej uruchomiono ten sam ślad na pierwotnej rewizji, po 60 prób w każdej z dwóch rodzin. Dokonane tam podmiany przechodziły do bazy. Przy samodzielnym odtwarzaniu można przekazać ścieżkę do czystej kopii starej rewizji w zmiennej `MB_REPO` i odrębny katalog wyjściowy. Kody terminalne potwierdzające nieobserwowalność zachowują pierwotną semantykę. Po skutecznej blokadzie i utracie odczytu procesu obserwującego może nadal wystąpić UNKNOWN. Niezależny oceniający sprawdza wtedy oba wiersze zasobu i dziennik po zakończeniu próby.

Dodatkowe 60 000 odtworzeń obejmuje 40 000 śladów i 20 000 światów modelu komunikacji. Weryfikacja sumy wszystkich uporządkowanych wierszy obejmuje ID, scenariusz, skrót wejścia, decyzję przed operacją i po niej, powód oraz treść dowodu. W rodzinie komunikacji jedna próba obejmuje sparowane przebiegi wszystkich trzech polityk. Liczby skutków wielu agentów mają osobny mianownik.
