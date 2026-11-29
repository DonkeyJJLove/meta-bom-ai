# Próba odbiorcza dwóch milionów decyzji

Punktem odniesienia jest opublikowana rewizja 1a3a8b187c7555f67bc065c29a002f7f39a52994 (wersja 1.2.0). Plan zapisano przed ukończeniem pomiarów.

## Populacja i jednostka

Dokładnie 500 000 dyspozycji zakupu, 500 000 dyspozycji rezerwacji, 500 000 dyspozycji księgowych M7 i 500 000 historii ocenianych przez programową kontrolę zgody na chwyt. Pierwsze trzy serie korzystają z rzeczywistych implementacji SQLite. Czwarta seria podaje syntetyczne, oznaczone źródłowo obserwacje do funkcji oceniającej. W każdej rodzinie są zarówno przypadki dopuszczalne, jak i takie, które wymagają wstrzymania lub odrzucenia. Jednostkę liczymy raz, nawet jeżeli scenariusz obejmuje ponowienie, konkurencyjny zapis lub zebranie więcej niż jednej próbki. Przebiegi po poprawce to powtórzenie tych samych przypadków.

Dla każdego przypadku generator wyprowadza dane z identyfikatora i stałego ziarna MB2-20261129-A. Przedziały numerów to kolejno 1–500 000, 500 001–1 000 000, 1 000 001–1 500 000 i 1 500 001–2 000 000. Wcześniejszy milion służy jako odrębny materiał porównawczy. Nowa kampania nadaje taki sam udział czterem kontrolom decyzyjnym. Jej skład różni się od poprzedniej kampanii.

## Kryterium wyniku

W każdej rodzinie wynik dodatni wymaga jednocześnie zgodnego dopuszczenia operacji prawidłowej i odrzucenia operacji niedozwolonej na wszystkich odpowiadających im wejściach. Dla baz danych porównujemy uprawnienie z odczytanym skutkiem, w tym z treścią i liczbą utrwalonych rekordów. Zachowanie istniejącego poprawnego wpisu jest pożądane przy odrzuconej próbie jego podmiany. Dla bramki chwytu porównujemy zgodę z referencją ustaloną z warunków dyspozycji i dostępnych odczytów. Raport podaje oba mianowniki. Poprawne wstrzymanie przy braku warunków do autoryzacji liczy się w klasie BLOCK.

Dla operacji niedozwolonych podajemy rozłączny podział na blokady, skutki wykryte po zapisie i skutki przeoczone. Skutek w referencjach kontrolnych i wskazanie samej bramki programowej mają odrębne znaczenie. Liczbę błędnych odrzuceń operacji dopuszczalnych raportujemy osobno. Rozbieżność w uzasadnieniu, odczycie lub liczbie skutków wymaga sprawdzenia także przy zgodnych etykietach binarnych. Błąd pomiaru, wyjątek lub brak oczekiwanego materiału dowodowego wymaga wyjaśnienia oraz poprawnego powtórzenia.

W razie rozbieżności z kontraktem zachowujemy dowody pierwotnego wyniku, opisujemy poprawkę i ponawiamy pomiar z tymi samymi wejściami. Odbiór wymaga kompletu identyfikatorów, weryfikacji pól dowodowych, pozytywnych kontroli oraz braku niewyjaśnionych błędów. Oddzielne testy regresji, przegląd nagrań i testy panelu nie zwiększają mianownika dwóch milionów. Materiał nie obejmuje eksperymentu z fizycznym zatrzymaniem SO-101.
