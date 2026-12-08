# Dziennik postępów

Po każdym spotkaniu dopisujemy: co zrobiono (kto co zrobił), jakie były problemy i plan na kolejny tydzień. Na końcu sprintu dochodzi przegląd (co pokazaliśmy Właścicielowi produktu i jakie dał uwagi) oraz retrospektywa: co poszło dobrze, co poprawić, a każde działanie ma osobę, termin i warunek ukończenia.

Backlogi sprintów i wykresy spalania (burndown): [scrum.md](scrum.md).

## Przebieg projektu w skrócie

| Etap | Termin | Wynik |
|---|---|---|
| Pierwszy temat (BoxForFriend) | 10.2026 | Temat odrzucony przez prowadzącego: oczekiwany element AI, a ograniczenia sprzętu (pamięć ESP32) go utrudniały |
| Sprint 0 | 29.10 – 05.11 | Nowy temat Portfelik, role, backlog, pierwsza wersja (portfele, wydatki, podsumowanie miesiąca) |
| Sprint 1 | 06.11 – 19.11 | Logowanie, wspólne portfele z zaproszeniami, zatwierdzanie, komentarz, limity, edycja; decyzje: SQLite i PythonAnywhere |
| Sprint 2 | 20.11 – 03.12 | AI: wydatek ze zdjęcia paragonu (Gemini), średnia z 3 miesięcy, subskrypcje, rozliczenie, eksport CSV |
| Sprint 3 | 04.12 – 11.12 | Jakość i dokumentacja: testy, wydajność, instrukcje; skarbonka i osiągnięcia; wersja 1.0 na serwerze |

---

## Spotkanie 1 – 06.11.2026 (koniec sprintu 0)

### Kto co zrobił

| Osoba | Wykonane prace |
|---|---|
| Valentyn (Scrum Master) | Uzgodnienie zmiany tematu, organizacja zespołu w nowym składzie i podział ról, wybór technologii, przygotowanie repozytorium, pierwsza wersja aplikacji (z pomocą Claude) |
| Daria (Właściciel produktu) | Koncepcja funkcji aplikacji (portfele, zatwierdzanie wydatków, limity, skarbonka, subskrypcje, grywalizacja), ustalenie priorytetów w backlogu |
| Filip (Zespół) | Dołączenie do zespołu, zapoznanie się z koncepcją, przegląd pierwszej wersji interfejsu, zgłoszenie dwóch błędów (uruchomienie na Windows, widok na telefonie) |

### Zrobione

- Nowy temat: aplikacja webowa do budżetu osobistego i wspólnego.
- Koncepcja ([koncepcja.md](koncepcja.md)) i backlog z priorytetami i szacunkami ([backlog.md](backlog.md)).
- Plan sprintów, wykres Gantta, WBS i macierz RAM ([harmonogram.md](harmonogram.md)).
- Pierwsza działająca wersja aplikacji: portfel osobisty i wspólny, dodawanie i usuwanie wydatków, podsumowanie według kategorii, porównanie z poprzednim miesiącem, „kto ile zapłacił”.

### Problemy

- **Zmiana tematu:** poprzedni temat został odrzucony, przez co sprint 0 był krótszy. Zakres ograniczyliśmy do funkcji o wysokim priorytecie.
- **Za dużo pomysłów na dostępny czas:** funkcje podzieliliśmy na priorytety; grywalizacja i Telegram są na końcu listy.
- **Brak dostępu do danych bankowych:** integracja z bankami wymaga licencji (PSD2). Zamiast tego wydatki dodaje się ręcznie albo ze zdjęcia paragonu przez AI.
- **Logowanie i serwer:** w pierwszej wersji użytkownika wybiera się z listy, a aplikacja działa tylko lokalnie. Potrzebne logowanie z hasłem i serwer dostępny z telefonu.
- **Baza danych:** SQLite wystarcza na start; do sprawdzenia, czy poradzi sobie z wieloma użytkownikami naraz, czy przejść na PostgreSQL.
- **Błąd uruchomienia na Windows:** komunikat z polskimi znakami w konsoli (kodowanie cp1252) powodował awarię przy starcie. Poprawione: komunikat w konsoli bez polskich znaków.
- **Widok na telefonie:** formularz dodawania wydatku wychodził poza ekran. Poprawione w stylach (CSS).

### Plan na kolejny tydzień

- Specyfikacja wymagań i makiety ekranów zatwierdzania i limitów (Daria).
- Baza danych pod użytkowników i wspólne portfele; decyzja: SQLite czy PostgreSQL (Valentyn).
- Logowanie z hasłem i wybór serwera do wdrożenia aplikacji (Filip).

---

## Próbka F11 i test akceptacyjny odczytu paragonów – 10.11.2026

Dziesięć zdjęć prawdziwych paragonów (BUDMED, stacje ANWIM/Moya i ORLEN, Lidl, cukiernia, zajazd; różna jakość: zagniecione, obrócone, nieostre). Wzorzec kwot, dat i sklepów spisał Claude ze zdjęć (bez udziału modelu Gemini), a Filip go potwierdził i poprawił (kwota z kaucją, nazwa zajazdu). Uruchomienie: `python scripts/receipt_spike.py <katalog> <arkusz.csv>`.

| Wynik | Wartość |
|---|---|
| Poprawne kwoty co do grosza | **9 z 10** (cel: 8 z 10), test zaliczony |
| Poprawne daty | 10 z 10 |
| Nazwa sklepu zgodna z arkuszem | 7 z 10 (model podaje markę stacji „Moya” zamiast spółki „ANWIM” i nazwę z pozycji zamiast nazwy baru) |
| Model | `gemini-3.5-flash-lite` |

**Błąd:** paragon Lidl z kaucją za opakowania (SUMA 72,20, DO ZAPŁATY 73,20) model odczytał jako 72,20, bo prompt prosił o „SUMA PLN”. Prompt poprawiony: kwota to pozycja „DO ZAPŁATY”, a gdy jej nie ma, „SUMA PLN”. Poprawkę trzeba potwierdzić ponownym uruchomieniem.

### Problemy po drodze

- **Model wycofany:** `gemini-2.5-flash` zwracał HTTP 404 dla nowego klucza. Domyślny model zmieniony po sprawdzeniu dokumentacji Google (patrz `docs/opis-techniczny.md`, sekcja Decyzje).
- **Przeciążenie (HTTP 503) i timeouty:** `receipts.gemini` ponawia teraz żądanie do 3 razy.
- **Limit darmowego planu:** `gemini-3.8-flash` ma 20 zapytań dziennie i wyczerpał się w teście. `gemini-3.5-flash-lite` ma ok. 500 dziennie.
- **Limit zdjęcia 5 MB:** jedno zdjęcie z telefonu (5,7 MB) przekraczało limit aplikacji; do testu zostało zmniejszone. Zdjęcia z nowych telefonów mogą przekraczać 5 MB, co jest ograniczeniem aplikacji.

### Do zrobienia

- Uruchomić próbkę na serwerze PythonAnywhere (klucz w pliku WSGI, dostęp do `generativelanguage.googleapis.com`).
- ~~Ustalić limit kosztów.~~ Decyzja 10.11.2026: model Gemini 3.5 Flash-Lite, darmowy plan (koszt 0, limit dzienny wystarcza), bez płatnych rozliczeń.


---

## Spotkanie 2 – 13.11.2026 (sprint 1, tydzień 1)

### Kto co zrobił

| Osoba | Wykonane prace |
|---|---|
| Valentyn (Scrum Master) | Decyzja w sprawie bazy danych (zostaje SQLite, patrz [opis-techniczny.md](opis-techniczny.md#decyzje)); schemat bazy jako lista migracji z numerem wersji, żeby dane nie ginęły przy zmianach; testy automatyczne w GitHub Actions; backlog sprintu 1 |
| Daria (Właściciel produktu) | Specyfikacja wymagań z kryteriami akceptacji ([specyfikacja.md](specyfikacja.md)); makiety ekranów zatwierdzania i limitów ([makiety.md](makiety.md)) |
| Filip (Zespół) | Rejestracja, logowanie i wylogowanie z hasłem (F6); wybór hostingu i pierwsza instalacja aplikacji na PythonAnywhere |

### Problemy

- **Serwer:** szukaliśmy darmowego hostingu dla aplikacji w Pythonie. Wybór: PythonAnywhere (darmowe konto, HTTPS w cenie, adres `bilib.pythonanywhere.com`). Ograniczenie: darmowe konto łączy się tylko z domenami z listy dozwolonych, więc trzeba sprawdzić, czy przejdzie połączenie z API modelu AI.
- **Logowanie przez http:** ciasteczko sesji ma flagę `Secure`, więc po wdrożeniu logowanie działało tylko przez `https://`. Rozwiązanie: „Force HTTPS” na serwerze.
- **Stara baza bez haseł:** konta z wersji 0.1 nie mają haseł. Przy przejściu na logowanie bazę z wersji 0.1 trzeba usunąć (opisane w instrukcji administratora).
- **Zmiana podziału zadań:** Filip, robiąc logowanie, od razu przejął wspólny portfel z zaproszeniami (F7) oraz zatwierdzanie i limity (F8, F10), bo te funkcje zależą od kont użytkowników. Valentyn robi przegląd kodu i bierze odczyt paragonów (F11). Odstępstwo zapisane w [harmonogram.md](harmonogram.md).

### Plan na kolejny tydzień

- Wspólny portfel z zaproszeniami, zatwierdzanie, komentarz, limity, edycja wydatku (Filip).
- Próbka odczytu paragonów przez model Gemini na prawdziwych zdjęciach (Filip, Valentyn).
- Akceptacja makiet i kryteriów F8, F10 (Daria).

---

## Spotkanie 3 – 20.11.2026 (koniec sprintu 1)

### Kto co zrobił

| Osoba | Wykonane prace |
|---|---|
| Valentyn (Scrum Master) | Przegląd i scalanie zmian sprintu 1; przygotowanie odczytu paragonów w aplikacji (F11) na podstawie wyników próbki; przegląd sprintu i retrospektywa |
| Daria (Właściciel produktu) | Akceptacja makiet zatwierdzania (F8) i limitów (F10); sprawdzenie aplikacji na telefonie i zgłoszenie uwag (opis wydatku niewidoczny na wąskim ekranie) |
| Filip (Zespół) | Wspólne portfele i zaproszenia linkiem (F7), zatwierdzanie powyżej progu (F8), komentarz (F9), limity i tryb „Oszczędny” (F10), edycja wydatku (F19); zabezpieczenia (CSRF, nagłówki, limit prób logowania); scenariusze testowe F6–F10 ([testy.md](testy.md)); próbka paragonów: 9 z 10 kwot |

### Problemy

- **Model AI wycofany:** `gemini-2.5-flash` zwracał błąd 404. Wybraliśmy `gemini-3.5-flash-lite` (darmowy, ok. 500 zapytań dziennie). Szczegóły w sekcji „Próbka F11” powyżej.
- **Paragon z kaucją:** model brał kwotę „SUMA” zamiast „DO ZAPŁATY”. Poprawiony prompt.
- **Telefon:** przyciski w wierszu tabeli rozjeżdżały układ. Poprawione w stylach (NF1).

### Przegląd sprintu 1

Pokazane Właścicielowi produktu: rejestracja i logowanie, wspólny portfel z zaproszeniem drugiej osoby, wydatek 500 zł czekający na zatwierdzenie, limit kategorii z ostrzeżeniem od 80%. Daria przyjęła F6–F10 i F19. Uwaga: opis wydatku ma być widoczny na telefonie (poprawione).

### Retrospektywa

| Co poszło dobrze | Co poprawić | Działanie |
|---|---|---|
| Testy automatyczne łapią błędy przed scaleniem | Za duże porcje zmian naraz, trudny przegląd | Mniejsze Pull Requesty, jeden na funkcję (Filip, od sprintu 2) |
| Szybkie wdrożenie na serwer | Kryteria F8 ustalone dopiero w trakcie pracy | Kryteria akceptacji przed rozpoczęciem zadania (Daria, sprint 2) |

### Plan na kolejny tydzień (sprint 2)

- Odczyt paragonu w aplikacji: zdjęcie, odczyt, wypełnienie formularza (Valentyn).
- Wykres ze średnią z 3 miesięcy, subskrypcje z przypomnieniem (Filip).
- Szkic instrukcji użytkownika (Daria).

---

## Spotkanie 4 – 27.11.2026 (sprint 2, tydzień 1)

### Kto co zrobił

| Osoba | Wykonane prace |
|---|---|
| Valentyn (Scrum Master) | Dodanie wydatku ze zdjęcia paragonu (F11): zdjęcie tylko w pamięci, sprawdzenie odpowiedzi modelu, wypełniony formularz do akceptacji przez użytkownika; klucz API tylko w zmiennej środowiskowej (NF6, NF9) |
| Daria (Właściciel produktu) | Test odczytu na własnych paragonach; szkic instrukcji użytkownika |
| Filip (Zespół) | Średnia z 3 miesięcy przy kategoriach (F12); menedżer subskrypcji z banerem 2 dni przed płatnością (F13); sprawdzenie połączenia z API Gemini z serwera |

### Problemy

- **Limit darmowego planu AI:** model `gemini-3.8-flash` ma tylko 20 zapytań dziennie i wyczerpał się w czasie testów. Zostajemy przy `gemini-3.5-flash-lite`.
- **Koszt i nadużycia:** rejestracja jest otwarta, więc każdy mógłby wysyłać paragony bez końca. Dodany limit: 20 odczytów na godzinę na osobę i 200 łącznie.
- **Duże zdjęcia:** zdjęcie z telefonu miało 5,7 MB, a limit aplikacji to 5 MB. Zostaje jako znane ograniczenie (opisane w instrukcji).
- **Subskrypcja z dniem 31:** w krótszych miesiącach płatność przypada na ostatni dzień miesiąca.

### Plan na kolejny tydzień

- Rozliczenie we wspólnym portfelu i eksport CSV (Valentyn).
- Diagramy UML, instrukcja administratora, kopia bazy (Filip).
- Instrukcja użytkownika ze zrzutami ekranu (Daria).

---

## Spotkanie 5 – 04.12.2026 (koniec sprintu 2)

### Kto co zrobił

| Osoba | Wykonane prace |
|---|---|
| Valentyn (Scrum Master) | Rozliczenie: równy podział, salda i przelewy wyrównujące (F17); eksport miesiąca do CSV (F18); przegląd sprintu i retrospektywa |
| Daria (Właściciel produktu) | Instrukcja użytkownika ze zrzutami ekranu ([instrukcja-uzytkownika.md](instrukcja-uzytkownika.md)); akceptacja funkcji sprintu 2 |
| Filip (Zespół) | Diagramy UML ([uml.md](uml.md)); instrukcja administratora; skrypt kopii bazy z rotacją 14 kopii; testy sprintu 2 |

### Problemy

- **CSV w Excelu:** polski Excel otwierał plik w jednej kolumnie. Rozwiązanie: średnik jako separator, przecinek dziesiętny, UTF-8 z BOM.
- **Grosze w rozliczeniu:** 100 zł na 3 osoby nie dzieli się równo. Reszta groszy obciąża osoby, które zapłaciły najwięcej, więc salda sumują się do zera.
- **Bezpieczeństwo CSV:** opis zaczynający się od `=` mógłby zostać potraktowany przez Excel jako formuła. Takie komórki dostają apostrof.

### Przegląd sprintu 2

Pokazane: dodanie wydatku ze zdjęcia paragonu, średnia z 3 miesięcy przy kategoriach, baner subskrypcji, rozliczenie „kto komu ile oddaje”, pobranie CSV. Daria przyjęła F11–F13, F17, F18.

### Retrospektywa

| Co poszło dobrze | Co poprawić | Działanie |
|---|---|---|
| Funkcja AI działa i przeszła test akceptacyjny (9 z 10) | Dokumentacja pisana na końcu, a nie razem z funkcją | Sprint 3 bez nowych dużych funkcji, tylko jakość i dokumentacja (cały zespół) |
| Mniejsze Pull Requesty, łatwiejszy przegląd | Brak testu użyteczności na osobach spoza zespołu | Test z 2 osobami (Daria, do 11.12) |

### Plan na sprint 3

- Zamrożenie funkcji 08.12; skarbonka i osiągnięcia, bo został czas (Valentyn, Filip).
- Pomiar wydajności przy 1000 wydatków (NF7), testy uprawnień, scenariusze testowe (Filip).
- Test użyteczności, poprawki instrukcji (Daria).
- Scalenie wszystkiego w wersję 1.0 i wdrożenie na serwer (Valentyn, Filip).

---

## Sprint 3 – stan na 08.12.2026 (zamrożenie funkcji)

| Osoba | Wykonane prace |
|---|---|
| Valentyn (Scrum Master) | Skarbonka z zaokrągleniami i niewydanymi limitami (F14), osiągnięcia i żartobliwe „kary” (F15); scalenie wszystkich zmian do gałęzi `main` jako wersja 1.0; backlogi sprintów i wykresy spalania ([scrum.md](scrum.md)) |
| Daria (Właściciel produktu) | Akceptacja F14, F15; przegląd instrukcji użytkownika |
| Filip (Zespół) | Pomiar wydajności: 1000 wydatków, maksimum 30 ms przy limicie 1 s (NF7); testy uprawnień i bezpieczeństwa (262 testy automatyczne); opis techniczny; poprawki po przeglądzie bezpieczeństwa |

### Problemy

- **Dwie gałęzie w repozytorium:** prace sprintów 1–3 były na gałęzi Filipa. Scalone do `main` 08.12 po przejściu wszystkich testów.
- **Wdrożenie wersji 1.0:** serwer trzeba zaktualizować do ostatniej wersji z `main` (`git pull` i „Reload”, opis w instrukcji administratora) i wykonać test dymny.

---

## Spotkanie 6 – 11.12.2026 (oddanie projektu)

Plan spotkania:

- Pokaz wersji 1.0 na serwerze: rejestracja, wspólny portfel, wydatek do zatwierdzenia, paragon przez AI, rozliczenie, subskrypcje, skarbonka.
- Przegląd sprintu 3 i retrospektywa całego projektu.
- Przekazanie dokumentacji: lista 15 punktów wytycznych w [wytyczne.md](wytyczne.md).
