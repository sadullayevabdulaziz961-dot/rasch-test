import os
import re
import sqlite3
import json
from contextlib import contextmanager

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB = os.getenv("DATABASE_PATH", "bot.sqlite3")

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:
    psycopg = None
    dict_row = None

if DATABASE_URL and psycopg is None:
    raise RuntimeError("DATABASE_URL berilgan, lekin psycopg o‘rnatilmagan.")

IntegrityError = psycopg.IntegrityError if DATABASE_URL else sqlite3.IntegrityError


@contextmanager
def conn():
    if DATABASE_URL:
        connection = psycopg.connect(DATABASE_URL, row_factory=dict_row)
    else:
        connection = sqlite3.connect(DB, timeout=30)
        connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def execute(connection, sql, params=()):
    if DATABASE_URL:
        sql = sql.replace("?", "%s")
    return connection.execute(sql, params)


def init():
    if DATABASE_URL:
        statements = [
            """CREATE TABLE IF NOT EXISTS tests(
                code TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'draft',
                answer_key TEXT NOT NULL DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""",
            """CREATE TABLE IF NOT EXISTS candidates(
                user_id BIGINT PRIMARY KEY,
                full_name TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS submissions(
                id BIGSERIAL PRIMARY KEY,
                test_code TEXT NOT NULL,
                user_id BIGINT NOT NULL,
                answers TEXT NOT NULL,
                result TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(test_code, user_id)
            )""",
        ]
    else:
        statements = [
            """CREATE TABLE IF NOT EXISTS tests(
                code TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'draft',
                answer_key TEXT NOT NULL DEFAULT '{}',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )""",
            """CREATE TABLE IF NOT EXISTS candidates(
                user_id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL
            )""",
            """CREATE TABLE IF NOT EXISTS submissions(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_code TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                answers TEXT NOT NULL,
                result TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(test_code, user_id)
            )""",
        ]
    with conn() as connection:
        for statement in statements:
            execute(connection, statement)
        if DATABASE_URL:
            execute(connection, "ALTER TABLE submissions ADD COLUMN IF NOT EXISTS reviewed BOOLEAN NOT NULL DEFAULT FALSE")
            execute(connection, "ALTER TABLE tests ADD COLUMN IF NOT EXISTS exported BOOLEAN NOT NULL DEFAULT FALSE")
        else:
            submission_columns = {row["name"] for row in execute(connection, "PRAGMA table_info(submissions)").fetchall()}
            test_columns = {row["name"] for row in execute(connection, "PRAGMA table_info(tests)").fetchall()}
            if "reviewed" not in submission_columns:
                execute(connection, "ALTER TABLE submissions ADD COLUMN reviewed INTEGER NOT NULL DEFAULT 0")
            if "exported" not in test_columns:
                execute(connection, "ALTER TABLE tests ADD COLUMN exported INTEGER NOT NULL DEFAULT 0")


def create_test(code, title):
    code = str(code)
    if not re.fullmatch(r"\d{4}", code):
        raise ValueError("Test kodi aynan 4 ta raqamdan iborat bo‘lishi kerak.")
    with conn() as connection:
        execute(connection, "INSERT INTO tests(code,title) VALUES(?,?)", (code, title))


def set_key(code, key):
    with conn() as connection:
        cursor = execute(
            connection,
            "UPDATE tests SET answer_key=? WHERE code=?",
            (json.dumps(key, ensure_ascii=False), code),
        )
        if cursor.rowcount != 1:
            raise ValueError("Test kodi topilmadi.")


def test(code):
    with conn() as connection:
        return execute(connection, "SELECT * FROM tests WHERE code=?", (code,)).fetchone()


def set_status(code, status):
    with conn() as connection:
        if status == "active":
            execute(connection, "UPDATE tests SET status='closed' WHERE status='active' AND code<>?", (code,))
        cursor = execute(connection, "UPDATE tests SET status=? WHERE code=?", (status, code))
        if cursor.rowcount != 1:
            raise ValueError("Test kodi topilmadi.")


def register(uid, name):
    with conn() as connection:
        execute(
            connection,
            "INSERT INTO candidates(user_id,full_name) VALUES(?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET full_name=excluded.full_name",
            (uid, name),
        )


def candidate(uid):
    with conn() as connection:
        return execute(connection, "SELECT * FROM candidates WHERE user_id=?", (uid,)).fetchone()


def submitted(code, uid):
    with conn() as connection:
        return execute(
            connection,
            "SELECT 1 FROM submissions WHERE test_code=? AND user_id=?", (code, uid)
        ).fetchone() is not None


def save_submission(code, uid, answers, result):
    with conn() as connection:
        execute(
            connection,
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


def submissions_for_scoring(code):
    with conn() as connection:
        rows = execute(
            connection,
            "SELECT user_id, answers FROM submissions WHERE test_code=? ORDER BY id",
            (code,),
        ).fetchall()
    return [
        {
            "user_id": row["user_id"],
            "answers": json.loads(row["answers"]) if isinstance(row["answers"], str) else row["answers"],
        }
        for row in rows
    ]


def update_submission_results(code, results):
    with conn() as connection:
        for uid, result in results.items():
            execute(
                connection,
                "UPDATE submissions SET result=? WHERE test_code=? AND user_id=?",
                (json.dumps(result, ensure_ascii=False), code, uid),
            )


def ranking(code):
    with conn() as connection:
        return execute(
            connection,
            "SELECT s.user_id,c.full_name,s.answers,s.result FROM submissions s "
            "JOIN candidates c ON c.user_id=s.user_id WHERE s.test_code=?",
            (code,),
        ).fetchall()


def submission_for_review(code, uid):
    with conn() as connection:
        return execute(
            connection,
            "SELECT answers, result FROM submissions WHERE test_code=? AND user_id=?",
            (code, uid),
        ).fetchone()


def _cleanup_if_ready(connection, code):
    test_row = execute(connection, "SELECT status, exported FROM tests WHERE code=?", (code,)).fetchone()
    if not test_row or test_row["status"] != "closed" or not test_row["exported"]:
        return False
    counts = execute(
        connection,
        "SELECT COUNT(*) AS total, COALESCE(SUM(CASE WHEN reviewed THEN 1 ELSE 0 END),0) AS reviewed "
        "FROM submissions WHERE test_code=?",
        (code,),
    ).fetchone()
    if counts["total"] != counts["reviewed"]:
        return False
    execute(connection, "DELETE FROM submissions WHERE test_code=?", (code,))
    # Candidate profiles are shared across tests; keep them for future registrations.
    execute(connection, "DELETE FROM tests WHERE code=?", (code,))
    return True


def mark_exported(code):
    with conn() as connection:
        cursor = execute(connection, "UPDATE tests SET exported=TRUE WHERE code=?", (code,))
        if cursor.rowcount != 1:
            raise ValueError("Test kodi topilmadi.")
        return _cleanup_if_ready(connection, code)


def mark_reviewed(code, uid):
    with conn() as connection:
        cursor = execute(
            connection,
            "UPDATE submissions SET reviewed=TRUE WHERE test_code=? AND user_id=?",
            (code, uid),
        )
        if cursor.rowcount != 1:
            raise ValueError("Bu test uchun topshirilgan javob topilmadi.")
        return _cleanup_if_ready(connection, code)
