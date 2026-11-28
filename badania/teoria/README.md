# Od cyklometru semantycznego do monitora zasobu

Mapa pięciu etapów wyjaśnia, skąd w monitorze SO-101 wzięły się identyfikator przedmiotu wskazanego przez użytkownika, niezależny odczyt skutku i odpowiedź `UNKNOWN`. Każdy etap ma własne dane odniesienia, mianowniki i kod. Wyniki osiągnięte na GPU, w bazie rezerwacji lub na danych UCI nie powiększają próby fizycznych zatrzymań ramienia.

| Etap | Doświadczenie i wynik | Materiał |
|---|---|---|
| 1. Rekonstrukcja i niezależny pomiar | Model konwencji Niemcy–Polska / Polska–Niemcy oraz 2 mln prób syntetycznych. Przy pokryciu 80% błąd rozstrzygniętych decyzji spadł z 31,99% do 15,52% po dodaniu bieżącego pomiaru. Regulator stanowy wyposażony w te same dane i regułę wydał identyczne decyzje. | [Raport](raporty/01-cyklometr.md) · [Kod, protokoły, pomiary](pakiety/01-cyklometr.zip) · [Predykcje modelu językowego M3](pakiety/01-predykcje-m3.npz) |
| 2. Walidacja zasobu | Doświadczenia na GPU i systemie plików oraz osobna analiza publicznych próbek siły i momentu UCI. Przy identycznej informacji i polityce regulatory dały identyczne decyzje w 512 epizodach. Zestaw UCI nie identyfikuje jednocześnie obiektu wskazanego i dotkniętego. | [Raport](raporty/02-walidacja.md) · [Oryginalny pakiet kodu i wyników](pakiety/02-walidacja.zip) |
| 3. Powiązanie mandatu, zapisu i skutku | 22 warianty na 40 tys. wspólnych losowań, czyli 880 tys. wyników. Są także próby równoczesnej rezerwacji, profil podpisanego śladu, audyt niezależnym odczytem i propagacja komunikatów w sieci. | [Raport](raporty/03-meta-bom.md) · [Kod, protokoły i wyniki](pakiety/03-meta-bom.zip) |
| 4. Obserwowalność i polityki | Wyczerpujące sprawdzenie dziewięciu polityk na 126 harmonogramach (1134 wyniki). Model rozróżnia dostępne obserwacje, dozwoloną operację i rzeczywisty skutek. Bada także wspólne pochodzenie pozornie niezależnych wskazań. | [Raport](raporty/04-obserwowalnosc.md) · [Modele, protokoły, tabele](pakiety/04-obserwowalnosc.zip) |
| 5. Wykonawca i niezależny świadek | Lokalny prototyp rezerwacji w SQLite. Na chronionej ścieżce 12/12 prawidłowych zapisów, 52/52 odrzuconych prób niedopuszczalnych i 4/4 wstrzymane przy wspólnym źródle. W osobnym teście ośmiu dokonanych błędnych zapisów wynik to cztery alarmy oraz cztery `UNKNOWN` po odłączeniu świadka. | [Raport odbioru](raporty/05-prototyp.md) · [Prototyp, testy i dane](pakiety/05-prototyp.zip) |

## Odtworzenie

Z katalogu zawierającego tę instrukcję uruchom poniższe polecenia. Skrypt korzysta z Pythona 3.11+ i programu GNU gzip. Argumentem jest nowy katalog roboczy. Wszystkie dane do tego kroku są w repozytorium.

```sh
python3 rozpakuj.py ./odtworzenie
```

Skrypt sprawdza SHA-256 każdego archiwum, umieszcza pełne predykcje M3 w katalogu modelu i odtwarza 880 000 oryginalnych wierszy Meta-BOM z tabeli trajektorii i wyników warunkowych. Sprawdza następnie wszystkie pięć manifestów. Własny pomiar na nowym GPU wymaga sterownika CUDA. Samo sprawdzenie utrwalonych śladów sprzętowych odbywa się offline.

```sh
(cd odtworzenie/cyklometr && python3 -B teoria/sprawdz.py)
(cd odtworzenie/metabom && python3 -B verify_results.py)
(cd odtworzenie/sem_run && python3 -B model/check.py)
(cd odtworzenie/pilot_v1 && python3 -B demo.py)
```

Instrukcje wszystkich eksperymentów wraz z zależnościami znajdują się w pięciu rozpakowanych plikach `README.md`. Do weryfikacji podpisanych śladów Meta-BOM potrzebna jest biblioteka `cryptography`; zależności tego etapu określa `metabom/requirements.txt`. Część skryptów odtwarzających wykonanie ponownie zapisuje wyniki w katalogu roboczym. Źródłowe archiwa w repozytorium pozwalają w każdej chwili utworzyć nową kopię.

## Materiały projektowe

Pierwszy dokument określa tezy, rozdzielenie planisty, wykonawcy i świadka oraz sposób falsyfikacji. Drugi i trzeci prowadzą od wyników teoretycznych do interaktywnego projektu lokalnego prototypu. Czwarty definiuje zakres odbioru dla rzeczywistych nagrań robota.

| Dokument | Zakres |
|---|---|
| [Meta-BOM, MSC i IOAC](prompty/01-meta-bom.md) | Model mandatu i ślad wykonania |
| [Badanie teoretyczne ochrony semantyki](prompty/02-teoria.md) | Model obserwacji, kontrprzykłady i porównanie polityk |
| [Projekt interaktywny](prompty/03-projekt.md) | Wymagania prototypu, pytania projektowe i kryteria testów |
| [Specyfikacja wydania SO-101](prompty/04-so101.md) | Detekcja rozbieżności przed chwytem, testowanie i ograniczenia wyniku |

## Pochodzenie wydania

Kod, tabele zbiorcze, protokoły i publiczne przykłady pochodzą z kolejnych etapów projektu ukończonych 28 listopada 2026 r. Symulowane podpisy w makiecie używają jawnych kluczy demonstracyjnych. Prywatne odsyłacze w historycznych dokumentach zastąpiono adresami publicznych odpowiedników lub opisem cytowanego materiału. Raporty udostępniono w Markdown, a ilustracje pierwszego raportu zachowano obok niego. Manifesty wewnętrzne obejmują te publiczne wersje plików. Pełna treść zdekompresowanej tabeli `paired/raw.csv.gz` ma SHA-256 `480c69b6412757571688b121728ed9ad86d4a0c6d7cf69b0756dcf08426e9aea`.

Archiwum walidacji GPU i danych UCI jest identyczne bajtowo z wydaniem w repozytorium autora (SHA-256 `22f9c7f6a34a8ff718f7798a7b23be5e555fca82a3a746346512db5f96a96e94`). Informacje o źródłach, warunkach użycia i autorach danych UCI znajdują się w jego pliku `dane/pochodzenie.json`. [Publiczne wydanie walidacji](https://github.com/DonkeyJJLove/writeups/blob/0a212fcdbdbe44e7d3d199b288d6f1bd263f36c7/artyku%C5%82y/Walidacja_cyklometru_dane_i_kod.zip) · [UCI Robot Execution Failures](https://doi.org/10.24432/C5M89N)
