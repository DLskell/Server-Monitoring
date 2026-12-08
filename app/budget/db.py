import sqlite3
from datetime import date
from pathlib import Path

from .models import Month, Transaction

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "budget.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS months (
    id INTEGER PRIMARY KEY,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    budget_food REAL NOT NULL,
    budget_pocket REAL NOT NULL,
    carry_food REAL NOT NULL DEFAULT 0,
    carry_pocket REAL NOT NULL DEFAULT 0,
    meals_per_day INTEGER NOT NULL DEFAULT 2,
    UNIQUE(year, month)
);
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY,
    month_id INTEGER NOT NULL REFERENCES months(id) ON DELETE CASCADE,
    envelope TEXT NOT NULL CHECK(envelope IN ('food', 'pocket')),
    category TEXT NOT NULL DEFAULT '',
    label TEXT NOT NULL DEFAULT '',
    amount REAL NOT NULL,
    day TEXT NOT NULL,
    is_supplement INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS subscriptions (
    id INTEGER PRIMARY KEY,
    label TEXT NOT NULL,
    amount REAL NOT NULL,
    billing_day INTEGER NOT NULL,
    envelope INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS day_overrides (
    month_id INTEGER NOT NULL REFERENCES months(id) ON DELETE CASCADE,
    day TEXT NOT NULL,
    meals INTEGER NOT NULL,
    PRIMARY KEY(month_id, day)
);
"""

def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript("PRAGMA foreign_keys = ON")
    return conn

def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(SCHEMA)

def _month(row) -> Month:
    return Month(**dict(row))

def create_month(year: int, month: int) -> Month:
    """Crée un mois en copiant le budget du mois le plus récent (sinon 300/50)."""
    with get_conn() as conn:
        prev = conn.execute(
            "SELECT * FROM months ORDER BY year DESC, month DESC LIMIT 1"
        ).fetchone()
        food = prev["budget_food"] if prev else 300
        pocket = prev["budget_pocket"] if prev else 50
        meals = prev["meals_per_day"] if prev else 2
        cur = conn.execute(
            "INSERT INTO months (year, month, budget_food, budget_pocket, meals_per_day) "
            "VALUES (?, ?, ?, ?, ?)",
            (year, month, food, pocket, meals),
        )
        row = conn.execute("SELECT * FROM months WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _month(row)

def get_month(month_id: int) -> Month | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM months WHERE id = ?", (month_id,)).fetchone()
        return _month(row) if row else None


def list_transactions(month_id: int) -> list[Transaction]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM transactions WHERE month_id = ? ORDER BY day, id", (month_id,)
        ).fetchall()
    return [
        Transaction(
            id=r["id"], month_id=r["month_id"], envelope=r["envelope"],
            category=r["category"], label=r["label"], amount=r["amount"],
            day=date.fromisoformat(r["day"]), is_supplement=bool(r["is_supplement"]),
        )
        for r in rows
    ]


def get_overrides(month_id: int) -> dict[date, int]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT day, meals FROM day_overrides WHERE month_id = ?", (month_id,)
        ).fetchall()
    return {date.fromisoformat(r["day"]): r["meals"] for r in rows}