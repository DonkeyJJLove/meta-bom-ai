# Protokół kampanii 200 milionów prób

Test dotyczy kodu Meta-BOM AI w wersji 1.2.1, rewizja f92364429124e249e81e03e9ad486a1bbedc2c1e. Planowany licznik główny obejmuje cztery rozłączne zakresy po 50 000 000. Ziarno nowej kampanii to MB200-20261129-B. Numer pozycji w pliku wynikowym i granice części wskazują dyspozycję. Z generatora można odtworzyć jej parametry.

| Identyfikatory głównej kampanii | Badany element | Niezależne kryterium |
|---|---|---|
| 1–50 000 000 | Sklep, ochrona zapisu zamówienia | Stan zamówienia i zapasu po próbie |
| 50 000 001–100 000 000 | Magazyn, ochrona operacji na półce | Stan zasobu i jego historia skutków |
| 100 000 001–150 000 000 | Księga M7, ochrona księgowania | Wpis płatności i stan księgi |
| 150 000 001–200 000 000 | Programowa bramka chwytu | Wydana decyzja oraz dowód wymagany w ocenianym scenariuszu |

W trzech populacjach transakcyjnych wykonawca podaje próbę operacji do rzeczywistych reguł SQLite z badanej rewizji. Po próbie odczytywany jest stan. Dla bramki wywołuje się wydaną funkcję oceny na syntetycznej historii. Sama klasyfikacja testu, uruchomienie modelu referencyjnego lub wielokrotne policzenie wcześniej zapisanej odpowiedzi nie spełnia kryterium wykonania. Kampania zawiera dodatnie i ujemne kontrole. Przy spełnionych warunkach wymagana jest właściwa operacja lub zgoda. Przy wymaganej blokadzie zachowanie początkowego stanu zasobu jest poprawnym skutkiem, również gdy w rejestrze istnieje wcześniejsza poprawna operacja.

Każda domena zapisuje wynik jednostkowy, zakresy, parametry generatora oraz opis scenariuszy. Audyt sprawdza liczbę, ciągłość identyfikatorów i powiązanie odpowiedzi z oczekiwaniem. Brakujące zakresy nie zwiększają wyniku. Błędów, rozbieżności lub ponowionych fragmentów nie wolno dopisywać jako dodatkowych poprawnych prób. Poziom obserwacji określa, czy można rozróżnić skutek rozpoznany po fakcie od przeoczonego. Odczyt wykonywany przez program testowy ocenia skutek niezależnie od aplikacyjnego alarmu.

Osobna kontrola odtwarza wszystkie 97 scenariuszy wcześniejszej kampanii dwóch milionów z nowym ziarnem MB200-20261129-B-INTEGRATION. Zachowuje ich aplikacyjne punkty wejścia oraz publikuje osobny licznik. Kampania masowa i ta kontrola mają różne jednostki obserwacji. W syntetycznych próbach chwytu brak fizycznego wykonawcy oraz pomiaru czasu i drogi hamowania. Test nie obejmuje rzeczywistych zamówień ani przelewów pieniężnych.
