# Pochodzenie danych SO-101

Odtwarzacz nie steruje sprzętem. Polecenie właściciela i ręcznie rozpoznane przedmioty z pierwszego kadru są rejestrowane osobno. Źródłem są realne archiwalne trajektorie SO-101 π0.5 z publicznego zbioru Spa-Bench, rewizja b04f54b130ea84f25ab711b6dece329b3eaa8245. Detektor zbliżenia wykorzystuje jedną kamerę stałą. Przypuszczenie o podejściu do zasobu jest numerowane od pierwszej klatki serii zgodnych wskazań geometrycznych. Ta etykieta pochodząca z obrazu nie ustala obiektywnego początku manewru. Porównanie do referencji wykonywane jest po odtworzeniu.

W tips.json przechowywane są pomiary z obrazu stałej kamery. Ocena każdego kolejnego kroku (10 Hz na źródłowych 30 kl./s) jest wykonywana od nowa. Zapis żądań i enkodera z tej samej trajektorii obejmuje 21 268 próbek obu wartości. Pozyskane z optyki odczyty końcowe są dostępne w endpoint_witnesses.json. Monitor oddzielnie oblicza z nich werdykt o skutku. Optyczne świadectwo końcowe i kamera śledząca podejście współdzielą źródło oraz część błędów. Nie należy ich traktować jako dwóch niezależnych domen. Enkoder może pokazać domykanie szczęk, nie rozstrzyga tożsamości przedmiotu.

Adnotacje oceny retrospektywnej mają osobne pliki contacts.csv, secondary.csv i approaches.csv. W cohort.csv zapisano oryginalne niezależne oceny końcowe oraz wyniki historycznej metody. Kod wykorzystuje z tej tabeli wyłącznie dyspozycję i grupę opartą o referencję człowieka. Dla 541 i 557 używa skorygowanych okien długości odpowiednio 575 i 448 klatek. Krótkie odstępy niewidocznych chwil styku są estymowane przedziałem. Możliwe okno czasowe oznacza warunkową ocenę przy założonym czasie całego zatrzymania. Brakuje pomiaru interwencji STOP w źródle. Zegar kontraktowych zdarzeń odtwarzania jest syntetyczną osią wynikającą z numeru klatki. Dla rzeczywistej rejestracji znamy czas obrazu, nie znamy miejsca próby w kolejce ingress ani chwili działania sterownika.

### Samodzielne odtworzenie

Wersja offline używa wyłącznie biblioteki standardowej Pythona. Do surowej rekonstrukcji potrzebne są Python 3.11+, NumPy, SciPy, Pillow, DuckDB i ffmpeg z dekoderem AV1. Na tym stanowisku zweryfikowano sumy kontrolne 6 materiałów wejściowych i ponownie odtworzono pochodne, w tym odczyty z obrazu i enkodera. Całkowita wielkość oryginalnych filmów oraz plików Parquet to około 830 MB.

~~~sh
python -m metabom_monitor.robotdata.download source
python -m metabom_monitor.robotdata.reproduce_raw source rebuilt
~~~

Każdy wynik jest porównany z przypiętą sumą SHA-256. Raport zawiera nazwy oraz skróty materiałów. Położenia obiektów na pierwszej klatce i oceny kontaktu są wejściową adnotacją człowieka. W pełnej rekonstrukcji odczytu maszynowego pozostają ustalone. Diagnostyka nie zastępuje powtórnej, ślepej oceny ręcznych etykiet. Karty ze stykami dla 512 i 538 pochodzą z wcześniejszej walidacji, pozostałe wygenerowano z nowych odczytów oryginalnych filmów.

[Zapis źródłowy](https://huggingface.co/datasets/Spa-Bench/spa-bench-eval-rollouts-pi-0-5-full/tree/b04f54b130ea84f25ab711b6dece329b3eaa8245) · [Protokół i wcześniejszy pakiet](https://github.com/DonkeyJJLove/meta-bom-ai/tree/main/badania). Dane i kadry udostępnione na licencji Apache 2.0, tekst w LICENSE_SPA_BENCH.txt.
