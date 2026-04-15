from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "cyberwatch.db"


def utc_now() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat()


def dict_factory(cursor: sqlite3.Cursor, row: sqlite3.Row) -> dict[str, Any]:
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = dict_factory
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'SOC Analyst',
                created_at TEXT NOT NULL
            )
            """
        )
        ensure_user_schema(conn)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_code TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL,
                event_date TEXT NOT NULL,
                notes TEXT,
                created_by INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(created_by) REFERENCES users(id)
            )
            """
        )


def ensure_user_schema(conn: sqlite3.Connection) -> None:
    columns = conn.execute("PRAGMA table_info(users)").fetchall()
    column_names = {column["name"] for column in columns}
    if "username" not in column_names:
        conn.execute("ALTER TABLE users ADD COLUMN username TEXT")

    users_without_username = conn.execute(
        "SELECT id, email FROM users WHERE username IS NULL OR TRIM(username) = ''"
    ).fetchall()
    for user in users_without_username:
        fallback_username = build_unique_username(conn, user["email"].split("@")[0], user["id"])
        conn.execute("UPDATE users SET username = ? WHERE id = ?", (fallback_username, user["id"]))

    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username ON users(username)"
    )


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    salt_hex, digest_hex = password_hash.split("$", 1)
    salt = bytes.fromhex(salt_hex)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return secrets.compare_digest(digest.hex(), digest_hex)


def get_user_by_email(email: str) -> dict[str, Any] | None:
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()


def get_user_by_username(username: str) -> dict[str, Any] | None:
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM users WHERE LOWER(username) = ?",
            (username.strip().lower(),),
        ).fetchone()


def get_user_by_login(login: str) -> dict[str, Any] | None:
    normalized = login.strip().lower()
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM users WHERE email = ? OR LOWER(username) = ?",
            (normalized, normalized),
        ).fetchone()


def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def create_user(full_name: str, username: str, email: str, password: str) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO users (full_name, username, email, password_hash, role, created_at)
            VALUES (?, ?, ?, ?, 'SOC Analyst', ?)
            """,
            (
                full_name.strip(),
                username.strip().lower(),
                email.strip().lower(),
                hash_password(password),
                utc_now(),
            ),
        )
        return int(cursor.lastrowid)


def username_exists(username: str) -> bool:
    return get_user_by_username(username) is not None


def email_exists(email: str) -> bool:
    return get_user_by_email(email) is not None


def build_unique_username(conn: sqlite3.Connection, base_username: str, user_id: int | None = None) -> str:
    cleaned = "".join(ch for ch in base_username.lower() if ch.isalnum() or ch in {"_", "."}).strip("._")
    candidate_base = cleaned or f"user{user_id or ''}".strip()
    candidate = candidate_base
    counter = 1
    while True:
        existing = conn.execute(
            "SELECT id FROM users WHERE LOWER(username) = ?",
            (candidate.lower(),),
        ).fetchone()
        if not existing or (user_id is not None and existing["id"] == user_id):
            return candidate
        counter += 1
        candidate = f"{candidate_base}{counter}"


def create_incident(data: dict[str, Any], user_id: int) -> int:
    now = utc_now()
    case_code = build_case_code()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO incidents (
                case_code, title, description, category, severity, status,
                event_date, notes, created_by, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                case_code,
                data["title"].strip(),
                data["description"].strip(),
                data["category"],
                data["severity"],
                data["status"],
                data["event_date"],
                data.get("notes", "").strip(),
                user_id,
                now,
                now,
            ),
        )
        return int(cursor.lastrowid)


def update_incident(incident_id: int, data: dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE incidents
            SET title = ?, description = ?, category = ?, severity = ?, status = ?,
                event_date = ?, notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                data["title"].strip(),
                data["description"].strip(),
                data["category"],
                data["severity"],
                data["status"],
                data["event_date"],
                data.get("notes", "").strip(),
                utc_now(),
                incident_id,
            ),
        )


def delete_incident(incident_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM incidents WHERE id = ?", (incident_id,))


def get_incident(incident_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT incidents.*, users.full_name AS analyst_name
            FROM incidents
            JOIN users ON users.id = incidents.created_by
            WHERE incidents.id = ?
            """,
            (incident_id,),
        ).fetchone()


def list_incidents(
    q: str = "",
    severity: str = "",
    status: str = "",
    category: str = "",
) -> list[dict[str, Any]]:
    query = """
        SELECT incidents.*, users.full_name AS analyst_name
        FROM incidents
        JOIN users ON users.id = incidents.created_by
        WHERE 1 = 1
    """
    params: list[Any] = []

    if q:
        query += " AND (title LIKE ? OR case_code LIKE ? OR category LIKE ?)"
        wildcard = f"%{q.strip()}%"
        params.extend([wildcard, wildcard, wildcard])
    if severity:
        query += " AND severity = ?"
        params.append(severity)
    if status:
        query += " AND status = ?"
        params.append(status)
    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY datetime(updated_at) DESC, id DESC"

    with get_connection() as conn:
        return conn.execute(query, params).fetchall()


def incident_stats() -> dict[str, Any]:
    with get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) AS count FROM incidents").fetchone()["count"]
        critical = conn.execute(
            "SELECT COUNT(*) AS count FROM incidents WHERE severity = 'Critica'"
        ).fetchone()["count"]
        pending = conn.execute(
            "SELECT COUNT(*) AS count FROM incidents WHERE status != 'Resuelto'"
        ).fetchone()["count"]
        resolved = conn.execute(
            "SELECT COUNT(*) AS count FROM incidents WHERE status = 'Resuelto'"
        ).fetchone()["count"]
        recent = conn.execute(
            """
            SELECT incidents.*, users.full_name AS analyst_name
            FROM incidents
            JOIN users ON users.id = incidents.created_by
            ORDER BY datetime(updated_at) DESC, id DESC
            LIMIT 5
            """
        ).fetchall()
        by_severity = conn.execute(
            """
            SELECT severity, COUNT(*) AS total
            FROM incidents
            GROUP BY severity
            ORDER BY total DESC
            """
        ).fetchall()
        return {
            "total": total,
            "critical": critical,
            "pending": pending,
            "resolved": resolved,
            "recent": recent,
            "by_severity": by_severity,
        }


def user_stats(user_id: int) -> dict[str, int]:
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) AS count FROM incidents WHERE created_by = ?",
            (user_id,),
        ).fetchone()["count"]
        active = conn.execute(
            "SELECT COUNT(*) AS count FROM incidents WHERE created_by = ? AND status != 'Resuelto'",
            (user_id,),
        ).fetchone()["count"]
        resolved = conn.execute(
            "SELECT COUNT(*) AS count FROM incidents WHERE created_by = ? AND status = 'Resuelto'",
            (user_id,),
        ).fetchone()["count"]
        return {"total": total, "active": active, "resolved": resolved}


def build_case_code() -> str:
    date_prefix = datetime.utcnow().strftime("%y%m")
    with get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS count FROM incidents").fetchone()
        return f"CW-{date_prefix}-{row['count'] + 1:04d}"
