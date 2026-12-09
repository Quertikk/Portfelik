# Omówienie techniczne: logowanie, serwer, testy

Krótkie omówienie części technicznej Portfelika do prezentacji. Szczegóły: [opis-techniczny.md](opis-techniczny.md), [instrukcja-administratora.md](instrukcja-administratora.md), [testy.md](testy.md).

## Model AI

Odczyt paragonu działa na modelu **`gemini-3.5-flash-lite`** (Google Gemini). Jest on domyślny w `receipts.py`, a zmienna środowiskowa `GEMINI_MODEL` może go zmienić.

- Poprzedni model `gemini-2.5-flash` Google wycofał (HTTP 404 dla nowych kluczy).
- `gemini-3.8-flash` ma limit 20 zapytań dziennie i wyczerpał się podczas testu.
- Test akceptacyjny na 10 prawdziwych paragonach: 9 z 10 kwot poprawnych (cel: 8 z 10), 10 z 10 dat.

### Jak działa odczyt

- Wywołanie REST `generateContent` przez `urllib`, bez dodatkowej biblioteki. Klucz API idzie w nagłówku `x-goog-api-key`, nie w adresie.
- Odpowiedź ma wymuszony schemat JSON (`responseSchema`, `temperature: 0`). Kwota przechodzi przez `parse_amount`, data przez `date.fromisoformat`, a kategoria musi istnieć w bazie.
- Zdjęcie (JPG lub PNG, do 5 MB, rozpoznawane po zawartości) jest tylko w pamięci i nie trafia na dysk (NF6).
- Odczyt nic nie zapisuje: wypełnia formularz, który użytkownik poprawia i zatwierdza.
- Do 2 prób po 20 s (ponawiane są błędy 5xx i przekroczenie czasu). Limit: 20 odczytów na godzinę na użytkownika i 200 łącznie.

## Logowanie i bezpieczeństwo

Kod: `auth.py`, `app.py`, `throttle.py`.

- **Konta.** Nazwa, e-mail i hasło (8–128 znaków). Hasło jest zapisane jako skrót `werkzeug.security` (w Werkzeug 3 domyślnie scrypt), nigdy jawnie.
- **Sesja.** Podpisane ciasteczko Flaska (`SECRET_KEY`) z flagami `HttpOnly`, `SameSite=Lax` i `Secure`. Po zalogowaniu i po zmianie hasła powstaje nowa sesja.
- **Dostęp.** Każda strona poza logowaniem, rejestracją i plikami statycznymi wymaga zalogowania. Przekierowanie po logowaniu (`next`) przechodzi przez `safe_next`, więc nie da się wyprowadzić użytkownika na obcą stronę.
- **Ataki na logowanie.**
  - Ten sam komunikat dla złego e-maila i złego hasła.
  - Skrót hasła liczy się także dla nieznanego e-maila, więc czas odpowiedzi nie zdradza istnienia konta.
  - Limit 10 nieudanych prób na e-mail w 15 minut (odpowiedź 429).
  - Limit rejestracji: 30 na godzinę łącznie.
- **CSRF.** Flask-WTF obejmuje każdy formularz POST.
- **Uprawnienia (NF4).** Cudzy portfel daje 404, jakby nie istniał. Akcje właściciela (limity, próg, usunięcie portfela) dają innym członkom 403.
- **Pozostałe zabezpieczenia.** Nagłówki CSP, `X-Frame-Options`, `nosniff`, `Referrer-Policy`, HSTS i `Cache-Control: no-store`. Zapytania SQL są parametryzowane, szablony escapują HTML, a eksport CSV chroni przed formułami.
- **Konto.** Zmiana hasła i usunięcie konta wymagają podania obecnego hasła.

## Serwer (PythonAnywhere)

Adres: `https://bilib.pythonanywhere.com`.

- **Uruchomienie.** Flask przez WSGI (`wsgi.py` importuje `app`). `SECRET_KEY` i `GEMINI_API_KEY` leżą w pliku WSGI poza repozytorium. W zakładce Web jest włączony „Force HTTPS”.
- **Baza.** Jeden plik SQLite `portfelik.db`. Migracje (`MIGRATIONS` i `PRAGMA user_version`) stosują się same przy starcie aplikacji. Konta demonstracyjne istnieją tylko lokalnie. Połączenie czeka na zapis innego procesu do 15 s.
- **Czas.** Na Linuksie aplikacja ustawia strefę `Europe/Warsaw`.
- **Kopia i przywracanie.** `scripts/backup_db.py` robi spójną kopię przez API SQLite (14 najnowszych kopii), uruchamianą jako zadanie dzienne. Przywracanie: „Disable”, skopiowanie pliku kopii, „Enable” i „Reload”. Oba kroki sprawdzono ręcznie 10.11.2026.
- **Aktualizacja.** Kopia bazy, `git pull`, `pip install -r requirements.txt`, „Reload” i test dymny (logowanie, dodanie wydatku, restart).
- **Ograniczenia darmowego konta.** Ruch wychodzący tylko do dozwolonych domen (Gemini przechodzi). Aplikację trzeba przedłużać co 3 miesiące. Jest jedno zadanie dzienne. Przy większym ruchu SQLite trzeba zamienić na PostgreSQL.

## Testy

- **Zestaw.** `pytest`, 284 testy (1 pomijany na Windowsie), ok. 35 s. `conftest.py` podmienia bazę na tymczasową, więc `portfelik.db` nie jest dotykany.
- **Bez sieci.** Model Gemini jest atrapą, żadne zdjęcie nie wychodzi do internetu.
- **CSRF.** Testy bezpieczeństwa włączają CSRF, pozostałe go wyłączają.
- **Pokrycie linii** (`coverage`, pomiar 09.12.2026): `auth.py`, `budget.py` i `receipts.py` po 100%, `app.py` i `db.py` po 98%.
- **Wydajność (NF7).** 1000 wydatków w portfelu, mediana ok. 28 ms przy limicie 1 s (`scripts/perf_check.py` i `tests/test_perf.py`).
- **CI.** GitHub Actions uruchamia `pytest` przy każdym Pull Requeście i pushu na `main` (Python 3.12).
- **Scenariusze.** `docs/testy.md` łączy każdy scenariusz (TC-…) z konkretnym testem automatycznym.

Ręczne testy, które zostały do wykonania:

- TC-F11-08: odczyt paragonów na serwerze,
- TC-NF3-01: `start.bat` na czystym Windows,
- TC-NF5-01: dodanie wydatku w 3 kliknięciach, test na 2 osobach,
- TC-F18-05: otwarcie CSV w polskim Excelu.

## Ograniczenia do przyznania

- Nie ma resetu zapomnianego hasła, bo aplikacja nie wysyła e-maili. Zmiana hasła działa po podaniu obecnego.
- Liczniki prób są w pamięci jednego procesu i zerują się po „Reload”.
- Po 10 błędnych próbach obca osoba może zablokować cudze konto na kilkanaście minut.
- Skarbonka i „kary” są zapisami w aplikacji, nie przelewami.
