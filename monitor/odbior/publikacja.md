# Weryfikacja wersji udostępnionej na GitHub

28 listopada 2026 r. sprawdzono publiczne drzewo źródeł, koło dystrybucyjne, obliczenia badawcze i gotowy plik HTML na Linuksie z Pythonem 3.12.14.

| Co uruchomiono | Wynik |
|---|---|
| Testy źródeł przez `python check.py` | 43/43 zaliczone |
| Instalacja koła w nowym środowisku wirtualnym bez sieci i ponowne `python -I check.py --installed` | Te same 43/43 zaliczone |
| `demo`, `summary`, `explain 512 --frame 120`, `replay 512 --budget-ms 500` i `verify` | Pierwszy alarm w klatce 120. Kontrola 39 plików zapisu i 79 wejść dała pustą listę rozbieżności. |
| Testy porównawcze w `research/comparison` | 4/4 zaliczone. Ponowna ocena odtworzyła bajt w bajt `comparison.csv` i `metrics.json`. |
| Odtworzenie od oryginalnych nagrań i tabel Spa-Bench | 6 materiałów źródłowych i 8 plików pochodnych zgodnych z oczekiwanymi SHA-256. |
| Powtórzenie ekstrakcji dla porównania 29 + 20 epizodów | 49 epizodów, 3745 próbek w odłożonej grupie. Odtworzone pliki `inputs.csv` i `holdout_prefix.csv` zgodne bajt w bajt. |
| Otworzenie samodzielnego panelu HTML w Chromium | Przełączono wszystkie 29 epizodów i załadowano ich ilustracje, sprawdzono 8 wartości budżetu względem Pythona, błędny budżet, trzy scenariusze SQLite i układ mobilny. Nie wystąpiły błędy JavaScript ani żądania HTTP(S). |

Instalacja dotyczy koła [metabom_monitor-1.0.0-py3-none-any.whl](../dist/metabom_monitor-1.0.0-py3-none-any.whl). SHA-256 opublikowanego koła to `df0c750859a62f2952176c3ef037509ea897bed3731dbecbee7cb72386b08897`. W publicznej kopii zaktualizowano dokumentację i adresy materiałów. Pierwotny wynik instalacji z wcześniejszą sumą koła przechowuje [historyczny protokół wydania](instalacja.json). Kod wykonawczy Pythona i materiały pomiarowe są zgodne z pierwotnym pakietem.

Sumy sześciu źródeł oraz ośmiu plików wynikowych zapisano w [protokole reprodukcji](odtworzenie_ze_zrodel.json). Ślad monitora jest pasywnym odtworzeniem. Pole `actuator_present` ma wartość `false` również przy decyzji `HOLD`.
