# Scrum w projekcie

Pracujemy według modyfikacji Scrum przyjętej na zajęciach: sprinty dwutygodniowe, a co tydzień spotkanie z prowadzącym (co zrobione, jakie problemy, co dalej). Backlog produktu: [backlog.md](backlog.md). Dziennik spotkań, przeglądy i retrospektywy: [postepy.md](postepy.md).

## Role

| Rola | Osoba | Zadania |
|---|---|---|
| Scrum Master (Lider) | Valentyn | Organizuje pracę i spotkania, usuwa przeszkody, kontakt z prowadzącym, pilnuje backlogu sprintu i wykresu spalania |
| Właściciel produktu | Daria | Ustala wymagania i priorytety w backlogu produktu, akceptuje wykonane funkcje na przeglądzie sprintu |
| Zespół | Valentyn, Daria, Filip | Wykonuje zadania sprintu: kod, testy, dokumentacja |

## Wydarzenia

| Wydarzenie | Kiedy | Wynik |
|---|---|---|
| Planowanie sprintu | Pierwszy dzień sprintu | Backlog sprintu: zadania z backlogu produktu, osoby, szacunki w dniach |
| Spotkanie tygodniowe | Co tydzień z prowadzącym | Wpis w [postepy.md](postepy.md) |
| Przegląd sprintu | Ostatnie spotkanie sprintu | Pokaz funkcji Właścicielowi produktu, akceptacja lub uwagi |
| Retrospektywa | Po przeglądzie | Co poszło dobrze, co poprawić, działania z osobą i terminem |

Szacunki podajemy w dniach pracy jednej osoby. Wykres spalania pokazuje, ile dni pracy z backlogu sprintu zostało na koniec każdego dnia. Linia przerywana to tempo idealne.

---

## Sprint 1 (06.11 – 19.11.2026)

**Cel:** konta z hasłem i wspólne portfele, w których większe wydatki wymagają zatwierdzenia.

| Zadanie | Wymaganie | Osoba | Szacunek (dni) | Status |
|---|---|---|---|---|
| Specyfikacja wymagań z kryteriami akceptacji | 1.3 | Daria | 2 | Zrobione |
| Makiety zatwierdzania i limitów | 1.4 | Daria | 1 | Zrobione |
| Baza: migracje i schemat pod konta i portfele | 3.2 | Valentyn | 1,5 | Zrobione |
| Rejestracja i logowanie z hasłem | F6, NF4 | Filip | 1,5 | Zrobione |
| Hosting PythonAnywhere, pierwsze wdrożenie | 3.3 | Filip | 1 | Zrobione |
| Wspólny portfel i zaproszenia linkiem | F7 | Filip | 1,5 | Zrobione |
| Zatwierdzanie wydatków powyżej progu | F8 | Filip | 2 | Zrobione |
| Komentarz do wydatku | F9 | Filip | 0,5 | Zrobione |
| Limity kategorii i tryb „Oszczędny” | F10 | Filip | 1,5 | Zrobione |
| Edycja własnego wydatku | F19 | Filip | 1 | Zrobione |
| **Razem** | | | **13,5** | |

![Wykres spalania, sprint 1](img/burndown-sprint1.png)

Płaski odcinek 09.11–11.11: przerwa na próbkę odczytu paragonów i ustalanie kryteriów F8 z Właścicielem produktu.

---

## Sprint 2 (20.11 – 03.12.2026)

**Cel:** AI w aplikacji (wydatek ze zdjęcia paragonu) i analiza wydatków.

| Zadanie | Wymaganie | Osoba | Szacunek (dni) | Status |
|---|---|---|---|---|
| Wydatek ze zdjęcia paragonu (Gemini) | F11, NF6, NF9 | Valentyn | 3 | Zrobione |
| Wykres i średnia z 3 miesięcy | F12 | Filip | 1 | Zrobione |
| Subskrypcje z przypomnieniem | F13 | Filip | 1,5 | Zrobione |
| Rozliczenie we wspólnym portfelu | F17 | Valentyn | 1 | Zrobione |
| Eksport miesiąca do CSV | F18 | Valentyn | 0,5 | Zrobione |
| Diagramy UML | 5.1 | Filip | 2 | Zrobione |
| Instrukcja administratora, kopia bazy | 5.3, NF11 | Filip | 2,5 | Zrobione |
| Instrukcja użytkownika ze zrzutami ekranu | 5.2 | Daria | 2 | Zrobione |
| **Razem** | | | **13,5** | |

![Wykres spalania, sprint 2](img/burndown-sprint2.png)

Płaski odcinek 22.11–24.11: wyczerpany dzienny limit darmowego modelu AI w czasie testów, zmiana modelu na `gemini-3.5-flash-lite`.

---

## Sprint 3 (04.12 – 11.12.2026)

**Cel:** wersja 1.0: jakość, wydajność, dokumentacja końcowa; skarbonka i osiągnięcia przy wolnym czasie.

| Zadanie | Wymaganie | Osoba | Szacunek (dni) | Status |
|---|---|---|---|---|
| Skarbonka | F14 | Valentyn | 1 | Zrobione |
| Osiągnięcia i „kary” | F15 | Valentyn | 1,5 | Zrobione |
| Pomiar wydajności przy 1000 wydatków | NF7 | Filip | 0,5 | Zrobione |
| Testy uprawnień i bezpieczeństwa | NF4, NF8 | Filip | 1 | Zrobione |
| Opis techniczny | 5.3 | Filip | 1 | W toku |
| Test użyteczności na 2 osobach | NF5 | Daria | 0,5 | Do zrobienia |
| Scalenie do `main`, wdrożenie wersji 1.0, test dymny | 3.3 | Valentyn, Filip | 1 | W toku |
| Prezentacja i próba generalna | 5.4 | Valentyn | 1 | Do zrobienia |
| Backlogi sprintów i wykresy spalania | 2.2 | Valentyn | 0,5 | Zrobione |
| **Razem** | | | **8** | |

![Wykres spalania, sprint 3](img/burndown-sprint3.png)

Stan na 08.12.2026 (zamrożenie funkcji): zostało 3,5 dnia pracy.
