"""Тесты для Speedcubing Tracker.

Запуск: pytest test_app.py -v
База изолированная: перед каждым тестом создаётся свежая копия в tmp.
"""
import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import db  # noqa: E402
import seed_db  # noqa: E402
import wca_api  # noqa: E402
from app import app  # noqa: E402
from stats import rolling_ao, user_summary  # noqa: E402
from scramble import generate_scramble  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Flask-клиент с временной базой, заполненной из csv."""
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")

    real_connect = db.get_db

    def patched_connect():
        import sqlite3
        conn = sqlite3.connect(db.DB_PATH)
        conn.row_factory = sqlite3.Row
        return conn

    monkeypatch.setattr(db, "get_db", patched_connect)
    db.init_db()
    seed_db.seed()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_index_shows_users(client):
    page = client.get("/").data.decode()
    assert "kburtwell0" in page
    assert "qocorr5" in page


def test_user_page_statistics(client):
    page = client.get("/user/1").data.decode()
    assert "25.04" in page          # PB single игрока 1
    assert "27.48" in page          # PB ao12
    assert "тренд" in page.lower() or "график" in page.lower()


def test_unknown_user_404(client):
    assert client.get("/user/999").status_code == 404


def test_add_solve_ok(client):
    before = client.get("/user/1").data.decode()
    resp = client.post("/user/1/add", data={"time_sec": "31.5",
                                            "penalty": "OK", "puzzle": "3 * 3"},
                       follow_redirects=True)
    assert resp.status_code == 200
    assert "31.5" in resp.data.decode()
    assert "добавлена" in resp.data.decode()
    assert before != resp.data.decode()


def test_add_solve_dnf_not_in_averages(client):
    """DNF не должен ломать среднее: добавляем, страница всё ещё работает."""
    resp = client.post("/user/1/add", data={"time_sec": "60",
                                            "penalty": "DNF", "puzzle": "3 * 3"},
                       follow_redirects=True)
    assert resp.status_code == 200
    assert "DNF" in resp.data.decode()


def test_add_solve_bad_time(client):
    resp = client.post("/user/1/add", data={"time_sec": "abc"},
                       follow_redirects=True)
    assert "числом" in resp.data.decode()


def test_add_solve_negative_time(client):
    resp = client.post("/user/1/add", data={"time_sec": "-5"},
                       follow_redirects=True)
    assert "от 0 до 600" in resp.data.decode()


def test_progress_page(client):
    page = client.get("/progress").data.decode()
    assert "kburtwell0" in page
    assert "34.8" in page            # улучшение игрока 1 в процентах


def test_sessions_page(client):
    page = client.get("/sessions").data.decode()
    assert "Pyraminx" in page


def test_scramble_page(client):
    page = client.get("/scramble").data.decode()
    # на странице должен быть скрамбл из ходов с гранями U/D/L/R/F/B
    assert any(face in page for face in ("U", "R", "F"))


def test_timer_page(client):
    page = client.get("/timer/1").data.decode()
    assert "Секундомер" in page
    assert "timer.js" in page
    assert client.get("/timer/999").status_code == 404


def test_link_wca_profile(client, monkeypatch):
    monkeypatch.setattr(wca_api, "fetch_person", lambda wca_id: {
        "id": wca_id, "name": "Alex Example", "country_iso2": "US",
        "gender": "m", "url": "https://www.worldcubeassociation.org/persons/" + wca_id,
    })
    response = client.post("/user/1/wca", data={"wca_id": "2014zemd01"},
                           follow_redirects=True)
    assert response.status_code == 200
    assert "Alex Example" in response.data.decode()
    assert db.query("SELECT wca_id FROM users WHERE user_id = 1")[0]["wca_id"] == "2014ZEMD01"


def test_link_wca_profile_duplicate_is_rejected(client, monkeypatch):
    monkeypatch.setattr(wca_api, "fetch_person", lambda wca_id: {
        "id": wca_id, "name": "Alex Example", "country_iso2": "US",
        "gender": "m", "url": "",
    })
    client.post("/user/1/wca", data={"wca_id": "2014zemd01"})
    response = client.post("/user/2/wca", data={"wca_id": "2014zemd01"},
                           follow_redirects=True)
    assert "уже привязан" in response.data.decode()
    assert db.query("SELECT wca_id FROM users WHERE user_id = 2")[0]["wca_id"] is None


def test_wca_api_rejects_malformed_id():
    with pytest.raises(wca_api.WCAAPIError, match="корректный WCA ID"):
        wca_api.fetch_person("../invalid")


# ---------- тесты статистики ----------

def test_rolling_ao_trims_best_and_worst():
    series = [10.0] * 12
    series[0] = 1.0      # лучшая
    series[1] = 100.0    # худшая
    ao = rolling_ao(series, 12, 1, 12)
    assert ao[-1] == 10.0            # выбросы отброшены


def test_rolling_ao_skips_nan():
    series = [10.0, float("nan"), 10.0, 10.0]
    ao = rolling_ao(series, 4, 1, 3)
    assert not ao[-1] != ao[-1]      # не NaN
    assert ao[-1] == 10.0


def test_rolling_ao_needs_min_count():
    series = [5.0, 5.0, 5.0]
    ao = rolling_ao(series, 12, 1, 10)
    assert ao[-1] != ao[-1]          # NaN: слишком мало сборок


def test_user_summary_values():
    import pandas as pd
    df = pd.DataFrame({
        "user_id": [1] * 12,
        "nickname": ["test"] * 12,
        "puzzle": ["3 * 3"] * 12,
        "attempt_no": range(1, 13),
        "time_sec": [30.0] * 12,
        "penalty": ["OK"] * 11 + ["DNF"],
        "result": [30.0] * 11 + [None],
    })
    s = user_summary(df)
    assert s["solves"] == 12
    assert s["best_single"] == 30.0
    assert s["dnf_pct"] == pytest.approx(8.3, abs=0.1)


def test_scramble_shape():
    s = generate_scramble(length=20)
    moves = s.split()
    assert len(moves) == 20
    # два одинаковых хода подряд запрещены
    for a, b in zip(moves, moves[1:]):
        assert a[0] != b[0]


def test_scramble_reproducible_with_seed():
    import random
    rng = random.Random(42)
    s1 = generate_scramble(20, rng)
    rng2 = random.Random(42)
    s2 = generate_scramble(20, rng2)
    assert s1 == s2
