# Jak sprawdzić wyniki w surowej telemetrii

Skrypt używa Pythona 3.10 lub nowszego i jego biblioteki standardowej. Pobiera dziewięć różnych plików JSON z przypiętych rewizji publicznych repozytoriów. Siedem zapisów dotyczy alarmów śledzenia, jeden zawiera oba kierunki testu łokcia, a jeden pochodzi z doświadczenia E186. Polecenia należy uruchomić z katalogu głównego repozytorium.

```sh
python badanie/odtworz_stop.py
python badanie/odtworz_stop.py --offline
```

Pierwsze uruchomienie pobiera pliki, sprawdza ich SHA-256 i zapisuje je pod nazwami odpowiadającymi skrótom. Kolejne odczytuje je z tego samego katalogu i ponownie sprawdza sumy. Domyślną lokalizację `~/.cache/so101-meta-bom-stop` można zmienić opcją `--cache KATALOG`. Tryb offline kończy się błędem, jeśli brakuje pliku. Błąd sumy lub pomiaru daje kod wyjścia 1. Poprawna weryfikacja daje kod 0.

## Co można odtworzyć

| Źródło | Odczyt lub obliczenie | Wynik |
|---|---|---|
| [E186, record.json](https://github.com/rokbenko/quackd/blob/9820c981f33a4c218269dc455641a27e1a124c39/docs/examples/lerobot/e186/log/record.json) | Fizyczny transport i pole `session.drive.brake_ms` | 20,4 ms od klawisza do wysłania polecenia, jeden pomiar |
| [Siedem alarmów śledzenia](../dane/tracking_stops.csv) | Przyczyna błędu, próg, liczba cykli i potwierdzenie zapisu celu `stop_hold.goal_readback_confirmed`. W czterech próbach dostępna także para odczytu pozycji w chwili błędu i celu HOLD | 7/7 potwierdzeń zapisu |
| [Dwa kierunki jednego testu łokcia](../dane/elbow_hold_checks.csv) | Czas próbki `hold_check` minus czas `before_step`. Odczyt po HOLD minus cel utrzymania. Skala 360° / 4095 jednostek | 212,5917 i 211,9348 ms między próbkami. Łokieć +1 i +3 jednostki. Serwo chwytaka 0 i 0 |
 
W kontroli łokcia program źródłowy stosował tolerancję dwóch jednostek na osiach 0, 1, 2, 3 i 5. Pierwszy kierunek przeszedł kontrolę, drugi ją przekroczył. Dla porównywanych osi łokcia i chwytaka skrypt sprawdza również, że wartość celu HOLD pokrywała się z pozycją w próbce poprzedzającej komendę. Zmiana netto może być mniejsza niż pełna droga ruchu między próbkami. Czas do bezruchu wymaga obserwacji ruchu przez pozostałą część interwencji.

Publikacje źródłowe przedstawiają 20 zatrzymań VoiceGuard i wynik doświadczenia z ruchomą przeszkodą jako agregaty. Odczyty E175 wymagają połączenia notatek, tabeli i nagrania. Te trzy przypadki opisuje [raport z odsyłaczami](RAPORT.md). Skrypt dotyczy pomiarów dostępnych w wymienionych dziewięciu zapisach JSON.

Kolumny `log_rows` i `last_control_sample_s` w tabeli siedmiu przebiegów pochodzą z dodatkowych dzienników pętli sterowania. Sprawdzenie tych dwóch kolumn wymaga osobnego porównania z plikami dzienników. Skróty z tabeli dotyczą plików `summary.json`.
