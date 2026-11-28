# Nagrania fizycznego SO-101

[![Chwila alarmu. Chwytak zbliża się do zielonej temperówki po prawej stronie czerwonej.](podglad.jpg)](./meta-bom-so101.mp4)

**[Odtwórz lub pobierz film z epizodu 512 (MP4, 815 KiB)](https://raw.githubusercontent.com/DonkeyJJLove/meta-bom-ai/main/media/meta-bom-so101.mp4)** · [Plik w repozytorium](./meta-bom-so101.mp4)

Film pokazuje dwa widoki tego samego podejścia SO-101. Użytkownik wskazał czerwoną temperówkę. Po lewej znajduje się obraz ze stałej kamery, po prawej obraz z nadgarstka. Monitor wykorzystuje widok stały i zarejestrowane początkowe położenia obiektów. Kamera nadgarstkowa pomaga czytelnikowi ocenić ruch. Zielona temperówka leży na prawo od czerwonej na obrazie z kamery stałej.

| Czas od początku epizodu | Klatka | Co widać lub co obliczył monitor |
|---|---:|---|
| 0,00 s | 0 | Początkowe położenia temperówek są oznaczone na obrazie. |
| 4,00 s | 120 | Trzecie kolejne zgodne wskazanie zielonej temperówki wywołuje alarm w odtworzeniu. |
| 4,50 s | 135 | Chwytak i zielony przedmiot nadal dzieli widoczny odstęp. W tej scenie udokumentowane wyprzedzenie wynosi co najmniej 0,50 s. |
| 10,30 s | 309 | W materiale widać skutek kontaktu. Dokładna chwila pierwszego dotknięcia pozostaje nieustalona. |

Materiał obejmuje 310 kolejnych klatek źródłowych na kamerę, z numeracją od zera i częstością 30 kl./s. Zegar w prawym górnym rogu wskazuje czas w doświadczeniu. Dla czytelności cztery podpisane kadry zostały zatrzymane w montażu na dodatkowe 3, 3, 3 i 4 sekundy. Cały plik ma przez to 23,33 s. Robot na stanowisku kontynuował ruch. Alarm nałożono przy odtwarzaniu nagrania. W tej próbie do ramienia nie wysłano STOP.

## Pochodzenie i warunki użycia

Materiał pochodzi z epizodu 512 zbioru **Spa-Bench Evaluation Rollouts — pi0.5 (Full)**, rewizja `b04f54b130ea84f25ab711b6dece329b3eaa8245`. Autorzy oznaczyli zbiór licencją Apache-2.0. W opracowaniu wybrano fragment obu strumieni, wykadrowano obrazy i ułożono je obok siebie. Dodano opisy po polsku, oznaczenia obiektów, wskazanie monitora oraz zatrzymania obrazu. Miniatura pochodzi z tej samej sekwencji. [Karta i informacja o licencji w wersji źródłowej](https://huggingface.co/datasets/Spa-Bench/spa-bench-eval-rollouts-pi-0-5-full/blob/b04f54b130ea84f25ab711b6dece329b3eaa8245/README.md) · [Pełny tekst licencji kadrów](../monitor/LICENCJA_DANYCH.txt)

## Odtworzenie filmu z oryginałów

Skrypt weryfikuje SHA-256 obu plików przed dekodowaniem. Pierwszej klatce epizodu 512 odpowiada klatka 4908 w pliku kamery stałej i 36293 w pliku kamery nadgarstkowej. Pozycje określono na podstawie metadanych epizodu. Obie sekwencje zostały wyrównane do początku epizodu. Znaczniki nie dokumentują precyzji sprzętowej synchronizacji kamer. [Kamera stała, plik 026](https://huggingface.co/datasets/Spa-Bench/spa-bench-eval-rollouts-pi-0-5-full/blob/b04f54b130ea84f25ab711b6dece329b3eaa8245/videos/observation.images.middle/chunk-000/file-026.mp4) · [Kamera nadgarstkowa, plik 021](https://huggingface.co/datasets/Spa-Bench/spa-bench-eval-rollouts-pi-0-5-full/blob/b04f54b130ea84f25ab711b6dece329b3eaa8245/videos/observation.images.wrist/chunk-000/file-021.mp4)

Na Linuksie potrzebne są Python 3.11 lub nowszy, Pillow, FFmpeg z dekoderem AV1 i enkoderem libx264 oraz czcionki Open Sans i DejaVu Sans Mono z pakietów `fonts-open-sans` i `fonts-dejavu-core`. Po pobraniu wymienionych plików źródłowych pod nazwami `middle26.mp4` i `wrist21.mp4` do katalogu `source`, poniższe polecenia uruchomione w głównym katalogu repozytorium odtworzą film i miniaturę.

```sh
python -m pip install Pillow
python media/render.py source wynik-filmu
```

## Dwa rzeczywiste zatrzymania na SO-101

**[E175 — fizyczne zatrzymanie podczas składania (MP4)](https://raw.githubusercontent.com/DonkeyJJLove/meta-bom-ai/main/media/stop/e175.mp4)** · **[E186 — fizyczne zatrzymanie podczas obrotu (MP4)](https://raw.githubusercontent.com/DonkeyJJLove/meta-bom-ai/main/media/stop/e186.mp4)** · [Oba pliki w repozytorium](stop/)

Copyright 2026 Rok Benko and the Roboglot contributors. Filmy z projektu Roboglot (repozytorium Quackd, rewizja `9820c981f33a4c218269dc455641a27e1a124c39`) zostały przez nas przekodowane z opublikowanych animacji GIF do MP4/H.264. Zachowano pełny kadr, kolejność oraz oryginalny czas prezentacji każdej klatki. E175 ma 93 klatki i trwa 6,20 s przy przyspieszeniu autora 10×. E186 ma 115 klatek i trwa 7,67 s przy przyspieszeniu 5×. Oba pliki mają rozdzielczość 800 × 450. Odtwarzają ręczne interwencje operatora. Ich czas ekranowy nie mierzy fizycznego hamowania. [Licencja Apache-2.0](stop/LICENSE) · [Nota autora i osób trzecich](stop/NOTICE) · [Pochodzenie i zasady licencyjne projektu](https://github.com/rokbenko/quackd/blob/9820c981f33a4c218269dc455641a27e1a124c39/docs/reference/licenses.md)

## Źródłowe nagrania i logi

| Nagranie | Co zarejestrowano |
|---|---|
| [Quackd E175 — Ctrl-C podczas składania](https://raw.githubusercontent.com/rokbenko/quackd/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e175/log/run.gif) · [Opis i log](https://github.com/rokbenko/quackd/blob/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e175/README.md) | Ręczne przerwanie składania. Pierwszy odczyt pozycji został oznaczony 8 ms po wysłaniu STOP. |
| [Quackd E186 — Enter podczas obrotu](https://raw.githubusercontent.com/rokbenko/quackd/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e186/log/run.gif) · [Opis i log](https://github.com/rokbenko/quackd/blob/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e186/README.md) | Od naciśnięcia klawisza do wysłania STOP upłynęło 20,4 ms. |
| [Agarwal i Raghunathan — przejazd bez filtra](https://yathag.github.io/multilink-safety-filter/static/videos/hw_1_unshielded_moving_hazard.mp4) · [Przejazd z filtrem](https://yathag.github.io/multilink-safety-filter/static/videos/hw_2_shielded_moving_hazard.mp4) | Dwie sprzętowe próby z przeszkodą podczas ruchu. W całym doświadczeniu bez kontaktu zakończyło się 5/16 prób bez filtra oraz 13/16 z korektą trajektorii. |

[Pełny raport pomiarów STOP, HOLD i kontaktu](../badanie/RAPORT.md)
