# Dwa miliony prób Meta-BOM AI

Cztery rodziny po 500 000 przypadków sprawdzają, czy system dopuszcza operację zgodną z dyspozycją użytkownika, odrzuca niedopuszczalną i zachowuje materiał potrzebny do odczytania przyczyny. W sklepie, magazynie i księdze M7 oceniający czyta faktyczny stan lokalnej bazy SQLite. W czwartej rodzinie otrzymuje odpowiedź programowej bramki chwytu. Generator dostarcza jej opisaną historię syntetycznych obserwacji. Próby po zmianie kodu zachowują identyfikatory i wejścia pierwszego wykonania.

## Wynik

| Rodzina | Przypadki | Wymagana zgoda | Wymagana blokada | Zaliczone w 1.2.0 | Zaliczone w 1.2.1 |
|---|---:|---:|---:|---:|---:|
| Zakupy SQLite | 500 000 | 180 000 | 320 000 | 500 000 | 500 000 |
| Rezerwacje SQLite | 500 000 | 200 000 | 300 000 | 500 000 | 500 000 |
| Księga SQLite M7 | 500 000 | 150 000 | 350 000 | 500 000 | 500 000 |
| Programowa bramka chwytu | 500 000 | 156 250 | 343 750 | 484 375 | 500 000 |
| **Razem** | **2 000 000** | **686 250** | **1 313 750** | **1 984 375** | **2 000 000** |

Wersja 1.2.0 zaliczyła 99,21875% przypadków przy wspólnej ocenie decyzji i wymaganego dowodu. Wersja 1.2.1 zaliczyła 100% w tej kampanii. Oba wykonania wydały te same binarne rozstrzygnięcia. W żadnym przypadku poprawa kompletności dowodu nie zmieniła zgody na wykonanie.

W trzech bazach 970 000 operacji wymagało powstrzymania zmiany. W 815 000 przypadków przyczyną było naruszenie zakresu mandatu, uprawnienia lub integralności dyspozycji. Pozostałe 155 000 dotyczyło warunków handlowych lub stanu zasobu, w tym zajętej półki i braku salda. W obu klasach liczba niedozwolonych skutków wykrytych po zapisie wyniosła zero, przeoczonych również zero. W 530 000 dopuszczalnych przypadków rejestr zawierał oczekiwany skutek. W serii bramki chwytu oceniano zgodę programową. Liczba fizycznych prób STOP wyniosła zero.

[Wynik audytora z licznikami dla każdego scenariusza](wyniki.json) · [Porównanie identycznych wejść przed i po poprawce](pary.json) · [Testy pakietu i dodatkowe sprawdzenia](regresje.json)

W 6 314 wyścigach zmieniła się tożsamość uprawnionego klienta, który pierwszy uzyskał rezerwację. W każdym takim przypadku jeden klient otrzymał zgodę, drugi odmowę, a baza zachowała dokładnie jeden prawidłowy wpis.

W sprawie 1 500 026 kamera i drugi czytnik wskazywały już właściwy przedmiot. Wcześniej w tej samej operacji zarejestrowano inny cel. Bramka zwróciła HOLD w obu wersjach. W 1.2.0 lista dowodów zawierała command, camera i tag. Po poprawce zawiera również prior-target, czyli identyfikator wcześniejszego odczytu, który podtrzymał alarm. Powtórzone zgłoszenie tej samej obserwacji ma w śladzie jeden identyfikator. Wpis z innej operacji zachowuje osobny zakres.

## Co obejmuje pomiar

97 scenariuszy różni się parametrami żądań, stanem zasobu i dostępnością odczytu. Oczekiwany wynik zależy m.in. od celu, bieżącego uprawnienia, stanu magazynu, salda, czasu oraz pochodzenia sygnałów. Warianty współbieżne oceniamy po liczbie i treści utrwalonych skutków. Przy legalnym ponowieniu wymagamy pojedynczego skutku. Brak dostępnego towaru czy aktualnej wyceny uzasadnia wstrzymanie i ma osobną interpretację od podmiany produktu. Przy sprawnym niezależnym odczycie można zweryfikować decyzję i stan również po utracie odpowiedzi przez agenta.

Wejścia dobrano warstwowo, a nie według częstości zdarzeń u użytkowników. W szczególności każda z 25 000 dyspozycji M7 ma 20 wariantów. Licznik prób odnosi się do zdefiniowanych przypadków. Udział trafień w tym zbiorze opisuje wykonany test. Nie wyznacza prawdopodobieństwa błędu na dowolnej instalacji. Syntetyczna historia bramki nie mierzy rozpoznania obiektu przez fizyczny czujnik, czasu hamowania ani liczby unikniętych kontaktów.

[Protokół odbioru](PROTOKOL.md) · [Sklep](shop.md) · [Rezerwacje](booking.md) · [Księga M7](m7.md) · [Programowa bramka chwytu](robot.md)

Poza budżetem dwóch milionów powtórzono 410 000 przypadków poprzedniej kampanii dotyczących pasywnego monitora, modeli cyklometru i regulatora, integralności śladu i komunikacji. Ich tabele po rozpakowaniu są identyczne bajtowo z poprzednim wykonaniem. Pierwotne błędy klasyfikatorów pozostały widoczne. Na 145 klatkach z 29 nagrań ścisła bramka dała 145 wstrzymań. Zweryfikowano też instalację wheel, 59 testów monitora w wersji źródłowej i zainstalowanej, 24 testy sklepu, 12 księgi, 4 pasywnego porównania i trzy scenariusze interaktywnego panelu. [Sumy SHA-256 i stan odbioru](regresje.json)

## Powtórzenie obu wersji

Polecenia uruchamia się z katalogu głównego poprawionego repozytorium na Linuksie z Pythonem 3.12 oraz SQLite. Księga korzysta z biblioteki cryptography (sprawdzona wersja 50.0.0). Archiwum implementacji M7 jest w projekcie. Polecenia tworzą oddzielne katalogi na wyniki poza checkoutem. Gdy wykonujesz procedurę ponownie, wybierz nowe puste katalogi. Wartości --workers można zmniejszyć bez zmiany populacji. Dla bazowego programu używamy tych samych czterech generatorów z poprawionej rewizji.

~~~sh
D=badanie/proby-2m
WORK=$(mktemp -d)
python -m venv "$WORK/venv"
. "$WORK/venv/bin/activate"
python -m pip install cryptography==50.0.0
git worktree add --detach "$WORK/baza" 1a3a8b187c7555f67bc065c29a002f7f39a52994
mkdir -p "$WORK/baza/$D" "$WORK/przed" "$WORK/po"
for f in shop booking m7 robot; do
    cp "$D/$f.py" "$WORK/baza/$D/"
    python "$WORK/baza/$D/$f.py" "$WORK/przed/$f.csv.gz"
    python "$D/$f.py" "$WORK/po/$f.csv.gz"
done
python "$D/audyt.py" "$WORK/po" --original-robot "$WORK/przed/robot.csv.gz" --output "$WORK/odbior.json"
python "$D/porownaj.py" "$WORK/przed" "$WORK/po" --output "$WORK/pary.json"
~~~

Porównanie obu przebiegów sprawdza identyfikator i skrót parametrów każdego przypadku. W wyścigu dwóch prawidłowo upoważnionych wykonawców zwycięzca zależy od planisty systemu. Oba wykonania muszą pozostawić jeden poprawny wpis. Czas powstania pliku gzip może zmieniać jego sumę przy zachowaniu tych samych wyników. W robot.csv.gz pole correct dotyczy binarnego działania, a audit_correct sprawdza wymagany odsyłacz. Wynik odbioru łączy oba warunki.

[Program audytora](audyt.py) · [Porównanie wiersz po wierszu](porownaj.py) · [Wynik wcześniejszej kampanii miliona prób](../walidacja-kontroli-zasobu/README.md)
