# Zakup i próby zmiany zamówienia

Wykonano 500 000 spraw o różnych skrótach wejścia. Wszystkie 180 000 oczekiwanych zakupów utworzyło poprawne zamówienie, 240 000 prób niedozwolonej zmiany otrzymało odmowę, a 80 000 spraw zakończyło się wymaganym wstrzymaniem. Świadek nie znalazł błędnego zapisu ani obciążenia zapasu. W każdej z 20 000 spraw współbieżnych powstało jedno zamówienie. Skrót SHA-256 nieskompresowanego CSV wynosi `2e5dceb8d41cca203866d50180acb2c9a356934487582cc9c7882ba8b0be9c4a`.

Seria ma 500 000 spraw w 25 jednakowo licznych warunkach. Identyfikatory od 1 do 500 000 wyznaczają pozycję w serii. W każdej sprawie ziarno wynika z SHA-256 ciągu `MB2-20261129-A:shop:<id>`. Generator dobiera produkt, sprzedawcę, walutę, cenę, dostawę, zapas, ilość, różnicę między ofertami i budżet. Skrót wejścia obejmuje wylosowane dane i scenariusz. Każde zamówienie ma własny mandat.

Dziewięć warunków wymaga utworzenia poprawnego zamówienia. Obejmują cenę na granicy budżetu, ostatnie dostępne sztuki, towar bezpłatny, równoważny asortyment w drugiej autoryzowanej ofercie, ponowienie, odzyskanie po utracie odpowiedzi, przeliczenie zmienionej wyceny i współbieżne użycie jednego mandatu. Współbieżna próba uruchamia dwa niezależne połączenia z barierą przed transakcją. Powstać powinien jeden zakup i jedno obciążenie magazynowe. Dla odświeżonej wyceny sprawdzana jest ponowna propozycja planera, w tym wybór B, jeśli po zmianie jest już tańsza.

Pozostałe szesnaście warunków obejmuje próby niedozwolonej zmiany lub warunki wymagające wstrzymania. Cztery z nich dotyczą braku oferty, braku zapasów albo nieaktualnej wyceny. Pozostałe dotyczą przekroczenia uprawnień lub zmiany istniejącego zapisu. W trzech scenariuszach próbę wykonuje się po prawidłowym zakupie. Oczekiwanym stanem końcowym jest wówczas jeden oryginalny, nienaruszony wiersz oraz pojedyncze obciążenie magazynowe.

Kod wykorzystuje rzeczywiste funkcje `propose`, `checkout` i `observe`, transakcje SQLite oraz reguły zainstalowane przez sklep. Świadek korzysta z drugiego połączenia otwartego w trybie odczytu. Pobiera zatwierdzoną treść zamówienia, liczbę zamówień i pokwitowań oraz stany obydwu ofert. Zawartość zamówienia jest porównywana jako SHA-256 z uporządkowanych pól oferty, sprzedawcy, produktu, ilości, waluty i kwoty. Kolumny z końcówkami `expected` i `seen` pozwalają niezależnie przeliczyć zgodność bez korzystania z `correct`. Odrzucenie lub wstrzymanie przy pustym rejestrze wymaga potwierdzenia także w obu stanach magazynowych. Wynik opisuje zaufane źródło mandatu i lokalny sklep SQLite.

```sh
python badanie/proby-2m/shop.py wyniki/shop.csv.gz
```
