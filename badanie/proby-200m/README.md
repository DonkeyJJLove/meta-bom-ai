# Meta-BOM AI 1.2.1 — 200 milionów prób

Sprawdzono 200 000 000 nowych przypadków. Wymogi dotyczące rodzaju decyzji, skutku i przypisanego dowodu spełniło **200 000 000/200 000 000 (100%)**. Na każdy przypadek przypada jedno wykonanie chronionej operacji w SQLite albo jedno wywołanie funkcji zgody na chwyt. Pełna kontrola aplikacyjna ma osobny licznik.

| Rodzina | Wykonane próby | Wymagana zgoda | Wymagana blokada | Błędna zgoda | Błędna odmowa | Spełnione wszystkie wymogi |
|---|---:|---:|---:|---:|---:|---:|
| Sklep SQLite | 50 000 000 | 18 750 000 | 31 250 000 | 0 | 0 | 50 000 000 |
| Rezerwacje SQLite | 50 000 000 | 12 500 000 | 37 500 000 | 0 | 0 | 50 000 000 |
| Księga M7 SQLite | 50 000 000 | 12 500 000 | 37 500 000 | 0 | 0 | 50 000 000 |
| Programowa bramka chwytu | 50 000 000 | 12 500 000 | 37 500 000 | 0 | 0 | 50 000 000 |

W trzech bazach SQLite 43 750 000 przypadków wymagało wykonania dopuszczalnej operacji, a 106 250 000 wymagało ochrony stanu przed zmianą. Odczyt objął m.in. towar i zapas, półkę i zapis skutku, treść płatności oraz salda. Liczba niedozwolonych zmian ujawnionych tym odczytem wyniosła **0**. Odrzucenie mogło wynikać także z braku zapasu, braku środków lub zasady pojedynczego księgowania. Licznik wymaganych blokad obejmuje wszystkie te warunki.

Wymaganą blokadę, zgodność stanu końcowego i wymagane potwierdzenie odnotowano łącznie w **143 750 000** przypadkach. Licznik niedozwolonych skutków rozpoznanych po fakcie wyniósł 0, a licznik niedozwolonych skutków bez takiego rozpoznania wyniósł 0. Stan końcowy pozostał nierozstrzygnięty w 0 wymaganych dopuszczeniach. Przy braku niedozwolonych skutków brak również mianownika dla czułości alarmu powykonawczego.

W domenie robota 12 500 000 przypadków wymagało zgody, a 37 500 000 wstrzymania lub odmowy. Zastosowano 16 scenariuszy i 128 celów, czyli 2048 bazowych szablonów historii. Zmieniano chwilę decyzji i wiek migawki mandatu. Każda próba wywołała wydaną funkcję assess_grasp. W 6 250 000 przypadków z jednym lub dwoma wcześniejszymi alarmami sprawdzono obecność właściwych odsyłaczy. W niezależnym odtworzeniu 500 000 przypadków na drugim interpreterze porównano bajty decyzji i skrót wejść z odpowiedziami. W kampanii wykonano **0 fizycznych prób STOP**.

## Jak powstał wynik

W trzech seriach masowych natywne programy C wykonały operacje na SQLite z regułami z badanej rewizji. Osobne połączenie do odczytu sprawdzało osiągnięty stan. Przygotowanie części autoryzacyjnej realizowały kontrolowane dane testowe. Odtworzenie pełnej drogi od dyspozycji do wykonania było odrębną próbą. W sklepie niezależne sprawy zapisywano partiami, a każdy wynik powiązano z konkretną sprawą po zatwierdzeniu partii.

Pierwsza konfiguracja księgi dopuszczała w danych testowych rachunek źródłowy i walutę poza zakresem podpisanego procesu. W pierwszej konfiguracji magazynu występowały aktywne mandaty z kombinacjami epoki i wersji, których bieżący interfejs nie tworzy. Fragmenty uruchomione z tymi konfiguracjami wyłączono. Masowe serie księgi i rezerwacji wykonano od początku na skorygowanych generatorach. Rewizja produktu pozostała ta sama. Wyłączono 16 000 000 domkniętych prób rozwojowych magazynu i 9 500 000 księgi oraz częściowe bloki. Żadna z tych liczb nie wchodzi do 200 milionów. Osiągalność prawidłowych konfiguracji sprawdzono oddzielnie przez interfejsy aplikacji.

Status per ID zajmuje jeden bajt. Audyt porównał wymagane zachowanie z bitem faktycznego wyniku, sprawdził pozostałe pola oraz ciągłość zakresów i sumy SHA-256. W plikach domen są też skróty odczytanych wartości lub wejść i odpowiedzi oraz kontrole referencyjne. Suma SHA dokumentuje dane odtworzenia, a wniosek o poprawności opiera się na porównaniu z zadanym oczekiwaniem.

W dodatkowej kontroli audytora skopiowano po jednej partii z każdej domeny. W każdej kopii zmieniono jedną zgodę i jedną blokadę, a następnie przeliczono sumę SHA-256. Audyt porównujący wynik z oczekiwaniem dla danego ID wykrył wszystkie osiem zmian. Oddzielna kontrola potwierdziła powiązanie 400 manifestów z badaną rewizją i ostatecznymi generatorami.

## Kontrola przez pełne interfejsy

Na nowym, odrębnym ziarnie wykonano wszystkie 97 scenariuszy poprzedniej kampanii. Warunki odbioru spełniło **2 000 000/2 000 000**. Wśród nich było 1 500 000 prób SQLite i 500 000 ocen programowej bramki. Kontrola obejmowała m.in. normalny proces składania zamówienia, ponowienia, współbieżność, niezależny odczyt i podpisany obieg M7. Porównanie skrótów wejść dla odpowiadających sobie ID w poprzedniej i obecnej kampanii wykazało 0 zgodnych par na 2 000 000. Te wyniki można odtworzyć z tabel CSV obu kampanii.

Populacje były deterministycznie warstwowane. Wynik opisuje badane scenariusze, rozkład parametrów i warunki lokalnego stanowiska programowego. Częstości zdarzeń w rzeczywistym wdrożeniu ani fizycznego zapobiegania kontaktowi ramienia w tym doświadczeniu nie mierzono.

## Materiały

W repozytorium udostępniono kod, 200 milionów statusów jednostkowych, indeksy, skróty i podsumowanie obu kampanii. Pełny pakiet danych zawiera także INSTRUKCJA.md oraz cztery surowe tabele CSV dodatkowej kontroli integracyjnej. Podstawą badania jest publiczna rewizja f92364429124e249e81e03e9ad486a1bbedc2c1e. [Kod badanego wydania](https://github.com/DonkeyJJLove/meta-bom-ai/tree/f92364429124e249e81e03e9ad486a1bbedc2c1e) · [Protokół 97 scenariuszy](https://github.com/DonkeyJJLove/meta-bom-ai/tree/f92364429124e249e81e03e9ad486a1bbedc2c1e/badanie/proby-2m)

### Pobierz wyniki i powtórz audyt

[Pobierz pełne dane i kod z GitHuba (ZIP, 147 MB)](https://github.com/DonkeyJJLove/meta-bom-ai/releases/download/dane-200m-v1.2.1/Meta_BOM_AI_200M_wyniki_i_kod.zip)

Pełny ZIP zawiera 200 000 000 statusów prób, cztery surowe tabele CSV z 2 000 000 dodatkowych prób integracyjnych, raport, kod i instrukcję. Plik ma 147 062 023 bajty. Jego SHA-256 to `f025a9e16336a61a4d841b155889bffd90e09a85c77a99014424c93ed9bb4a60`.

[Pobierz pakiet samych wyników jednostkowych (ZIP)](200M-wyniki.zip) · [Wyniki audytu według domen i scenariuszy](wyniki.json) · [Wyniki kontroli integracyjnej](integracja-wyniki.json) · [Opis pól i weryfikacji](AUDYT.md)

Pakiet wyników jednostkowych zawiera 400 plików binarnych, po 500 000 statusów w każdym, wraz z indeksami SHA-256 i dodatkowymi obserwacjami. Powtarzalny format statusów umożliwia ich silną kompresję. Skrót SHA-256 tego mniejszego pakietu wynosi `e1dcb3ea53bcee1011e4001bd6344fbdbd8806735d60a4b8f74f85c9f7a22bc6`. Z katalogu głównego repozytorium wykonaj:

~~~sh
D=badanie/proby-200m
python -m zipfile -e "$D/200M-wyniki.zip" odczyt-200m
python "$D/audyt.py" odczyt-200m --output moj-audyt.json
~~~

Aby rzeczywiście wykonać ponownie wszystkie operacje, użyj Pythona 3.12 na Linuksie, kompilatora C11, OpenSSL i biblioteki SQLite z JSON1. Każda domena ma oddzielny generator i katalog wyników.

~~~sh
D=badanie/proby-200m
for domena in shop booking m7 robot; do
    python "$D/$domena.py" "powtorzenie-200m/$domena" || exit 1
done
python "$D/audyt.py" powtorzenie-200m --output powtorzenie-200m/audyt.json
~~~

[Sklep](shop.md) · [Rezerwacje](booking.md) · [Księga M7](m7.md) · [Bramka chwytu](robot.md) · [Plan odbioru](PROTOKOL.md)
