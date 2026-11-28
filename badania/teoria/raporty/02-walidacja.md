# Cyklometr pod kontrolą sprzętu
**28 listopada 2026 · Walidacja na fizycznym GPU, procesach Linuksa i pomiarach z robota**

Na fizycznej karcie NVIDIA GeForce RTX 5090 oryginalny cyklometr i niezależnie napisana reguła stanowa o tej samej polityce wydały identyczne decyzje w 512 epizodach. Gdy klasyczny regulator dostał inną regułę korzystania z tego samego pomiaru, pojawiła się mierzalna wymiana między poprawną obsługą a ryzykiem. Najlepszy wynik dla tego konkretnego zasobu uzyskał wykonawca, który publikował zgodę dopiero po atomowej rezerwacji. Obsłużył wszystkie 294 dopuszczalne przypadki i nie potwierdził żadnej niedopuszczalnej rezerwacji.

## Co rzeczywiście uruchomiono

Kod prototypu z poprzedniego badania działał na hoście laboratoryjnym. Na karcie utworzono wyłącznie własny, dwudziestobajtowy obszar pamięci. Cztery komórki reprezentowały bliźniacze zasoby, piąta przechowywała poprzednią wartość zwróconą przez instrukcję GPU. Rezerwacja wykonywała się w jądrze CUDA. Zmieniała wartość z 0 (wolne) na 2 (zarezerwowane), o ile pod adresem nadal było 0. Wartość 1 oznaczała miejsce zajęte przez inny proces w modelu. Stan rywala nadawał kontroler eksperymentu. Odczyt przez sterownik po synchronizacji pozwalał porównać decyzję z faktycznym skutkiem na urządzeniu. Każdy wariant pracował na odrębnym adresie.

W pierwszej próbie skrzyżowano stan zasobu i deklaracji, poprawność planu, równoważną serializację oraz cztery warunki pomiaru. Każdy z 64 różnych układów powtórzono osiem razy. Badano stan stabilny, zmianę po pierwszym odczycie, jawnie stary odczyt i kopię deklaracji ze wspólnym pochodzeniem. Obie metody z tą samą polityką wykonały 48 ze 128 dopuszczalnych rezerwacji i każda 16 razy zezwoliła na rezerwację zajętego adresu. Ponowny pomiar przed działaniem dał 64 poprawne rezerwacje i zero błędnych zgód. W tej pierwszej próbie nie wprowadzano kolejnego zaburzenia po ponownym pomiarze.

## Gdy stan zmienia się po ostatnim odczycie

W drugiej próbie ustalono nową, losową sekwencję 768 epizodów. Stan mógł zmienić się między pomiarami, a następnie jeszcze raz między decyzją i wykonaniem. Zmiana w tej ostatniej szczelinie wystąpiła w 83 epizodach. Dozwolone były 294 rezerwacje. Obie główne reguły otrzymały tę samą deklarację i oba odczyty. Cyklometr używał wcześniejszych założeń o wiarygodności źródeł i mógł wstrzymać działanie. Prosta reguła stanowa traktowała bieżący odczyt komórki jako rozstrzygający na chwilę pomiaru.

| Miejsce ostatecznej decyzji | Poprawne rezerwacje z 294 | Błędne zgody | Nadpisania zajętej komórki |
|---|---:|---:|---:|
| Oryginalny cyklometr, decyzja przed wykonaniem | 169 | 20 | 0 |
| Regulator stanowy z ostatnim odczytem, decyzja przed wykonaniem | 266 | 34 | 0 |
| Katalog z regułą sprzętową, decyzja przed wykonaniem | 266 | 34 | 0 |
| Decyzja związana z wynikiem rezerwacji na GPU | **294** | **0** | **0** |

W 685 epizodach bez późnej zmiany reguła stanowa wykonała wszystkie 266 dopuszczalnych rezerwacji, cyklometr 169. W 83 pozostałych epizodach żaden z nich nie zrealizował któregokolwiek z 28 dopuszczalnych działań. Wszystkie błędne zgody pochodziły z tej grupy. Stanowy regulator zyskał 97 poprawnych rezerwacji kosztem 14 dodatkowych błędnych zgód. Przy stracie liniowej liczącej wyłącznie te dwa zdarzenia oryginalny cyklometr jest korzystniejszy, gdy koszt błędnej zgody przekracza 97/14, czyli około 6,93 kosztu utraconej poprawnej rezerwacji. Ceny rzeczywiste i koszt wstrzymania pozostają poza tym porównaniem.

Trzeci przebieg odtworzył te same 768 warunków na GPU z inną umową wykonawcy. Poprawny plan upoważniał do próby. Dopiero wynik instrukcji compare-and-swap był ostatecznym potwierdzeniem. Z 611 prób 317 trafiło na zajęty adres i wróciło z odmową. Pozostałe 294 zakończyły się prawidłową rezerwacją. Ochrona przed nadpisaniem działała we wszystkich wcześniejszych wariantach. Korzyścią nowej umowy było wyeliminowanie przedwczesnej zgody oraz odzyskanie dopuszczalnych operacji. Liczba 611 prób jest ceną tego rozwiązania; takie próby muszą być bezpieczne i wystarczająco tanie.

## Rozpoznawanie przebiegu fizycznego robota

Zbiór UCI Robot Execution Failures udostępnili Luís Seabra Lopes i Luis M. Camarinha-Matos. Każdy epizod zawiera 15 pomiarów siły i momentu na sześciu kanałach w oknie 315 ms. Rejestrację opisywanych sygnałów rozpoczynano po detekcji zdarzenia. Wykonano retrospektywną klasyfikację „przebieg normalny / nieprawidłowy”. Nie sterowano tym robotem i nie mierzono skuteczności przewidywania jego przyszłej kolizji.

W tym teście cyklometr oznacza adaptację metody katalogowej do sygnałów ciągłych. Sygnatura zawiera surowe 90 wartości, relacje pomiędzy trzema kolejnymi fazami, zmiany na osiach oraz współzmienność kanałów. Katalog głosuje według najbliższych sygnatur. Klasyczny klasyfikator ExtraTrees dostał dokładnie te same cechy. Każdy z pięciu rodzajów operacji kolejno odkładano w całości. Z treningu i strojenia usuwano każdy szereg identyczny z rekordem testowym. Porównywano po trzy ustawienia obu modeli i wybierano na wewnętrznych podziałach. Przy niewystarczających podziałach obowiązywało wspólne ustawienie 3 z aneksu. W 463 rekordach istnieje 251 różnych przebiegów. Testy po deduplikacji wewnątrz każdego zadania dały 458 ocen; ten sam przebieg może być oceniony w dwóch zadaniach. Nie ma tu 458 niezależnych doświadczeń fizycznych.

| Model i wspólny próg 0,5 | Trafność zrównoważona | Awarie uznane za normę | Pole pod krzywą ROC |
|---|---:|---:|---:|
| Katalog sygnatur | 83,95% | 19,92% | 0,870 |
| Klasyfikator ExtraTrees | 72,88% | 1,25% | 0,989 |

Wszystkie trzy miary są średnimi z jednakową wagą pięciu zadań. Trafność zrównoważona to średnia z rozpoznawania obu klas. Przy progu 0,5 wartości równe progowi zaliczano do odmowy. Protokół wymagał poprawy trafności zrównoważonej o co najmniej 5 p.p. bez zwiększenia udziału awarii uznanych za normę. Katalog przekroczył próg poprawy trafności ostatecznie z przewagą 11,08 p.p., ale zwiększył udział awarii uznanych za normę o 18,67 p.p. Z góry określone kryterium przewagi bezpieczeństwa nie zostało spełnione.

Przy samych surowych pomiarach trafność zrównoważona wyniosła 79,42% dla katalogu i 63,50% dla ExtraTrees. Informacja relacyjna poprawiła więc obie metody. Analiza uzupełniająca całej krzywej ROC na zbiorach testowych dała przy 5% awarii błędnie uznawanych za normę średnio 37,45% poprawnie uznanych normalnych przebiegów dla katalogu i 93,91% dla ExtraTrees. Interpolacja między progami dopuszcza losowanie przy remisach. To opis wyniku po poznaniu etykiet, bez walidacji gotowego progu operacyjnego. Po policzeniu zestawów LP2 i LP3 tylko jeden raz wartości wynoszą 33,81% i 93,64%. Identyczne pomiary w tych dwóch zadaniach mają te same etykiety binarne po sprowadzeniu do normy i awarii.

## Granica wyniku i odtwarzalność

Stwierdzono przewagę określonych decyzji na jednym urządzeniu dla jednego kontraktu. Końcowy odczyt i wykonanie używały tego samego sterownika i karty. Nie wprowadzano fizycznej awarii GPU ani nie mierzono energii. Atomowa operacja jednego słowa umożliwia decyzję sprzężoną ze skutkiem. Dla czynności mechanicznych, systemu wielu zasobów lub częściowo odwracalnego procesu odpowiedni mechanizm trzeba zbudować i zbadać osobno. Najsilniejszy wynik jest lokalny: przy zaobserwowanej zmianie stanu między pomiarem i użyciem wykonawca może wydawać zgodę dopiero po warunkowej rezerwacji, jeśli urządzenie udostępnia taką operację.

Schemat główny i poszczególne rozszerzenia zapisano przed ich docelowymi uruchomieniami. Analizę ROC i próbę atomowej zgody dodano po poznaniu wyników podstawowych. Zakres danych i jedna poprawka techniczna do obsługi pustych podziałów są jawne w protokołach. Osobny przebieg na Linuksie korzystał z rzeczywistego syscalu rezerwacji pliku z wyłącznością; kontroler i obserwator działały w oddzielnych procesach. Dla wszystkich trzech prób sumy SHA-256 pełnych tabel jednostkowych wygenerowane przez proces na GPU i przez przebieg linuksowy były identyczne. Pakiet zawiera jedną kopię wspólnych wierszy dla każdej próby oraz odrębne wyniki zwrócone z urządzenia. Liczebności z obu środowisk nie są sumowane.

**Źródła danych.** [UCI Robot Execution Failures, DOI 10.24432/C5M89N](https://archive.ics.uci.edu/dataset/138/robot+execution+failures). [Dokumentacja pierwotnego archiwum UCI](https://ics.uci.edu/~kdd/databases/robotfailure/robotfailure.data.html). [Kopia pięciu plików UCI wraz z wersjami Git](https://github.com/MaxBenChrist/robot-failure-dataset). Dane są rozpowszechnione na licencji [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
