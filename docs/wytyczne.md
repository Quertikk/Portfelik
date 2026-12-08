# Lista kontrolna wytycznych prowadzącego

Sprawdzone punkt po punkcie 10.11.2026, zaktualizowane 08.12.2026 na podstawie repozytorium. Źródło listy: [specyfikacja.md](specyfikacja.md#6-dokumentacja-wymagana-przez-prowadzącego). Stan: **gotowe**, **do dokończenia** (z opisem, co zostało).

| Nr | Wymaganie | Gdzie | Stan |
|---|---|---|---|
| 1 | Koncepcja i cele | [koncepcja.md](koncepcja.md) | Gotowe |
| 2 | Specyfikacja F i NF | [specyfikacja.md](specyfikacja.md) | Gotowe |
| 3 | Harmonogram z wykresem Gantta | [harmonogram.md](harmonogram.md) | Gotowe; sprawdzić z zespołem zgodność dat i wykonawców ze stanem faktycznym |
| 4 | Opis zadań i pakietów zadań | [harmonogram.md](harmonogram.md) (WBS) | Gotowe |
| 5 | Struktura podziału prac | [harmonogram.md](harmonogram.md), sekcja „Zależności zadań”; backlogi sprintów i wykresy spalania w [scrum.md](scrum.md) | Gotowe |
| 6 | Macierz RAM | [harmonogram.md](harmonogram.md) | Gotowe |
| 7 | Schematy układów elektronicznych i mechanicznych | [koncepcja.md](koncepcja.md), sekcja 8 | Nie dotyczy (projekt wyłącznie programowy), wpis jest |
| 8 | Diagramy systemu i procesów (UML) | [uml.md](uml.md) | Gotowe |
| 9 | Działający system | Aplikacja na serwerze PythonAnywhere: https://bilib.pythonanywhere.com | Do dokończenia: wdrożyć ostatnią wersję, wykonać test dymny (rejestracja, dodanie wydatku, restart), ustawić `GEMINI_API_KEY` i zaliczyć test akceptacyjny F11 |
| 10 | Koncepcja tworzenia oprogramowania | [koncepcja.md](koncepcja.md), sekcja 7 | Gotowe |
| 11 | Napisane kody | Repozytorium GitHub, gałąź `main` | Gotowe: zmiany sprintów 1–3 scalone do `main` 08.12.2026 po przeglądzie, 262 testy automatyczne przechodzą |
| 12 | Scenariusze testowe | [testy.md](testy.md) | Gotowe; ręcznie do wykonania: TC-F11-08 (część na serwerze, lokalnie zaliczony), TC-F18-05, TC-NF3-01, TC-NF5-01 |
| 13 | Instrukcja użytkownika | [instrukcja-uzytkownika.md](instrukcja-uzytkownika.md) | Gotowe: tekst i 6 zrzutów ekranu w `docs/img/`; Daria może dopisać wynik testu użyteczności (TC-NF5-01) |
| 14 | Instrukcja administratora | [instrukcja-administratora.md](instrukcja-administratora.md) | Gotowe |
| 15 | Opis powykonawczy | [opis-techniczny.md](opis-techniczny.md) | Gotowe |
