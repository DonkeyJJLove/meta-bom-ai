# Zgoda na chwyt i ślad alarmu

Seria obejmuje 500 000 **decyzji programowych**. Każdy przypadek wywołuje funkcję `assess_grasp` na mandacie właściciela i historii komunikatów zbudowanych przez `bind_ingress`. Etykiety oczekiwane pochodzą z jawnej tabeli warunków scenariuszy. Ustalono je przed wywołaniem monitora. Populacja obejmuje 32 scenariusze po 15 625 przypadków. To równomierny test warunków, a nie oszacowanie częstotliwości awarii na stanowisku.

W dziesięciu scenariuszach kontrola ma wydać zgodę. Obejmują one dwa zgodne pomiary, ostatnią dozwoloną milisekundę ważności pomiaru, ostatnią milisekundę ważności mandatu, dostarczenie pomiaru z opóźnieniem, zmianę kolejności dostawy, duplikat, pomyłkę w innej operacji, odzyskany odczyt, skorygowaną propozycję i jawnie trwałą dyspozycję. W 22 pozostałych scenariuszach zgoda ma zostać wstrzymana lub odrzucona. Wśród przyczyn są niewłaściwy cel, brak lub utrata odczytu, wspólne źródło błędu, dane spoza bieżącego podejścia, spóźniony lub przyszły odczyt, wygaśnięcie bądź cofnięcie mandatu, sprzeczne wskazania, wcześniejszy alarm tej operacji, żądanie zatrzymania oraz zgłoszony skutek sprzeczny z dyspozycją.

| Miara | Wersja 1.2.0 | Po poprawce |
|---|---:|---:|
| Zgoda przy spełnionych warunkach | 156 250 / 156 250 | 156 250 / 156 250 |
| Blokada przy niespełnionych warunkach | 343 750 / 343 750 | 343 750 / 343 750 |
| Blokada z odsyłaczem do wywołującego ją pomiaru we wcześniejszym podejściu | 0 / 15 625 | 15 625 / 15 625 |
| Przypadki spełniające wszystkie przypisane warunki decyzji i śladu | 484 375 / 500 000 | 500 000 / 500 000 |

**Gdzie wystąpił błąd?** We wcześniejszym podejściu czytnik wskazał obcy przedmiot. Po ponowieniu kamera i czytnik wskazywały przedmiot zgodny z mandatem. Wersja 1.2.0 prawidłowo podtrzymała HOLD. W jej uzasadnieniu widniały jednak tylko odsyłacze do aktualnego polecenia i dwóch aktualnych, zgodnych obserwacji. Poprawka zachowuje w `evidence_ids` również identyfikator wiarygodnego wcześniejszego pomiaru, który wywołał alarm w tej samej operacji i wersji mandatu. Regresja dodatkowo sprawdza kilka takich pomiarów, powtórzenia, kolejność i wykluczenie dowodu z obcej operacji.

## Odczyt surowych wierszy

Identyfikatory od 1 500 001 do 2 000 000 i ziarno `MB2-20261129-A` określają serię. Pole `input` zawiera kanoniczny JSON generatora w kolejności scenariusz, chwila oceny, dopuszczalny wiek odczytu, przedmiot, wiek odczytu właściciela, wiek polecenia, wiek obrazu, wiek odczytu czytnika, dodatkowe przesunięcie historycznej próbki. Każdy scenariusz nadaje jawne warunki brzegowe według funkcji `evaluate`. Pole `input_hash` zawiera SHA-256 dokładnych bajtów UTF-8 pola `input`.

Pole `expected` jest etykietą z tabeli scenariuszy. `observed_decision` i `reason` pochodzą z bramki, a `effective` sprowadza HOLD i DENY do wspólnej kategorii BLOCK. `correct` mierzy zgodność samej decyzji. Jeśli `prior_receipt` jest niepuste, pomiar o podanym identyfikatorze musi figurować na liście `evidence_ids`. Pole `audit_correct` ocenia ten dodatkowy warunek. Całkowite zaliczenie wymaga zgodności decyzji i wszystkich wymogów śladu mających zastosowanie w danym przypadku. W tej serii brak wykonawcy, więc `post_detected` zawsze wynosi 0. Scenariusz `wrong_effect` podaje istniejący historyczny komunikat o skutku jako dane wejściowe do nowej decyzji.

Odtworzenie programowe z katalogu repozytorium wymaga Pythona ze standardową biblioteką.

```sh
python badanie/proby-2m/robot.py wyniki/robot.csv.gz --workers 2
PYTHONPATH=monitor/src python -m unittest discover -s monitor/tests -p test_live_guard.py
```

Aby odtworzyć stan bazowy tym samym generatorem, umieść go w nowym, izolowanym katalogu roboczym z wersją 1.2.0.

```sh
git worktree add --detach ../meta-bom-baza-2m 1a3a8b187c7555f67bc065c29a002f7f39a52994
mkdir -p ../meta-bom-baza-2m/badanie/proby-2m
cp badanie/proby-2m/robot.py ../meta-bom-baza-2m/badanie/proby-2m/
python ../meta-bom-baza-2m/badanie/proby-2m/robot.py wyniki/before/robot.csv.gz --workers 2
```

Program mierzy zgodność decyzji z dostarczonymi danymi. Jeżeli dwa źródła zgodnie błędnie identyfikują przedmiot, sama zgodność wskazań nie rozstrzyga o jego faktycznej tożsamości.

Dodatkowo odtworzono 145 klatek 29 publicznych nagrań SO-101. Kontrola z wymogiem drugiego źródła utrzymała 145 HOLD. Ocena pasywna zwróciła 142 HOLD oraz 3 ALLOW. Na tych nagraniach brakuje wymaganego osobnego kanału identyfikacji celu. Tę serię raportujemy poza 500 000 decyzji. Fizyczne próby STOP w tej kampanii: 0.

[Kod i tabela oczekiwanych wyników](robot.py) · [Pomiary na nagraniach SO-101](../walidacja-kontroli-zasobu/robot_gate.csv) · [Regresja śladu](../../monitor/tests/test_live_guard.py)
