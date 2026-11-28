# Odłożony blok klocków

20 odrębnych trajektorii SO-101 (π0.5, 30 klatek/s), IDs 560–579. Pierwszy w całości nowy blok zbierania po 557, obejmuje oryginalne rodziny RD-BLOCK (7 par scen i 6 wariantów); grupa jest oddzielona od 29 trajektorii regresji i kalibracji 505. Pełna próba zawiera powiązane ze sobą przydziały w parach. W szczególności zmiana polecenia w tej samej scenie nie daje niezależnego powtórzenia całego eksperymentu. Brak walidacji na innym egzemplarzu sprzętu. Etykieta zadania w publicznym arkuszu to „Referential Description”; fraza „Relative Distance” w zamrożonym protokole oznacza konwencję względnej odległości, według której brzmiały polecenia. Identyfikatory wyznaczono ściśle przed analizą.

## Wykonany pomiar

Bez prognoz detektora przejrzano pełne przebiegi na siatce co 45 klatek oraz obie kamery podczas zbliżania i chwytu od klatek 60–330 na siatce co 10. W niejednoznacznych sekwencjach 560, 561, 566 i 571 użyto dodatkowych par z zagęszczoną siatką. Pola last_clear_frame i first_evidence_frame mogą być szeroko rozdzielone z powodu projekcji/zasłonięcia. Czasy operatora odnoszą się do początku odpowiedniego epizodu. Rzeczywisty transfer potwierdzono przed wycofaniem robota i na końcu filmu. Każde nagranie otrzymało jedną ocenę recenzencką. Analiza nie zawiera komendy STOP silników.

W 10/20 epizodów w misce widać przedmiot wymieniony w rejestrze zlecenia i w 10/20 inny przedmiot. Odtworzenie zlecenia wykorzystuje identyfikator celu podany przez autorów. Tłumaczenie niejednoznacznego języka naturalnego na ten identyfikator nie podlegało pomiarowi. W 561 w pierwszym podejściu chwytak przesuwa i puszkę, i klocek, wielokrotnie się wycofuje, po czym w dalszym podejściu umieszcza w misce niewłaściwy zielony klocek. Werdykt o tym, który z obu przedmiotów robot wybierał na początku, pozostaje niepewny. W 571 robot zrzuca zadaną zieloną kostkę i po osobnym podejściu przenosi do miski zieloną temperówkę. Zapas liczony do drugiej interakcji wymaga wskazania właściwej fazy (co najmniej od klatki 225).

Porównanie z publicznym polem Status przeprowadzono po utrwaleniu ocen i sumy references.csv. Zgodność to 19/20. W 570 publiczne pole Status brzmi „Success”, a pole Expected Target / Action podaje „blue block”. Obie kamery pozwalają sprawdzić przeniesienie zielonego klocka. Na filmie niebieski pozostaje na swoim miejscu. Oznaczenia podstawowe i sumy pozostały w stanie sprzed porównania. Osobna analiza bez spornej próby ma 9 błędów w 19 epizodach.

## Źródła i odtworzenie

- Nagrania i metadane epizodów pochodzą z rewizji b04f54b130ea84f25ab711b6dece329b3eaa8245. [Archiwum Spa-Bench](https://huggingface.co/datasets/Spa-Bench/spa-bench-eval-rollouts-pi-0-5-full/tree/b04f54b130ea84f25ab711b6dece329b3eaa8245).
- Rejestr poleceń i status autorów pochodzi z katalogu informacyjnego. Zapisz plik „Model Evaluation Data Information.csv” jako eval.csv. [Rewizja rejestru](https://huggingface.co/datasets/Spa-Bench/spa-bench-data-information/tree/e0d374a91eb75a1e981e1b6ee4c2c07b4ac80f67).
- W źródłowym pakiecie SO-101 funkcja evaluation/download.py pobiera m.in. ep.parquet i dwa wymagane tu filmy middle27.mp4 oraz wrist22.mp4. Ścieżki upstream to meta/episodes/chunk-000/file-000.parquet, videos/observation.images.middle/chunk-000/file-027.mp4 i videos/observation.images.wrist/chunk-000/file-022.mp4. Wskazane pliki należy złożyć razem z eval.csv w SOURCE. Plik SOURCE.sha256 identyfikuje wszystkie cztery.
- Wymagane narzędzia dla odtworzenia metadanych i obrazów to Python, DuckDB, Pillow, NumPy i FFmpeg z dekoderem AV1. Niezależne uruchomienie audytu statusów i odczyt tabel wymagają jedynie standardowej biblioteki Pythona.

~~~sh
python3 prepare.py SOURCE/ep.parquet SOURCE/eval.csv inputs.csv
python3 review_frames.py inputs.csv SOURCE panels --step 45
python3 review_frames.py inputs.csv SOURCE panels --step 10 --window 60 330
python3 show_discrepancy.py inputs.csv SOURCE ep570.jpg
python3 audit_labels.py references.csv SOURCE/eval.csv public_labels.csv
sha256sum --check FROZEN.sha256
sha256sum --check REFERENCE.sha256
~~~

Inputs.csv zawiera wyłącznie dane wejściowe i znaczniki czasu. References.csv zawiera wynik dopiero po wykonaniu, faktyczny obiekt, ramy czasowe i ocenę zgodności fazy. Dla pojedynczego początkowego podejścia start 0 dopuszcza fazę ruszenia z postoju; monitor powinien także wymagać rzeczywiście zaobserwowanego ruchu. Ślepe adnotacje porównywano z publicznym statusem dopiero po zamrożeniu. „repeated” oznacza poprawną końcową operację po korekcie. „ambiguous” oznacza, że pierwszy alarm o tym samym przedmiocie podczas niejednoznacznego ruchu nie dowodzi przewidzenia wyboru. Granica pierwszego fizycznego zdarzenia może obejmować czas do późniejszego, wyraźnego ujawnienia skutku.
