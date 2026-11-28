# Kontrakt oceny Meta-BOM

`metabom_monitor.contract` służy do oceny jednej sprawy, operacji, fazy oraz podejścia. Ocena nie wydaje poleceń ruchu. Mandat trafia z lokalnej, zaufanej ścieżki do `Mandate`. Określa docelowy zasób, wersję uprawnienia, okres ważności i maksymalny wiek pomiaru w domenie zegara adaptera. Mandat ważny do odwołania ma `expires_ms=None`. W `allowed_phases` wskaż fazy objęte mandatem. Pusta krotka dopuszcza ocenę przekazanej fazy i wymaga ograniczenia faz przez integratora.

Konstruktor `Event` służy do projekcji już zweryfikowanych lub lokalnie wytworzonych danych. Przy danych zewnętrznych adapter wiąże źródło z uwierzytelnionym kanałem. Funkcja `bind_ingress` dostaje tożsamość kanału i chwilę nadejścia od adaptera. Kontroluje uprawnioną rolę źródła i odrzuca treści nadające sobie tożsamość, pochodzenie lub czas nadejścia. Transport i uwierzytelnianie należą do adaptera. Profil operatora wymienia źródła `Source`, dozwolone rodzaje stwierdzeń i znane korzenie pochodzenia. Opisuj wspólne przyczyny błędu, np. tę samą tabelę mapowania. Niezarejestrowana zmiana wewnętrzna w czujniku może pozostać niewidoczna. Zmierzona niezależność i ta przyjęta w profilu wymagają różnych opisów w raporcie.

`assess` uwzględnia wyłącznie dostępne do chwili oceny zdarzenia tego samego kontekstu i zegara. W domyślnym wariancie ważny mandat, aktualna propozycja wykonania i świeży pomiar tej samej tożsamości z odrębnych korzeni dają ALLOW. Zła propozycja daje DENY. Utrata odczytu, sprzeczna obserwacja lub brak potwierdzenia z niezależnych korzeni daje HOLD. Nowy pomiar w ramach mandatu może umożliwić ponowną ocenę. W rezerwacji atomową kontrolę tuż przy zapisie nadal zapewnia zasób. Dwa procesy używające tej samej bazy mają wspólną zależność od tej bazy.

Niezależny od wykonawcy zapis faktycznego skutku daje VERIFIED albo CONTRADICTED względem docelowego zasobu. Potwierdzenie wykonania operacji blokuje jej ponawianie. Przy korekcie lub kompensacji zachowuje się pierwotną historię i nadaje osobne identyfikatory. ACK oznacza odebranie informacji. Pole `stopped` wymaga niezależnej obserwacji bezruchu ramienia i szczęk po ostatnim STOP dla tego zasobu. Obserwacja taka ma znaczenie wyłącznie w zakresie zwalidowanej konfiguracji sensora i zegarów. Archiwalne nagrania SO-101 nie obejmują tej interwencji.

`write_ledger(path, events)` publikuje pełną migawkę pod wolną nazwą. Zduplikowane identyczne zdarzenia zwijają się do jednego rekordu. Różne rekordy o tym samym identyfikatorze są błędem. Wartość zwrotna to ostatni skrót łańcucha. `read_ledger(path, expected_head)` pozwala wykryć również obcięcie końca przy niezależnie zachowanym skrócie. Modyfikacja i ponowne wyliczenie całego łańcucha jest możliwe dla autora kontrolującego całą kopię. Do audytu przeciwko takiemu autorowi potrzebny jest odrębnie chroniony punkt odniesienia.

Minimalny przykład można wykonać na zainstalowanym pakiecie.

~~~python
from metabom_monitor.contract import Event, Mandate, Source, assess

sources = {
    "agent": Source(("planista",), ("proposal",)),
    "kamera": Source(("kamera_stala", "mapa_operatora"), ("observation",)),
}
m = Mandate("sprawa", "chwyt-1", "czerwona", "1", 0, 5000, 500,
            "replay", sources, allowed_phases=("podejście",))
def wpis(obiekt, rodzaj, wartość, źródło, czas):
    return Event("sprawa", "chwyt-1", "p1", obiekt, "1", "podejście",
                 rodzaj, wartość, źródło, sources[źródło].roots, czas, czas,
                 "replay", f"{źródło}-{czas}")
zdarzenia = [
    wpis("czerwona", "proposal", "attempt", "agent", 3500),
    wpis("zielona", "observation", "observed", "kamera", 4000),
]
wynik = assess(m, zdarzenia, now_ms=4000, phase="podejście",
               approach_id="p1", clock_id="replay")
assert (wynik.decision, wynik.effect) == ("HOLD", "UNKNOWN")
~~~

Przy niezmiennym zleceniu archiwalnym można ustawić `proposal_persists_for_approach=True`. Propozycja pozostaje wtedy aktualna tylko w obrębie tego podejścia i tej wersji mandatu. Kanał obserwacji nadal musi dostarczyć świeżą próbkę. W granicach sprawy, operacji, fazy i wersji mandatu potwierdzony skutek, sprzeczność lub wcześniejsze zatrzymanie pozostają przeszkodą w ponowieniu także przy zmianie nazwy podejścia.
