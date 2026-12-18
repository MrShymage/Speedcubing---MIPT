"""Speedcubing Tracker - сайт с аналитикой сборок кубика Рубика.

Запуск: python app.py (потом открыть http://127.0.0.1:5000)
"""
import os
from pathlib import Path

import pandas as pd
from flask import (Flask, abort, flash, redirect, render_template, request,
                   url_for)

import charts
import db
import scramble
from stats import load_solves, progress_bars, user_summary
import wca_api

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-only-change-me")

PUZZLES = ("3 * 3", "2 * 2", "4 * 4", "Pyraminx")
PENALTIES = ("OK", "+2", "DNF")


@app.route("/")
def index():
    users = db.query("SELECT * FROM users ORDER BY user_id")
    sessions = db.query("SELECT * FROM sessions ORDER BY session_id")
    return render_template("index.html", users=users, sessions=sessions)


@app.route("/user/<int:user_id>")
def user_page(user_id):
    user = db.query("SELECT * FROM users WHERE user_id = ?", (user_id,))
    if not user:
        abort(404)
    rows = db.query(
        "SELECT s.user_id, u.nickname, s.puzzle, s.attempt_no, s.time_sec, s.penalty "
        "FROM solves s JOIN users u ON s.user_id = u.user_id "
        "WHERE s.user_id = ? ORDER BY s.attempt_no", (user_id,))
    df = load_solves(rows)
    summary = user_summary(df)
    progress = progress_bars(df)

    trend_plot = None
    results = df["result"].to_numpy(dtype=float) if not df.empty else []
    if len(results):
        trend_plot = charts.plot_trend(results, user[0]["nickname"])

    last = db.query(
        "SELECT * FROM solves WHERE user_id = ? "
        "ORDER BY attempt_no DESC LIMIT 20", (user_id,))

    # для каждой сборки последнее ao12, чтобы показать его в таблице
    ao12_map = {}
    if not df.empty:
        ao = pd.Series([r for r in df["result"]], dtype=float)
        from stats import rolling_ao
        ao_series = rolling_ao(ao, 12, 1, 10)
        for attempt, value in zip(df["attempt_no"], ao_series):
            if value == value:  # проверка на NaN без импорта math
                ao12_map[attempt] = round(value, 2)
    return render_template("user.html", user=user[0], summary=summary,
                           progress=progress, last=last, ao12_map=ao12_map,
                           trend_plot=trend_plot)


@app.route("/user/<int:user_id>/wca", methods=["POST"])
def link_wca_profile(user_id):
    user = db.query("SELECT * FROM users WHERE user_id = ?", (user_id,))
    if not user:
        abort(404)
    wca_id = request.form.get("wca_id", "").strip().upper()
    try:
        person = wca_api.fetch_person(wca_id)
        existing = db.query(
            "SELECT user_id FROM users WHERE wca_id = ? AND user_id != ?",
            (person["id"], user_id))
        if existing:
            flash("Этот WCA ID уже привязан к другому игроку.")
        else:
            db.execute(
                "UPDATE users SET wca_id = ?, wca_name = ?, wca_country = ? "
                "WHERE user_id = ?",
                (person["id"], person["name"], person["country_iso2"], user_id))
            flash(f"Профиль WCA {person['name']} привязан.")
    except wca_api.WCAAPIError as error:
        flash(str(error))
    return redirect(url_for("user_page", user_id=user_id))


@app.route("/timer/<int:user_id>")
def timer_page(user_id):
    user = db.query("SELECT * FROM users WHERE user_id = ?", (user_id,))
    if not user:
        abort(404)
    return render_template("timer.html", user=user[0])


@app.route("/user/<int:user_id>/add", methods=["POST"])
def add_solve(user_id):
    """Форма добавления сборки: время, штраф, головоломка."""
    user = db.query("SELECT * FROM users WHERE user_id = ?", (user_id,))
    if not user:
        abort(404)
    try:
        time_sec = float(request.form["time_sec"])
    except (KeyError, ValueError):
        flash("Время должно быть числом")
        return redirect(url_for("user_page", user_id=user_id))

    penalty = request.form.get("penalty", "OK")
    puzzle = request.form.get("puzzle", user[0]["main_puzzle"])
    if penalty not in PENALTIES or puzzle not in PUZZLES:
        flash("Некорректное значение в форме")
        return redirect(url_for("user_page", user_id=user_id))
    if time_sec <= 0 or time_sec > 600:
        flash("Время должно быть от 0 до 600 секунд")
        return redirect(url_for("user_page", user_id=user_id))

    next_no = db.query("SELECT COALESCE(MAX(attempt_no), 0) + 1 AS n "
                       "FROM solves WHERE user_id = ? AND puzzle = ?",
                       (user_id, puzzle))[0]["n"]
    db.execute(
        "INSERT INTO solves (user_id, puzzle, attempt_no, time_sec, penalty) "
        "VALUES (?, ?, ?, ?, ?)",
        (user_id, puzzle, next_no, time_sec, penalty))
    flash(f"Сборка #{next_no} добавлена: {time_sec:g} сек ({penalty})")
    return redirect(url_for("user_page", user_id=user_id))


@app.route("/progress")
def progress_page():
    """Сравнение всех игроков: первые/последние 100 сборок."""
    players = []
    for u in db.query("SELECT * FROM users ORDER BY user_id"):
        rows = db.query(
            "SELECT s.user_id, u.nickname, s.puzzle, s.attempt_no, s.time_sec, s.penalty "
            "FROM solves s JOIN users u ON s.user_id = u.user_id "
            "WHERE s.user_id = ? ORDER BY s.attempt_no", (u["user_id"],))
        bars = progress_bars(load_solves(rows))
        if bars:
            bars["nickname"] = u["nickname"]
            players.append(bars)
    plot = charts.plot_progress_comparison(players) if players else None
    return render_template("progress.html", players=players, plot=plot)


@app.route("/sessions")
def sessions_page():
    sessions = db.query(
        "SELECT s.*, u.nickname FROM sessions s "
        "JOIN users u ON s.user_id = u.user_id ORDER BY s.date")
    return render_template("sessions.html", sessions=sessions)


@app.route("/scramble")
def scramble_page():
    """Тренажёр: показывает случайный скрамбл и текущее время по кнопке."""
    current = scramble.generate_scramble()
    return render_template("scramble.html", scramble=current)


if __name__ == "__main__":
    if not Path(db.DB_PATH).exists():
        db.init_db()
        print("База не найдена, запустите: python seed_db.py")
    app.run(debug=True)
