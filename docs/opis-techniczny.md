# Opis techniczny

Stan z 09.12.2026 (sprint 3, po zamrożeniu funkcji). Instalacja i wdrożenie: [instrukcja-administratora.md](instrukcja-administratora.md). Architektura i model danych: [specyfikacja](specyfikacja.md#4-architektura), diagramy: [uml.md](uml.md).

## Pliki

| Plik | Zawartość |
|---|---|
| `app.py` | Aplikacja Flask: konfiguracja, trasy, zapytania do sum, walidacja formularza wydatku, filtry `zl` i `amount`, nagłówki bezpieczeństwa |
| `auth.py` | Blueprint: `/rejestracja`, `/logowanie`, `/wyloguj`, `/konto` (zmiana hasła, usunięcie konta); hasła przez `werkzeug.security` |
| `budget.py` | Logika bez Flaska i bazy, na groszach: `parse_amount`, `limit_state`, `saver_mode` (F10), `average` (F12), `due_soon` (F13), `settle` (F17), `month_done`, `achievements`, `PENALTIES` (F14, F15) |
| `receipts.py` | Odczyt paragonu (F11): `read_receipt(bajty, mime)`, funkcja `gemini`, rozpoznanie JPG/PNG po zawartości |
| `db.py` | Schemat jako lista `MIGRATIONS` (wersja w `PRAGMA user_version`), kategorie, dane demonstracyjne |
| `throttle.py` | Limit prób w oknie czasu, w pamięci procesu (logowanie, odczyt paragonu) |
| `wsgi.py` | Punkt wejścia na serwerze |
| `scripts/backup_db.py` | Kopia bazy z rotacją 14 kopii |
| `scripts/receipt_spike.py` | Próbka F11: porównanie odczytu modelu z arkuszem `prawda.csv` |
| `scripts/perf_check.py` | NF7: generuje 1000 wydatków w tymczasowej bazie i mierzy ładowanie portfela (limit 1 s) |
| `start.bat` | Uruchomienie lokalne na Windows: instalacja zależności, przeglądarka, `python app.py` |
| `templates/` | `base.html` (nagłówek, baner subskrypcji), `wallet.html`, `edit.html`, `subscriptions.html`, `login.html`, `register.html`, `join.html` (potwierdzenie dołączenia), `account.html` (konto) |
| `static/style.css` | Style; układ mobilny w `@media (max-width: 700px)` |
| `static/app.js` | Potwierdzenie usunięcia i zaznaczanie linku zaproszenia (atrybuty `data-confirm`, `data-select`) |
| `tests/` | Testy `pytest`; `conftest.py` daje tymczasową bazę i zalogowanego klienta |

## Trasy

| Trasa | Metoda | Funkcja |
|---|---|---|
| `/portfel/<id>` | GET | Widok miesiąca: sumy, kategorie ze średnią i limitami, rozliczenie, lista (parametr `m=RRRR-MM`; `amount`, `category_id`, `description`, `spent_on` wypełniają formularz) |
| `/portfel/<id>/dodaj` | POST | Dodanie wydatku, status wg progu |
| `/portfel/<id>/paragon` | POST | F11: zdjęcie w pamięci, odpowiedź modelu, przekierowanie z wypełnionym formularzem |
| `/portfel/<id>/eksport.csv` | GET | F18: wydatki miesiąca, średnik jako separator, UTF-8 z BOM |
| `/portfel/<id>/limity`, `/prog` | POST | Ustawienia właściciela (F10, F8) |
| `/portfel/<id>/zaproszenie`, `/dolacz/<kod>` | POST, GET/POST (GET pokazuje potwierdzenie, dołącza POST) | F7 |
| `/wydatek/<id>/edytuj`, `/usun`, `/zatwierdz`, `/odrzuc` | GET/POST | F19, F5, F8 |
| `/subskrypcje`, `/subskrypcje/<id>/usun` | GET/POST, POST | F13 |
| `/portfele/nowy` | POST | F7: nowy wspólny portfel, twórca jest właścicielem |
| `/rejestracja`, `/logowanie`, `/wyloguj` | GET/POST, GET/POST, POST | F6 (`auth.py`) |
| `/konto`, `/konto/haslo`, `/konto/usun` | GET, POST, POST | F20: zmiana hasła i usunięcie konta (`auth.py`) |
| `/portfel/<id>/opusc`, `/usun` | POST | F20: wyjście członka ze wspólnego portfela; usunięcie portfela przez właściciela |
| `/` | GET | Przekierowanie na pierwszy portfel użytkownika (osobisty) |

## Baza danych

SQLite, jeden plik `portfelik.db`. Schemat to lista `MIGRATIONS` w `db.py` stosowana według `PRAGMA user_version`; każda migracja działa w transakcji razem z podniesieniem wersji, a starych nie edytuje się. Kwoty są w groszach (`INTEGER`). Daty to teksty `RRRR-MM-DD`, a znaczniki czasu zaproszeń używają `datetime('now')` (UTC).

| Tabela | Kolumny | Uwagi |
|---|---|---|
| `users` | `id`, `name` (UNIQUE), `email` (unikalny indeks), `password_hash` | Hasło jako skrót `werkzeug.security` |
| `wallets` | `id`, `name`, `kind` (`personal`/`shared`), `owner_id`, `approval_threshold` | Próg w groszach, domyślnie 20000 |
| `wallet_members` | `wallet_id`, `user_id` (klucz złożony) | Podstawa uprawnień: `get_wallet` wpuszcza tylko członków |
| `categories` | `id`, `name` (UNIQUE), `icon` | 8 stałych kategorii z `db.CATEGORIES` |
| `expenses` | `wallet_id`, `user_id`, `category_id`, `amount` (>0), `description`, `comment`, `spent_on`, `status`, `decided_by`, `decided_at`, `created_at` | `status`: `pending`, `approved`, `rejected` |
| `category_limits` | `wallet_id`, `category_id`, `amount` | Limit miesięczny kategorii w portfelu |
| `invitations` | `wallet_id`, `code`, `expires_at` | Kod z `secrets.token_urlsafe`, ważny 7 dni; nowy link kasuje poprzednie |
| `subscriptions` | `user_id`, `name`, `amount`, `day_of_month` (1–31) | Prywatne dla użytkownika |
| `piggy_deposits` | `wallet_id`, `month` (`RRRR-MM`), `amount` (>0) | Klucz złożony: jedno przeniesienie na portfel i miesiąc; saldo skarbonki to suma. Osiągnięcia i kary nie mają tabeli, liczą się przy każdym otwarciu portfela |

Migracje: 1 schemat początkowy, 2 logowanie (e-mail, hasło), 3 zaproszenia, 4 zatwierdzanie, 5 limity, 6 komentarz, 7 subskrypcje, 8 skarbonka.

## Zmienne środowiskowe

| Zmienna | Znaczenie | Domyślnie |
|---|---|---|
| `SECRET_KEY` | Klucz sesji | lokalnie plik `secret_key.txt` |
| `GEMINI_API_KEY` | Klucz API modelu do odczytu paragonów (NF9); bez niego upload daje komunikat o braku konfiguracji | brak |
| `GEMINI_MODEL` | Model Gemini | `gemini-3.5-flash-lite` |
| `PORT` | Port trybu deweloperskiego | `5000` |

## Decyzje

- **Baza danych: SQLite zamiast PostgreSQL (13.11.2026, Valentyn).** Aplikacja służy małym grupom (para, współlokatorzy), zapisów jest mało, a odczyt miesiąca z 1000 wydatków trwa ok. 30 ms (NF7). SQLite to jeden plik bez osobnego serwera bazy, działa na darmowym koncie PythonAnywhere i łatwo zrobić kopię (`scripts/backup_db.py`). PostgreSQL na darmowym koncie nie jest dostępny, a lokalnie wymagałby instalacji u każdej osoby z zespołu. Zapytania są w standardowym SQL z parametrami, a schemat to lista migracji, więc przejście na PostgreSQL przy większym ruchu wymaga zmiany tylko `db.py`.
- **Serwer: PythonAnywhere, darmowe konto (13.11.2026, Filip).** Hosting dla Pythona i Flaska bez opłat, z HTTPS w cenie i konsolą w przeglądarce. Ograniczenia: ruch wychodzący tylko do domen z listy dozwolonych (sprawdzone dla API Gemini), aplikację trzeba przedłużać co 3 miesiące, jedno zadanie dzienne (wystarcza na kopię bazy). Adres: https://bilib.pythonanywhere.com
- **Zdjęcie paragonu (NF6):** `request.files[...].read()` do pamięci, bez `save`. Limit 5 MB to `MAX_CONTENT_LENGTH`; błąd 413 zamienia się w komunikat. Typ pliku wynika z pierwszych bajtów, nie z nazwy.
- **Model do paragonów (F11):** domyślny `gemini-3.5-flash-lite`. Wybrany 10.11.2026 z dokumentacji Google (strony modeli i cen) i zestawień limitów. Warunki: model stabilny (nie preview), darmowy plan, wejście obrazowe, nie wycofany. Limity darmowego planu, które sprawdzono: `gemini-3.8-flash` i `gemini-3.6-flash` mają 20 zapytań dziennie i 5 na minutę, a `gemini-3.5-flash-lite` i `gemini-3.1-flash-lite` 500 dziennie i 15 na minutę. Google nie publikuje tych liczb w dokumentacji (są w AI Studio, zakładka Rate limits, dla danego projektu), więc wartości z zestawień mogą się różnić. Poprzedni wybór `gemini-2.5-flash` jest wycofany dla nowych kluczy (HTTP 404, przekierowanie na `gemini-3.5-flash-lite` od 1.12.2026), a `gemini-3.8-flash` wyczerpał limit 20 zapytań podczas testu. Jakość odczytu potwierdza test akceptacyjny (8 z 10 kwot). Jeśli lite go nie zda, następny kandydat to `gemini-3.1-flash-lite`, a dopiero potem `gemini-3.6-flash` z limitem 20 dziennie.
- **Strefa czasu:** serwer działa w UTC, więc na Linuksie `app.py` ustawia `TZ=Europe/Warsaw`. „Dziś”, granice miesięcy i przypomnienia o subskrypcjach liczą się według czasu polskiego. Znaczniki zaproszeń w SQLite zostają w UTC.
- **Blokada bazy:** połączenie SQLite czeka na zapis innego procesu do 15 s (`timeout=15`) zamiast od razu zgłaszać `database is locked`.
- **Okno skarbonki (F14):** miesiąc można przenieść tylko wtedy, gdy jest zakończony, nie wcześniejszy niż pierwszy wydatek portfela i z ostatnich 12 miesięcy. To ogranicza napompowanie skarbonki wydatkiem z datą wstecz; skarbonka pozostaje zapisem w aplikacji.
- **Ponawianie odczytu (F11):** `receipts.gemini` robi najwyżej 2 próby po 20 s (HTTP 500, 502, 503, 504 i przekroczenie czasu), bo na darmowym koncie PythonAnywhere jedno żądanie zajmuje proces serwera na cały odczyt. Wcześniej 3 próby po 45 s mogły go zablokować na ponad 2 minuty.
- **Paragon nie zapisuje wydatku:** odpowiedź modelu trafia do parametrów adresu strony portfela, a formularz zapisuje zwykła trasa `/dodaj`, więc próg zatwierdzania i walidacja działają tak samo jak przy ręcznym wpisie.
- **Walidacja odpowiedzi modelu:** kwota przez `parse_amount`, data przez `date.fromisoformat`, kategoria musi istnieć w tabeli `categories`. Błędne pole jest pomijane, błędna kwota daje komunikat.
- **Średnia z 3 miesięcy (F12):** suma zatwierdzonych wydatków kategorii z 3 poprzednich miesięcy podzielona przez liczbę tych miesięcy, które zaczęły się nie wcześniej niż pierwszy wydatek portfela. Brak historii oznacza brak znacznika.
- **Subskrypcje (F13):** baner liczy `due_soon` przy każdym renderze strony (`context_processor`). Płatność przypada od dnia płatności minus 2 dni do samego dnia płatności.
- **Rozliczenie (F17):** reszta groszy z równego podziału obciąża osoby, które zapłaciły najwięcej, więc salda sumują się do zera.
- **CSV (F18):** separator `;` i przecinek dziesiętny, bo w ten sposób polski Excel otwiera plik od razu w kolumnach. Komórki zaczynające się od `=`, `+`, `-`, `@`, tabulatora lub CR dostają apostrof.

## Bezpieczeństwo

- **Hasła i sesje:** skrót hasła, minimum 8 znaków, ten sam komunikat dla złego e-maila i złego hasła, nowa sesja po zalogowaniu. Ciasteczko sesji ma `HttpOnly` i `SameSite=Lax`. `SECRET_KEY` pochodzi ze środowiska.
- **Ataki na logowanie:** po 10 nieudanych próbach na adres e-mail w 15 minut logowanie zwraca 429 (`throttle.py`, licznik w pamięci procesu, klucz `login:<e-mail>`, osobny od liczników odczytu paragonu). Skrót hasła liczy się także dla nieznanego e-maila, żeby czas odpowiedzi nie zdradzał istnienia konta. Hasło ma od 8 do 128 znaków. Ograniczenie znane: kto zna cudzy e-mail, może go zablokować na kilkanaście minut.
- **Sesja i zaproszenia:** ciasteczko sesji ma `Secure` (tryb deweloperski przez http je wyłącza). Nowy link zaproszenia unieważnia poprzednie; link może utworzyć każdy członek portfela, a samo otwarcie linku tylko pokazuje potwierdzenie (dołącza dopiero POST z tokenem CSRF).
- **Rejestracja i konto:** rejestracja ma limit 30 na godzinę łącznie (`throttle.py`, klucz `register`). Zmiana hasła i usunięcie konta wymagają obecnego hasła, a błędne próby liczą się do limitu logowania (klucz `pw:<id>`). Usunięcie konta jest zablokowane, gdy użytkownik jest właścicielem wspólnego portfela z innymi osobami.
- **Zatwierdzanie:** formularz decyzji wysyła kwotę widzianą przez osobę zatwierdzającą, a serwer odrzuca decyzję, gdy autor zmienił kwotę w międzyczasie. Zapis statusu działa tylko na wydatku nadal oczekującym.
- **Nagłówki:** `Content-Security-Policy` (skrypty tylko z własnej domeny, bez inline JS: potwierdzenia i zaznaczanie linku robi `static/app.js` z atrybutów `data-confirm`, `data-select`), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, `Strict-Transport-Security` (rok; przez http przeglądarki go ignorują), `Cache-Control: no-store` dla stron z danymi.
- **Koszt klucza API:** odczyt paragonu ma limit 20 na godzinę na użytkownika i 200 łącznie, bo rejestracja jest otwarta.
- **CSRF:** `CSRFProtect` obejmuje każdy formularz POST (`{{ csrf_token() }}`); token ważny tyle co sesja.
- **Uprawnienia (NF4):** każdy dostęp do portfela przechodzi przez `get_wallet`, a obcy portfel daje 404, jakby nie istniał. Zatwierdzanie sprawdza członkostwo i to, że decyduje ktoś inny niż autor. Edycja i usuwanie wydatku tylko dla autora. Próg i limity tylko dla właściciela portfela (403).
- **Dane wejściowe:** `parse_amount` odrzuca `0`, liczby ujemne, `inf`, `nan` i `1e999`. Przekierowanie po logowaniu (`next`) tylko w obrębie aplikacji (`safe_next` odrzuca też znaki sterujące). Zapytania SQL są parametryzowane, szablony Jinja2 escapują HTML.
- **Paragon:** typ pliku po pierwszych bajtach, limit 5 MB, zdjęcie tylko w pamięci, klucz API tylko ze środowiska (NF6, NF9).

## Testy i jakość

`pytest` (284 testy, ok. 35 s) uruchamia się lokalnie i w GitHub Actions. `tests/conftest.py` podmienia `db.DB_PATH` na bazę tymczasową, więc testy nie dotykają `portfelik.db`. Pokrycie linii mierzone narzędziem `coverage` (`pip install coverage`, poza `requirements.txt`; pomiar 09.12.2026): `budget.py`, `receipts.py` i `auth.py` 100%, `app.py` 98%, `db.py` 98%. Scenariusze opisuje [testy.md](testy.md).

## Wydajność (NF7)

Widok miesiąca wykonuje kilkanaście zapytań SQL i wypisuje wszystkie wydatki miesiąca bez stronicowania. `scripts/perf_check.py` (i test `tests/test_perf.py`) wstawia 1000 wydatków do bieżącego miesiąca wspólnego portfela, czyli najgorszy przypadek, i mierzy 10 pobrań strony. Wynik 10.11.2026: mediana 28 ms, maksimum 30 ms (limit 1000 ms). Pomiar nie obejmuje sieci i pobierania CSS.
