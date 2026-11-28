# Panel operatora Meta-BOM

[Pobierz panel HTML](https://raw.githubusercontent.com/DonkeyJJLove/meta-bom-ai/main/panel/Panel_Meta_BOM_SO101.html) i zapisz jako plik z rozszerzeniem `.html`. Otwórz zapisany plik w przeglądarce. Strona zawiera dane, ilustracje i skrypty. Po pobraniu działa offline.

Wybierz epizod 512 i budżet 500 ms. Przejdź do dowodu alarmu i sprawdź, jaki obiekt wskazuje mandat oraz jaki rozpoznano w klatce 120. Następnie wybierz epizod 538 i porównaj, czy alarm oraz późniejszy kontakt odnoszą się do tego samego podejścia. Zmiana budżetu przelicza liczbę dostępnych okien czasowych. Chwila wykrycia błędu pozostaje ustalona przez dane.

Zakładka rezerwacji przedstawia trzy przykłady pracy lokalnej makiety SQLite. Pokazuje odczyt zasobu, zapisaną decyzję oraz później potwierdzony skutek. Aby wygenerować nowy panel z odtworzenia i sprawdzić jego manifest, skorzystaj z [instrukcji monitora](../monitor/README.md). [Zakres i wynik sprawdzenia gotowego panelu](../monitor/odbior/publikacja.md)

## Agent zamawiający

[Otwórz zakładkę Zamówienia](https://donkeyjjlove.github.io/meta-bom-ai/panel/Panel_Meta_BOM_SO101.html#zamowienia). Wybierz scenariusz i naciśnij **Złóż zamówienie**. W poprawnej próbie w rejestrze pojawiają się dwie ryzy A4 za 70 zł. W scenariuszu podmiany plan pozostaje ten sam, ale do sklepu trafia identyfikator oferty A3. Odczyt jej SKU rozstrzyga rozbieżność przed zapisem. Rejestr pozostaje pusty.

Panel korzysta z lokalnej bazy IndexedDB. Ponowienie dotyczy tego samego mandatu. Zmiana scenariusza, nowa próba lub przeładowanie strony rozpoczyna osobny przebieg. Pomiędzy zakładkami panelu można przechodzić bez utraty bieżącej próby. **Pobierz ślad JSON** zapisuje mandat, propozycję, odczyt katalogu, powód decyzji i osobno odczytane pozycje zamówienia. Suma SHA-256 dotyczy zwartej reprezentacji JSON pola `evidence`. Profil eksportu przeglądarki to `meta-bom/browser-order-demo/1`. Pełny eksport agenta Python ma własny manifest i odniesienia do użytego kodu. [Wersja SQLite oraz instrukcja testu zgodności](../przyklady/agent-zamawiajacy/README.md).

| Próba z tym samym mandatem A4 | Decyzja sklepu | Pozycje zamówienia | Zapas A4 |
|---|---|---|---|
| Pierwszy poprawny zakup | ALLOW | jedna pozycja, 2 × A4, razem 70,00 zł | 8 → 6 |
| Ponowienie poprawnego zakupu | REPLAY | ta sama pozycja | 6 → 6 |
| Przekazanie oferty A3 zamiast A4 w osobnej próbie | DENY, wrong_resource | zero pozycji | 8 → 8 |
| Ponowienie podmiany | DENY, wrong_resource | zero pozycji | 8 → 8 |
