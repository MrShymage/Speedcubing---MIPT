"""Модуль с функциями для работы с базой данных SQLite.

Все запросы собраны здесь, чтобы в app.py была только логика маршрутов.
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "tracker.db"

# имя таблиц и колонок повторяют колонки в csv, чтобы при загрузке ничего не путалось
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY,
    nickname    TEXT NOT NULL UNIQUE,
    main_puzzle TEXT DEFAULT '3 * 3'
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id     INTEGER PRIMARY KEY,
    user_id        INTEGER NOT NULL REFERENCES users(user_id),
    puzzle         TEXT NOT NULL,
    date           TEXT NOT NULL,   -- храню как DD.MM.YYYY, парсится при выводе
    hour           INTEGER NOT NULL,
    planned_solves INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS solves (
    solve_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER NOT NULL REFERENCES users(user_id),
    puzzle    TEXT NOT NULL,
    attempt_no INTEGER NOT NULL,    -- номер сборки внутри игрока (1, 2, 3, ...)
    time_sec  REAL NOT NULL,
    penalty   TEXT NOT NULL CHECK (penalty IN ('OK', '+2', 'DNF'))
);
"""


def get_db():
    """Открывает соединение и включает поддержку foreign keys."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Создаёт таблицы, если их ещё нет."""
    with get_db() as conn:
        conn.executescript(SCHEMA)


def query(sql, params=()):
    """SELECT: возвращает список строк."""
    with get_db() as conn:
        return conn.execute(sql, params).fetchall()


def execute(sql, params=()):
    """INSERT/UPDATE/DELETE + коммит."""
    with get_db() as conn:
        conn.execute(sql, params)
        conn.commit()
