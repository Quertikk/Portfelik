"""F20: konto (zmiana hasła, usunięcie), opuszczenie i usunięcie wspólnego portfela; limit rejestracji; strefa czasu."""
import time
from datetime import date, datetime, timedelta

import pytest

import auth
import db
from app import shift_month
from conftest import WALLET, login, query

SHARED = WALLET["shared"]


def count(sql, *args):
    return query(sql, *args)[0][0]


def test_change_password(app, client):
    resp = client.post("/konto/haslo", data={"password": db.DEMO_PASSWORD, "new_password": "nowehaslo1"})
    assert resp.status_code == 302
    anon = app.test_client()
    assert anon.post("/logowanie", data={"email": "filip@demo.pl", "password": db.DEMO_PASSWORD}).status_code == 401
    assert anon.post("/logowanie", data={"email": "filip@demo.pl", "password": "nowehaslo1"}).status_code == 302


@pytest.mark.parametrize("old, new, message", [("zle", "nowehaslo1", "Obecne hasło jest nieprawidłowe"),
                                               (db.DEMO_PASSWORD, "krotkie", "od 8 do 128 znaków")])
def test_change_password_rejects_bad_input(client, old, new, message):
    resp = client.post("/konto/haslo", data={"password": old, "new_password": new}, follow_redirects=True)
    assert message in resp.get_data(as_text=True)
    assert client.post("/logowanie", data={"email": "filip@demo.pl", "password": db.DEMO_PASSWORD}).status_code == 302


def test_wrong_current_password_is_throttled(client):
    for _ in range(auth.LOGIN_TRIES):
        client.post("/konto/haslo", data={"password": "zle", "new_password": "nowehaslo1"})
    resp = client.post("/konto/haslo", data={"password": db.DEMO_PASSWORD, "new_password": "nowehaslo1"},
                       follow_redirects=True)
    assert "Zbyt wiele nieudanych prób" in resp.get_data(as_text=True)


def test_account_requires_login(anon):
    assert "/logowanie" in anon.get("/konto").location
    assert anon.post("/konto/usun", data={"password": "x"}).status_code == 302


def test_delete_account_removes_own_data_and_keeps_others(client):
    shared_before = count("SELECT COUNT(*) FROM expenses WHERE wallet_id = ? AND user_id != 3", SHARED)
    resp = client.post("/konto/usun", data={"password": db.DEMO_PASSWORD})
    assert "/logowanie" in resp.location
    assert query("SELECT * FROM users WHERE id = 3") == []
    assert query("SELECT * FROM wallets WHERE id = ?", WALLET["Filip"]) == []
    assert count("SELECT COUNT(*) FROM expenses WHERE user_id = 3") == 0
    assert count("SELECT COUNT(*) FROM wallet_members WHERE user_id = 3") == 0
    assert count("SELECT COUNT(*) FROM wallets WHERE id = ?", SHARED) == 1
    assert count("SELECT COUNT(*) FROM expenses WHERE wallet_id = ? AND user_id != 3", SHARED) == shared_before
    assert client.get("/").status_code == 302  # sesja usunięta


def test_delete_account_needs_correct_password(client):
    resp = client.post("/konto/usun", data={"password": "zle"}, follow_redirects=True)
    assert "Obecne hasło jest nieprawidłowe" in resp.get_data(as_text=True)
    assert count("SELECT COUNT(*) FROM users WHERE id = 3") == 1


def test_owner_of_shared_wallet_with_others_cannot_delete_account(app):
    owner = login(app.test_client(), "Valentyn")
    resp = owner.post("/konto/usun", data={"password": db.DEMO_PASSWORD}, follow_redirects=True)
    assert "Wspólne mieszkanie" in resp.get_data(as_text=True) and "Najpierw usuń" in resp.get_data(as_text=True)
    assert count("SELECT COUNT(*) FROM users WHERE id = 1") == 1


def test_decided_by_is_cleared_when_decider_deletes_account(app, client):
    client.post(f"/portfel/{SHARED}/dodaj", data={"amount": "500", "category_id": 1})
    e = query("SELECT id, amount FROM expenses ORDER BY id DESC LIMIT 1")[0]
    daria = login(app.test_client(), "Daria")
    daria.post(f"/wydatek/{e['id']}/zatwierdz", data={"amount": e["amount"]})
    daria.post("/konto/usun", data={"password": db.DEMO_PASSWORD})
    row = query("SELECT status, decided_by FROM expenses WHERE id = ?", e["id"])[0]
    assert row["status"] == "approved" and row["decided_by"] is None


def test_member_leaves_shared_wallet_and_keeps_expenses(app):
    daria = login(app.test_client(), "Daria")
    daria_expenses = count("SELECT COUNT(*) FROM expenses WHERE wallet_id = ? AND user_id = 2", SHARED)
    assert daria.post(f"/portfel/{SHARED}/opusc").status_code == 302
    assert daria.get(f"/portfel/{SHARED}").status_code == 404
    assert count("SELECT COUNT(*) FROM expenses WHERE wallet_id = ? AND user_id = 2", SHARED) == daria_expenses


def test_owner_and_personal_wallet_cannot_be_left(app):
    owner = login(app.test_client(), "Valentyn")
    for wid in (SHARED, WALLET["Valentyn"]):
        owner.post(f"/portfel/{wid}/opusc")
        assert owner.get(f"/portfel/{wid}").status_code == 200


def test_owner_removes_shared_wallet_with_all_data(app):
    owner = login(app.test_client(), "Valentyn")
    owner.post(f"/portfel/{SHARED}/limity", data={"limit_1": "100"})
    assert owner.post(f"/portfel/{SHARED}/usun").status_code == 302
    for table in ("expenses", "category_limits", "invitations", "piggy_deposits", "wallet_members"):
        assert count(f"SELECT COUNT(*) FROM {table} WHERE wallet_id = ?", SHARED) == 0
    assert count("SELECT COUNT(*) FROM wallets WHERE id = ?", SHARED) == 0
    assert count("SELECT COUNT(*) FROM wallets") == 3  # portfele osobiste zostają


def test_only_owner_removes_wallet_and_not_a_personal_one(app, client):
    assert client.post(f"/portfel/{SHARED}/usun").status_code == 403
    owner = login(app.test_client(), "Valentyn")
    assert owner.post(f"/portfel/{WALLET['Valentyn']}/usun").status_code == 404
    assert count("SELECT COUNT(*) FROM wallets") == 4


def test_registration_is_limited(anon):
    for i in range(auth.REGISTER_LIMIT):
        anon.post("/rejestracja", data={"name": f"U{i}", "email": f"u{i}@example.com", "password": "haslo1234"})
        anon.post("/wyloguj")
    resp = anon.post("/rejestracja", data={"name": "Za dużo", "email": "x@example.com", "password": "haslo1234"})
    assert resp.status_code == 429
    assert count("SELECT COUNT(*) FROM users WHERE email = 'x@example.com'") == 0


@pytest.mark.skipif(not hasattr(time, "tzset"), reason="strefę ustawiamy tylko na Linuksie (serwer); Windows ma lokalną")
def test_process_runs_in_polish_time():
    assert datetime.now().astimezone().utcoffset() in (timedelta(hours=1), timedelta(hours=2))


def test_piggy_window_is_twelve_months(client):
    old = shift_month(date.today().replace(day=1), -14)
    with db.connect() as conn:
        conn.execute("INSERT INTO expenses (wallet_id, user_id, category_id, amount, spent_on) VALUES (3, 3, 1, 1250, ?)",
                     (old.isoformat(),))
        conn.execute("INSERT INTO category_limits VALUES (3, 1, 60000)")
    resp = client.post(f"/portfel/3/skarbonka?m={shift_month(old, 1):%Y-%m}", follow_redirects=True)
    assert "nic do przeniesienia" in resp.get_data(as_text=True)
    assert query("SELECT * FROM piggy_deposits") == []
