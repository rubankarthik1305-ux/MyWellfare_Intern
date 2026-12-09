"""SQLite persistence for worker profiles and conversation history."""

import sqlite3
from pathlib import Path
from typing import Optional

from app.models.schemas import WorkerProfile


class SQLiteStore:
    """Lightweight SQLite repository for worker profiles and chat messages."""

    def __init__(self, database_url: str) -> None:
        db_path = database_url.replace("sqlite:///", "", 1)
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS worker_profiles (
                    session_id TEXT PRIMARY KEY,
                    name TEXT,
                    age INTEGER,
                    occupation TEXT,
                    trade_detail TEXT,
                    state TEXT,
                    city TEXT,
                    annual_income INTEGER,
                    has_eshram INTEGER,
                    preferred_language TEXT NOT NULL DEFAULT 'en',
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def get_profile(self, session_id: str) -> WorkerProfile:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM worker_profiles WHERE session_id = ?",
                (session_id,),
            ).fetchone()

        if row is None:
            profile = WorkerProfile(session_id=session_id)
            self.upsert_profile(profile)
            return profile

        return WorkerProfile(
            session_id=row["session_id"],
            name=row["name"],
            age=row["age"],
            occupation=row["occupation"],
            trade_detail=row["trade_detail"],
            state=row["state"],
            city=row["city"],
            annual_income=row["annual_income"],
            has_eshram=None if row["has_eshram"] is None else bool(row["has_eshram"]),
            preferred_language=row["preferred_language"] or "en",
        )

    def upsert_profile(self, profile: WorkerProfile) -> WorkerProfile:
        has_eshram_val: Optional[int] = (
            None if profile.has_eshram is None else int(profile.has_eshram)
        )
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO worker_profiles (
                    session_id, name, age, occupation, trade_detail,
                    state, city, annual_income, has_eshram, preferred_language, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(session_id) DO UPDATE SET
                    name = excluded.name,
                    age = excluded.age,
                    occupation = excluded.occupation,
                    trade_detail = excluded.trade_detail,
                    state = excluded.state,
                    city = excluded.city,
                    annual_income = excluded.annual_income,
                    has_eshram = excluded.has_eshram,
                    preferred_language = excluded.preferred_language,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    profile.session_id,
                    profile.name,
                    profile.age,
                    profile.occupation,
                    profile.trade_detail,
                    profile.state,
                    profile.city,
                    profile.annual_income,
                    has_eshram_val,
                    profile.preferred_language,
                ),
            )
        return profile

    def add_message(self, session_id: str, role: str, content: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO chat_messages (session_id, role, content) VALUES (?, ?, ?)",
                (session_id, role, content),
            )

    def get_recent_messages(self, session_id: str, limit: int = 6) -> list[dict[str, str]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT role, content FROM chat_messages
                WHERE session_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]
