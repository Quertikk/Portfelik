"""Portfelik: aplikacja webowa do budżetu osobistego i wspólnych wydatków."""
import csv
import io
import os
import secrets
import time
from datetime import date
from pathlib import Path

from flask import (Flask, Response, abort, flash, g, redirect, render_template, request, session,
                   url_for)
from flask_wtf.csrf import CSRFProtect

import db
import receipts
import throttle
from auth import bp as auth_bp
from budget import (PENALTIES, achievements, average, due_soon, limit_state, month_done, parse_amount,
                    saver_mode, settle)


def load_secret_key():
    """SECRET_KEY ze środowiska (serwer); lokalnie z pliku w .gitignore, tworzonego przy pierwszym starcie."""
    key = os.environ.get("SECRET_KEY")
    if key:
        return key
    path = Path(__file__).with_name("secret_key.txt")
    key = path.read_text().strip() if path.exists() else ""
    if not key:  # brak pliku albo pusty (przerwany pierwszy start)
        path.touch(mode=0o600)  # na wspólnym serwerze klucza nie czytają inni użytkownicy
        key = secrets.token_hex(32)
        path.write_text(key)
    return key


if hasattr(time, "tzset"):  # serwer działa w UTC; „dziś”, miesiące i przypomnienia liczymy po polsku czasie (Windows ma strefę lokalną)
    os.environ["TZ"] = "Europe/Warsaw"
    time.tzset()

app = Flask(__name__)
app.secret_key = load_secret_key()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=True,  # serwer działa pod HTTPS; tryb deweloperski (http) wyłącza to na dole
                  WTF_CSRF_TIME_LIMIT=None,  # token ważny tyle co sesja; domyślna godzina dawałaby błąd 400 przy długo otwartej stronie
                  MAX_CONTENT_LENGTH=receipts.MAX_BYTES)  # F11: dotyczy też zdjęcia paragonu
CSRFProtect(app)
app.register_blueprint(auth_bp)

# skrypty tylko z własnej domeny (bez inline JS); style inline są w paskach postępu
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none';"
                               " form-action 'self'; base-uri 'none'; object-src 'none'",
    "Strict-Transport-Security": "max-age=31536000",  # przez http przeglądarki go ignorują, więc praca lokalna się nie zmienia
    "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "same-origin"}
RECEIPT_LIMITS = (("user", 20), ("all", 200))  # odczyty paragonu na godzinę: na użytkownika i łącznie (koszt klucza API)


@app.after_request
def security_headers(resp):
    resp.headers.update(SECURITY_HEADERS)
    if request.endpoint != "static":
        resp.headers.setdefault("Cache-Control", "no-store")  # dane finansowe nie zostają w pamięci podręcznej
    return resp

MONTHS = ["styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec", "lipiec",
          "sierpień", "wrzesień", "październik", "listopad", "grudzień"]
INVITE_DAYS = 7
STATUS_PL = {"approved": "zatwierdzony", "pending": "oczekuje", "rejected": "odrzucony"}
CSV_FORMULA = ("=", "+", "-", "@", "\t", "\r")  # Excel traktuje takie komórki jak formuły


@app.template_filter("zl")
def format_zl(grosze):
    zl, gr = divmod(abs(int(grosze)), 100)
    return ("-" if grosze < 0 else "") + f"{zl:,}".replace(",", " ") + f",{gr:02d} zł"


def parse_month(text):
    try:
        y, m = map(int, (text or "").split("-"))
        if 2000 <= y <= 2100:  # poza zakresem shift_month wychodziłby poza daty 1-9999 (błąd 500)
            return date(y, m, 1)
    except ValueError:
        pass
    return date.today().replace(day=1)


def shift_month(d, delta):
    i = d.year * 12 + d.month - 1 + delta
    return date(i // 12, i % 12 + 1, 1)


PUBLIC_ENDPOINTS = {"auth.login", "auth.register", "static"}


@app.before_request
def require_login():
    g.conn = db.connect()
    uid = session.get("user_id")
    g.user = uid and g.conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    if not g.user and request.endpoint not in PUBLIC_ENDPOINTS:
        return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))


@app.teardown_request
def close_db(exc):
    conn = g.pop("conn", None)
    if conn is not None:
        if exc is None:
            conn.commit()
        conn.close()


def user_wallets():
    """Portfele zalogowanego użytkownika: najpierw osobisty, potem wspólne."""
    return g.conn.execute(
        "SELECT w.* FROM wallets w JOIN wallet_members m ON m.wallet_id = w.id"
        " WHERE m.user_id = ? ORDER BY w.kind = 'shared', w.id", (g.user["id"],)).fetchall()


def get_wallet(wallet_id):
    """Portfel tylko dla członka; obcy portfel daje 404, jakby nie istniał (NF4)."""
    wallet = g.conn.execute(
        "SELECT w.* FROM wallets w JOIN wallet_members m ON m.wallet_id = w.id"
        " WHERE w.id = ? AND m.user_id = ?", (wallet_id, g.user["id"])).fetchone()
    if wallet is None:
        abort(404)
    return wallet


def owned_wallet(wallet_id):
    """Portfel, którego właścicielem jest zalogowany użytkownik; inny członek dostaje 403."""
    w = get_wallet(wallet_id)
    if w["owner_id"] != g.user["id"]:
        abort(403)
    return w


def categories():
    return g.conn.execute("SELECT * FROM categories ORDER BY id").fetchall()


# F8: do sum wchodzą tylko zatwierdzone wydatki; każda suma używa tego warunku (alias e = expenses)
APPROVED = "e.status = 'approved'"


def month_total(wallet_id, month):
    return g.conn.execute(
        "SELECT COALESCE(SUM(e.amount), 0) FROM expenses e"
        f" WHERE e.wallet_id = ? AND substr(e.spent_on, 1, 7) = ? AND {APPROVED}",
        (wallet_id, month.strftime("%Y-%m"))).fetchone()[0]


def first_month(wallet_id):
    """'RRRR-MM' pierwszego zatwierdzonego wydatku portfela; None, gdy go nie ma."""
    return g.conn.execute(f"SELECT MIN(substr(e.spent_on, 1, 7)) FROM expenses e WHERE e.wallet_id = ? AND {APPROVED}",
                          (wallet_id,)).fetchone()[0]


def month_closed(wallet_id, month):
    """F14/F15: miesiąc zakończony, nie wcześniejszy niż pierwszy wydatek portfela i z ostatnich 12 miesięcy.

    Okno 12 miesięcy ogranicza napompowanie skarbonki wydatkiem z datą wstecz.
    """
    today = date.today()
    oldest = max(first_month(wallet_id) or "9", shift_month(today.replace(day=1), -12).strftime("%Y-%m"))
    return month_done(month, today) and month.strftime("%Y-%m") >= oldest


def prev_averages(wallet_id, month):
    """F12: średnie miesięczne kategorii z 3 poprzednich miesięcy ({category_id: grosze}); {} bez historii.

    Dzielnik to liczba tych miesięcy, które zaczęły się nie wcześniej niż pierwszy zatwierdzony wydatek portfela.
    """
    first = first_month(wallet_id)
    months = sum(shift_month(month, -i).strftime("%Y-%m") >= (first or "9") for i in (1, 2, 3))
    if not months:
        return {}
    rows = g.conn.execute(
        f"SELECT e.category_id, SUM(e.amount) FROM expenses e WHERE e.wallet_id = ? AND {APPROVED}"
        " AND substr(e.spent_on, 1, 7) >= ? AND substr(e.spent_on, 1, 7) < ? GROUP BY e.category_id",
        (wallet_id, shift_month(month, -3).strftime("%Y-%m"), month.strftime("%Y-%m")))
    return {cid: average(total, months) for cid, total in rows}


def piggy_proposal(wallet_id, month):
    """F14: (zaokrąglenia do pełnych złotych, niewydane limity kategorii) miesiąca w groszach."""
    ym = month.strftime("%Y-%m")
    roundup = g.conn.execute(
        f"SELECT COALESCE(SUM((100 - e.amount % 100) % 100), 0) FROM expenses e"
        f" WHERE e.wallet_id = ? AND substr(e.spent_on, 1, 7) = ? AND {APPROVED}", (wallet_id, ym)).fetchone()[0]
    leftover = g.conn.execute(
        "SELECT COALESCE(SUM(MAX(l.amount - COALESCE(s.total, 0), 0)), 0) FROM category_limits l"
        " LEFT JOIN (SELECT e.category_id, SUM(e.amount) AS total FROM expenses e"
        f"   WHERE e.wallet_id = ? AND substr(e.spent_on, 1, 7) = ? AND {APPROVED} GROUP BY e.category_id) s"
        "   ON s.category_id = l.category_id WHERE l.wallet_id = ?", (wallet_id, ym, wallet_id)).fetchone()[0]
    return roundup, leftover


def needs_approval(wallet, amount):
    return wallet["kind"] == "shared" and amount > wallet["approval_threshold"]


@app.get("/")
def index():
    wallets = user_wallets()
    if not wallets:
        abort(404)
    return redirect(url_for("wallet", wallet_id=wallets[0]["id"]))


@app.post("/portfele/nowy")
def new_wallet():
    name = (request.form.get("name") or "").strip()[:60]
    if not name:
        flash("Podaj nazwę portfela.", "error")
        return redirect(request.referrer or url_for("index"))
    wid = g.conn.execute("INSERT INTO wallets (name, kind, owner_id) VALUES (?, 'shared', ?)",
                         (name, g.user["id"])).lastrowid
    g.conn.execute("INSERT INTO wallet_members VALUES (?, ?)", (wid, g.user["id"]))
    flash("Portfel utworzony. Wyślij współlokatorom link zaproszenia.", "ok")
    return redirect(url_for("wallet", wallet_id=wid))


@app.post("/portfel/<int:wallet_id>/zaproszenie")
def invite(wallet_id):
    w = get_wallet(wallet_id)
    if w["kind"] != "shared":
        abort(404)
    g.conn.execute("DELETE FROM invitations WHERE wallet_id = ?", (w["id"],))  # stary link przestaje działać
    g.conn.execute(
        "INSERT INTO invitations (wallet_id, code, expires_at) VALUES (?, ?, datetime('now', ?))",
        (w["id"], secrets.token_urlsafe(16), f"+{INVITE_DAYS} days"))
    flash(f"Nowy link zaproszenia jest ważny {INVITE_DAYS} dni. Poprzedni przestał działać.", "ok")
    return redirect(url_for("wallet", wallet_id=w["id"]))


@app.route("/dolacz/<code>", methods=["GET", "POST"])
def join(code):
    """GET pokazuje potwierdzenie, dołącza dopiero POST (link nie zmienia stanu, więc obca strona nie dopisze nas do portfela)."""
    inv = g.conn.execute(
        "SELECT i.wallet_id, w.name FROM invitations i JOIN wallets w ON w.id = i.wallet_id"
        " WHERE i.code = ? AND i.expires_at > datetime('now')", (code,)).fetchone()
    if inv is None:
        flash("Zaproszenie wygasło lub jest nieprawidłowe. Poproś o nowy link.", "error")
        return redirect(url_for("index"))
    if request.method == "GET":
        return render_template("join.html", wallet_name=inv["name"], code=code)
    g.conn.execute("INSERT OR IGNORE INTO wallet_members VALUES (?, ?)", (inv["wallet_id"], g.user["id"]))
    flash("Dołączono do wspólnego portfela.", "ok")
    return redirect(url_for("wallet", wallet_id=inv["wallet_id"]))


@app.post("/portfel/<int:wallet_id>/opusc")
def leave_wallet(wallet_id):
    """Członek (nie właściciel) wychodzi ze wspólnego portfela; jego wydatki zostają w historii portfela."""
    w = get_wallet(wallet_id)
    if w["kind"] != "shared" or w["owner_id"] == g.user["id"]:
        flash("Właściciel nie może opuścić portfela. Usuń portfel w ustawieniach.", "error")
        return redirect(url_for("wallet", wallet_id=w["id"]))
    g.conn.execute("DELETE FROM wallet_members WHERE wallet_id = ? AND user_id = ?", (w["id"], g.user["id"]))
    flash("Opuszczono portfel. Twoje wydatki zostają w jego historii.", "ok")
    return redirect(url_for("index"))


@app.post("/portfel/<int:wallet_id>/usun")
def remove_wallet(wallet_id):
    """Właściciel usuwa wspólny portfel ze wszystkimi wydatkami (decyzja nieodwracalna)."""
    w = owned_wallet(wallet_id)
    if w["kind"] != "shared":
        abort(404)
    db.delete_wallet(g.conn, w["id"])
    flash("Portfel usunięty.", "ok")
    return redirect(url_for("index"))


@app.get("/portfel/<int:wallet_id>")
def wallet(wallet_id):
    w = get_wallet(wallet_id)
    month = parse_month(request.args.get("m"))
    ym = month.strftime("%Y-%m")
    expenses = g.conn.execute(
        "SELECT e.*, c.name AS category, c.icon, u.name AS who FROM expenses e"
        " JOIN categories c ON c.id = e.category_id JOIN users u ON u.id = e.user_id"
        " WHERE e.wallet_id = ? AND substr(e.spent_on, 1, 7) = ?"
        " ORDER BY e.spent_on DESC, e.id DESC", (w["id"], ym)).fetchall()
    averages = prev_averages(w["id"], month)
    # kategorie z wydatkami, limitem lub średnią z poprzednich miesięcy; lim to limit miesięczny albo NULL
    avg_ids = ",".join("?" * len(averages))
    by_category = [dict(r, state=r["lim"] and limit_state(r["total"], r["lim"])) for r in g.conn.execute(
        "SELECT c.id, c.name, c.icon, COALESCE(s.total, 0) AS total, l.amount AS lim FROM categories c"
        " LEFT JOIN (SELECT e.category_id, SUM(e.amount) AS total FROM expenses e"
        f"   WHERE e.wallet_id = ? AND substr(e.spent_on, 1, 7) = ? AND {APPROVED}"
        "   GROUP BY e.category_id) s ON s.category_id = c.id"
        " LEFT JOIN category_limits l ON l.category_id = c.id AND l.wallet_id = ?"
        f" WHERE s.total IS NOT NULL OR l.amount IS NOT NULL OR c.id IN ({avg_ids})"
        " ORDER BY total DESC, c.id", (w["id"], ym, w["id"], *averages))]
    # F12: pasek bez limitu skaluje się do największej kategorii lub średniej, z limitem do limitu
    scale = max([c["total"] for c in by_category] + list(averages.values()) + [1])
    for c in by_category:
        base = c["lim"] or scale
        c["avg"] = averages.get(c["id"]) or None
        c["fill"] = min(c["total"] * 100 / base, 100)
        c["avg_pct"] = c["avg"] and min(c["avg"] * 100 / base, 100)
    limited = [c for c in by_category if c["lim"]]
    saver = month == date.today().replace(day=1) and saver_mode(
        sum(c["total"] for c in limited), sum(c["lim"] for c in limited), date.today())
    by_person = g.conn.execute(
        "SELECT u.name, COALESCE(SUM(e.amount), 0) AS total FROM wallet_members m"
        " JOIN users u ON u.id = m.user_id"
        " LEFT JOIN expenses e ON e.user_id = u.id AND e.wallet_id = m.wallet_id"
        f"   AND substr(e.spent_on, 1, 7) = ? AND {APPROVED}"
        " WHERE m.wallet_id = ? GROUP BY u.id ORDER BY total DESC", (ym, w["id"])).fetchall()
    balance, transfers = settle({p["name"]: p["total"] for p in by_person}) if w["kind"] == "shared" else ({}, [])
    pending = g.conn.execute(
        "SELECT e.*, c.name AS category, c.icon, u.name AS who FROM expenses e"
        " JOIN categories c ON c.id = e.category_id JOIN users u ON u.id = e.user_id"
        " WHERE e.wallet_id = ? AND e.status = 'pending' ORDER BY e.spent_on, e.id", (w["id"],)).fetchall()
    total = month_total(w["id"], month)
    prev_total = month_total(w["id"], shift_month(month, -1))
    done = month_closed(w["id"], month)
    piggy = g.conn.execute("SELECT COALESCE(SUM(amount), 0) FROM piggy_deposits WHERE wallet_id = ?",
                           (w["id"],)).fetchone()[0]
    moved = g.conn.execute("SELECT amount FROM piggy_deposits WHERE wallet_id = ? AND month = ?",
                           (w["id"], ym)).fetchone()
    roundup, leftover = piggy_proposal(w["id"], month) if done and not moved else (0, 0)
    overs = [c for c in limited if c["state"] == "over"]
    badges = achievements(
        g.conn.execute(f"SELECT COUNT(*) FROM expenses e WHERE e.wallet_id = ? AND {APPROVED}",
                       (w["id"],)).fetchone()[0],
        g.conn.execute("SELECT COUNT(*) FROM category_limits WHERE wallet_id = ?", (w["id"],)).fetchone()[0],
        len(overs), done, piggy)
    invitation = w["kind"] == "shared" and g.conn.execute(
        "SELECT code, expires_at FROM invitations WHERE wallet_id = ? AND expires_at > datetime('now')"
        " ORDER BY id DESC LIMIT 1", (w["id"],)).fetchone()
    return render_template(
        "wallet.html", wallet=w, wallets=user_wallets(), invitation=invitation,
        expenses=expenses, pending=pending, total=total, saver=saver,
        limits={c["id"]: c["lim"] for c in limited},
        prev_total=prev_total, by_category=by_category, by_person=by_person,
        balance=balance, transfers=transfers, prefill=request.args,
        piggy=piggy, moved=moved and moved["amount"], roundup=roundup, leftover=leftover,
        badges=badges, penalties=[(c, PENALTIES[i % len(PENALTIES)]) for i, c in enumerate(overs)],
        categories=categories(),
        month=month, month_name=f"{MONTHS[month.month - 1]} {month.year}",
        prev_m=shift_month(month, -1).strftime("%Y-%m"),
        next_m=shift_month(month, 1).strftime("%Y-%m"),
        today=date.today().isoformat())


@app.template_filter("amount")
def format_amount(grosze):
    """1250 -> '12,50' (pole formularza, CSV)."""
    return f"{grosze / 100:.2f}".replace(".", ",")


def receipt_prefill(raw):
    """F11: surowa odpowiedź modelu -> (pola formularza, czy kwota poprawna). Niepoprawne pola są pomijane."""
    amount = receipts.receipt_amount(raw["amount"])
    fields = {"description": raw["shop"].strip()[:200]}
    if amount:
        fields["amount"] = format_amount(amount)
    try:
        fields["spent_on"] = date.fromisoformat(raw["date"].strip()).isoformat()
    except ValueError:
        pass
    cat = g.conn.execute("SELECT id FROM categories WHERE name = ?", (raw["category"].strip(),)).fetchone()
    if cat:
        fields["category_id"] = cat["id"]
    return fields, amount is not None


@app.errorhandler(413)
def too_large(e):
    flash("Plik jest za duży. Zdjęcie paragonu może mieć najwyżej 5 MB.", "error")
    return redirect(request.referrer or url_for("index"))


@app.post("/portfel/<int:wallet_id>/paragon")
def receipt(wallet_id):
    """F11: zdjęcie paragonu -> formularz dodawania wypełniony do poprawy; nic nie jest zapisywane (NF6)."""
    w = get_wallet(wallet_id)
    image = request.files["receipt"].read() if "receipt" in request.files else b""
    mime = receipts.image_mime(image)
    if mime is None:
        flash("Wybierz zdjęcie paragonu w formacie JPG lub PNG.", "error")
        return redirect(url_for("wallet", wallet_id=w["id"]))
    keys = {"user": f"receipt:{g.user['id']}", "all": "receipt"}
    if any(throttle.count(keys[k], 3600) >= limit for k, limit in RECEIPT_LIMITS):
        flash("Za dużo odczytów paragonów w ostatniej godzinie. Wpisz wydatek ręcznie albo spróbuj później.", "error")
        return redirect(url_for("wallet", wallet_id=w["id"]))
    for key in keys.values():
        throttle.add(key)
    try:
        fields, amount_ok = receipt_prefill(receipts.read_receipt(image, mime))
    except receipts.ReceiptError as e:
        flash(str(e), "error")
        return redirect(url_for("wallet", wallet_id=w["id"]))
    if amount_ok:
        flash("Odczytano paragon. Sprawdź dane i kliknij „Dodaj”.", "ok")
    else:
        flash("Nie udało się odczytać kwoty. Uzupełnij ją ręcznie.", "error")
    return redirect(url_for("wallet", wallet_id=w["id"], **fields))


@app.get("/portfel/<int:wallet_id>/eksport.csv")
def export_csv(wallet_id):
    """F18: wydatki miesiąca do CSV (średnik i przecinek dziesiętny, bo tak otwiera się w polskim Excelu)."""
    w = get_wallet(wallet_id)
    ym = parse_month(request.args.get("m")).strftime("%Y-%m")
    rows = g.conn.execute(
        "SELECT e.spent_on, c.name AS category, e.amount, e.description, u.name AS who, e.status FROM expenses e"
        " JOIN categories c ON c.id = e.category_id JOIN users u ON u.id = e.user_id"
        " WHERE e.wallet_id = ? AND substr(e.spent_on, 1, 7) = ? ORDER BY e.spent_on, e.id", (w["id"], ym))
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";")
    writer.writerow(["data", "kategoria", "kwota", "opis", "osoba", "status"])
    for r in rows:
        cells = [r["spent_on"], r["category"], format_amount(r["amount"]), r["description"], r["who"],
                 STATUS_PL[r["status"]]]
        writer.writerow([("'" + c) if c.startswith(CSV_FORMULA) else c for c in cells])
    return Response(out.getvalue().encode("utf-8-sig"), mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="portfelik-{w["id"]}-{ym}.csv"'})


@app.context_processor
def due_banner():
    """F13: subskrypcje płatne w ciągu 2 dni, do banera w base.html."""
    if not g.get("user"):
        return {}
    today = date.today()
    subs = g.conn.execute("SELECT * FROM subscriptions WHERE user_id = ?", (g.user["id"],)).fetchall()
    return {"due_subs": [(s, ("dziś", "jutro", "pojutrze")[(due - today).days])
                         for s, due in due_soon(subs, today)]}


@app.route("/subskrypcje", methods=["GET", "POST"])
def subscriptions():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()[:60]
        amount = parse_amount(request.form.get("amount"))
        day = request.form.get("day", type=int)
        if not name or amount is None or not day or not 1 <= day <= 31:
            flash("Podaj nazwę, poprawną kwotę i dzień płatności (1–31).", "error")
        else:
            g.conn.execute("INSERT INTO subscriptions (user_id, name, amount, day_of_month) VALUES (?, ?, ?, ?)",
                           (g.user["id"], name, amount, day))
            flash("Subskrypcja dodana.", "ok")
        return redirect(url_for("subscriptions"))
    subs = g.conn.execute("SELECT * FROM subscriptions WHERE user_id = ? ORDER BY day_of_month, id",
                          (g.user["id"],)).fetchall()
    return render_template("subscriptions.html", subs=subs, monthly=sum(s["amount"] for s in subs))


@app.post("/subskrypcje/<int:sub_id>/usun")
def delete_subscription(sub_id):
    deleted = g.conn.execute("DELETE FROM subscriptions WHERE id = ? AND user_id = ?",
                             (sub_id, g.user["id"])).rowcount
    flash("Subskrypcja usunięta." if deleted else "Nie ma takiej subskrypcji.", "ok" if deleted else "error")
    return redirect(url_for("subscriptions"))


def expense_form():
    """Pola formularza wydatku po walidacji (dodawanie i edycja); przy błędzie komunikat i None."""
    f = request.form
    data = {"amount": parse_amount(f.get("amount")),
            "category_id": f.get("category_id", type=int),
            "spent_on": f.get("spent_on") or date.today().isoformat(),
            "description": (f.get("description") or "").strip()[:200],
            "comment": (f.get("comment") or "").strip()[:200]}
    try:  # isoformat(): fromisoformat przyjmuje też "20261110" i "2026-W45-2", a miesiące liczymy po substr(spent_on, 1, 7)
        d = date.fromisoformat(data["spent_on"])
        data["spent_on"] = d.isoformat() if 2000 <= d.year <= 2100 else None  # ten sam zakres co w parse_month
    except ValueError:
        data["spent_on"] = None
    valid_cat = g.conn.execute("SELECT 1 FROM categories WHERE id = ?", (data["category_id"],)).fetchone()
    if data["amount"] is None or not valid_cat or data["spent_on"] is None:
        flash("Podaj poprawną kwotę, kategorię i datę.", "error")
        return None
    return data


def month_of(spent_on):
    return (spent_on or "")[:7] or None


@app.post("/portfel/<int:wallet_id>/dodaj")
def add_expense(wallet_id):
    w = get_wallet(wallet_id)
    data = expense_form()
    if data:
        status = "pending" if needs_approval(w, data["amount"]) else "approved"
        g.conn.execute(
            "INSERT INTO expenses (wallet_id, user_id, category_id, amount, description, comment, spent_on, status)"
            " VALUES (:wallet_id, :user_id, :category_id, :amount, :description, :comment, :spent_on, :status)",
            dict(data, wallet_id=w["id"], user_id=g.user["id"], status=status))
        flash("Wydatek czeka na zatwierdzenie przez innego członka portfela." if status == "pending"
              else "Wydatek dodany.", "ok")
    return redirect(url_for("wallet", wallet_id=w["id"], m=month_of(data["spent_on"] if data else request.form.get("spent_on"))))


@app.route("/wydatek/<int:expense_id>/edytuj", methods=["GET", "POST"])
def edit_expense(expense_id):
    """F19: edycja tylko przez autora; zmiana kwoty liczy status od nowa (odrzucony zostaje odrzucony)."""
    e = g.conn.execute("SELECT * FROM expenses WHERE id = ? AND user_id = ?",
                       (expense_id, g.user["id"])).fetchone()
    if e is None:
        abort(404)
    w = get_wallet(e["wallet_id"])
    if request.method == "GET":
        return render_template("edit.html", e=e, wallet=w, categories=categories())
    data = expense_form()
    if not data:
        return redirect(url_for("edit_expense", expense_id=e["id"]))
    status = e["status"]
    if data["amount"] != e["amount"] and status != "rejected":
        status = "pending" if needs_approval(w, data["amount"]) else "approved"
    g.conn.execute(
        "UPDATE expenses SET amount = :amount, category_id = :category_id, spent_on = :spent_on,"
        " description = :description, comment = :comment, status = :status,"
        " decided_by = CASE WHEN :status = 'pending' THEN NULL ELSE decided_by END,"
        " decided_at = CASE WHEN :status = 'pending' THEN NULL ELSE decided_at END WHERE id = :id",
        dict(data, status=status, id=e["id"]))
    flash("Zmiana kwoty wymaga ponownego zatwierdzenia." if status == "pending" and e["status"] != "pending"
          else "Wydatek zapisany.", "ok")
    return redirect(url_for("wallet", wallet_id=w["id"], m=month_of(data["spent_on"])))


def decide(expense_id, status):
    """Zatwierdza lub odrzuca oczekujący wydatek; decyduje członek portfela inny niż autor."""
    e = g.conn.execute(
        "SELECT e.* FROM expenses e JOIN wallet_members m ON m.wallet_id = e.wallet_id AND m.user_id = ?"
        " WHERE e.id = ?", (g.user["id"], expense_id)).fetchone()
    if e is None:
        abort(404)
    if e["user_id"] == g.user["id"]:
        flash("Własny wydatek musi zatwierdzić inny członek portfela.", "error")
    elif e["status"] != "pending":
        flash("Ten wydatek nie czeka już na decyzję.", "error")
    elif request.form.get("amount", type=int) != e["amount"]:  # autor zmienił kwotę po załadowaniu strony
        flash("Kwota wydatku się zmieniła. Sprawdź ją i zdecyduj jeszcze raz.", "error")
    elif g.conn.execute(
            "UPDATE expenses SET status = ?, decided_by = ?, decided_at = datetime('now') WHERE id = ? AND status = 'pending'",
            (status, g.user["id"], expense_id)).rowcount:
        flash("Wydatek zatwierdzony." if status == "approved" else "Wydatek odrzucony.", "ok")
    else:
        flash("Ten wydatek nie czeka już na decyzję.", "error")
    return redirect(request.referrer or url_for("wallet", wallet_id=e["wallet_id"]))


@app.post("/wydatek/<int:expense_id>/zatwierdz")
def approve_expense(expense_id):
    return decide(expense_id, "approved")


@app.post("/wydatek/<int:expense_id>/odrzuc")
def reject_expense(expense_id):
    return decide(expense_id, "rejected")


@app.post("/portfel/<int:wallet_id>/prog")
def set_threshold(wallet_id):
    w = owned_wallet(wallet_id)
    amount = parse_amount(request.form.get("threshold"))
    if amount is None:
        flash("Podaj poprawny próg, np. 200.", "error")
    else:
        g.conn.execute("UPDATE wallets SET approval_threshold = ? WHERE id = ?", (amount, w["id"]))
        flash("Próg zatwierdzania zapisany.", "ok")
    return redirect(url_for("wallet", wallet_id=w["id"]))


@app.post("/portfel/<int:wallet_id>/limity")
def set_limits(wallet_id):
    """Pole limit_<id kategorii>: puste usuwa limit, kwota go ustawia; błędna kwota nie zmienia limitu."""
    w = owned_wallet(wallet_id)
    invalid = []
    for c in categories():
        text = (request.form.get(f"limit_{c['id']}") or "").strip()
        amount = parse_amount(text)
        if not text:
            g.conn.execute("DELETE FROM category_limits WHERE wallet_id = ? AND category_id = ?", (w["id"], c["id"]))
        elif amount is None:
            invalid.append(c["name"])
        else:
            g.conn.execute(
                "INSERT INTO category_limits (wallet_id, category_id, amount) VALUES (?, ?, ?)"
                " ON CONFLICT (wallet_id, category_id) DO UPDATE SET amount = excluded.amount",
                (w["id"], c["id"], amount))
    if invalid:
        flash("Niepoprawna kwota limitu: " + ", ".join(invalid) + ". Pozostałe limity zapisane.", "error")
    else:
        flash("Limity zapisane.", "ok")
    return redirect(url_for("wallet", wallet_id=w["id"]))


@app.post("/portfel/<int:wallet_id>/skarbonka")
def piggy_move(wallet_id):
    """F14: przeniesienie zaokrągleń i niewydanych limitów zakończonego miesiąca do skarbonki (raz na miesiąc).

    Kwotę liczy serwer, nie formularz. Skarbonka jest wirtualna: to zapis w bazie, nie przelew.
    """
    w = get_wallet(wallet_id)
    month = parse_month(request.args.get("m") or request.form.get("m"))
    amount = sum(piggy_proposal(w["id"], month)) if month_closed(w["id"], month) else 0
    if amount <= 0:
        flash("Nie ma teraz nic do przeniesienia do skarbonki.", "error")
    elif g.conn.execute("INSERT OR IGNORE INTO piggy_deposits (wallet_id, month, amount) VALUES (?, ?, ?)",
                        (w["id"], month.strftime("%Y-%m"), amount)).rowcount:
        flash(f"Do skarbonki przeniesiono {format_zl(amount)}.", "ok")
    else:
        flash("Ten miesiąc jest już przeniesiony do skarbonki.", "error")
    return redirect(url_for("wallet", wallet_id=w["id"], m=month.strftime("%Y-%m")))


@app.post("/wydatek/<int:expense_id>/usun")
def delete_expense(expense_id):
    deleted = g.conn.execute(
        "DELETE FROM expenses WHERE id = ? AND user_id = ?",
        (expense_id, g.user["id"])).rowcount
    flash("Wydatek usunięty." if deleted else "Możesz usuwać tylko własne wydatki.",
          "ok" if deleted else "error")
    return redirect(request.referrer or url_for("index"))


db.init_db()

if __name__ == "__main__":  # tryb deweloperski; serwer importuje app przez WSGI i nie dostaje kont demo
    db.init_db(demo=True)
    app.config["SESSION_COOKIE_SECURE"] = False  # lokalnie działamy przez http
    port = int(os.environ.get("PORT", 5000))
    print(f"Portfelik: http://127.0.0.1:{port}")  # ASCII: konsola Windows (cp1252)
    app.run(host="127.0.0.1", port=port)
