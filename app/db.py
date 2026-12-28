import os
import re
import sqlite3
import json
from contextlib import contextmanager

DB = os.getenv("DATABASE_PATH", "bot.sqlite3")


@contextmanager
def conn():
    connection = sqlite3.connect(DB, timeout=30)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def init():
    with conn() as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS tests(
                code TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'draft',
                answer_key TEXT NOT NULL DEFAULT '{}',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS candidates(
                user_id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS submissions(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_code TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                answers TEXT NOT NULL,
                result TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(test_code, user_id)
            );
        """)


def create_test(code, title):
    code = str(code)
    if not re.fullmatch(r"\d{4}", code):
        raise ValueError("Test kodi aynan 4 ta raqamdan iborat bo‘lishi kerak.")
    with conn() as connection:
        connection.execute("INSERT INTO tests(code,title) VALUES(?,?)", (code, title))


def set_key(code, key):
    with conn() as connection:
        cursor = connection.execute(
            "UPDATE tests SET answer_key=? WHERE code=?",
            (json.dumps(key, ensure_ascii=False), code),
        )
        if cursor.rowcount != 1:
            raise ValueError("Test kodi topilmadi.")


def test(code):
    with conn() as connection:
        return connection.execute("SELECT * FROM tests WHERE code=?", (code,)).fetchone()


def set_status(code, status):
    with conn() as connection:
        if status == "active":
            connection.execute("UPDATE tests SET status='closed' WHERE status='active' AND code<>?", (code,))
        cursor = connection.execute("UPDATE tests SET status=? WHERE code=?", (status, code))
        if cursor.rowcount != 1:
            raise ValueError("Test kodi topilmadi.")


def register(uid, name):
    with conn() as connection:
        connection.execute(
            "INSERT INTO candidates(user_id,full_name) VALUES(?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET full_name=excluded.full_name",
            (uid, name),
        )


def candidate(uid):
    with conn() as connection:
        return connection.execute("SELECT * FROM candidates WHERE user_id=?", (uid,)).fetchone()


def submitted(code, uid):
    with conn() as connection:
        return connection.execute(
            "SELECT 1 FROM submissions WHERE test_code=? AND user_id=?", (code, uid)
        ).fetchone() is not None


def save_submission(code, uid, answers, result):
    with conn() as connection:
        connection.execute(
            "INSERT INTO submissions(test_code,user_id,answers,result) VALUES(?,?,?,?)",
            (
                code,
                uid,
                json.dumps(answers, ensure_ascii=False),
                json.dumps(
                    {key: str(value) if key in ("test", "written", "final") else value
                     for key, value in result.items()},
                    ensure_ascii=False,
                ),
            ),
        )


def ranking(code):
    with conn() as connection:
        return connection.execute(
            "SELECT c.full_name,s.result FROM submissions s "
            "JOIN candidates c ON c.user_id=s.user_id WHERE s.test_code=?",
            (code,),
        ).fetchall()
