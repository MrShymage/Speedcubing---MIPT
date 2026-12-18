"""Заполняет базу данных из csv-файлов (users, sessions, solves).

Запуск: python seed_db.py [--force]
    --force  удаляет существующую базу и создаёт заново
"""
import argparse
import csv
import sqlite3
import sys
from pathlib import Path

import db


def seed(force=False):
    if force and db.DB_PATH.exists():
        db.DB_PATH.unlink()

    conn = sqlite3.connect(db.DB_PATH)
    conn.executescript(db.SCHEMA)

    base = Path(__file__).parent
    with open(base / "users.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            conn.execute(
                "INSERT OR IGNORE INTO users VALUES (?, ?, ?)",
                (int(row["user_id"]), row["nickname"], row["main_puzzle"]),
            )

    with open(base / "sessions.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            conn.execute(
                "INSERT OR IGNORE INTO sessions VALUES (?, ?, ?, ?, ?, ?)",
                (int(row["session_id"]), int(row["user_id"]), row["puzzle"],
                 row["date"], int(row["hour"]), int(row["planned_solves"])),
            )

    with open(base / "solves.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            conn.execute(
                "INSERT INTO solves (user_id, puzzle, attempt_no, time_sec, penalty) "
                "VALUES (?, ?, ?, ?, ?)",
                (int(row["user_id"]), row["puzzle"], int(row["attempt_no"]),
                 float(row["time_sec"]), row["penalty"]),
            )

    conn.commit()
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("users", "sessions", "solves")}
    conn.close()
    print(f"База заполнена: {counts}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    seed(force=args.force)
