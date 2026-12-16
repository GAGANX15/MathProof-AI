"""SQLite database layer for theorems, proof attempts, and evaluation results."""

import json
import sqlite3
from pathlib import Path
from typing import Any

from config import DB_PATH


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    """Create tables, apply lightweight migrations, and flag known historical formalization bugs."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS theorems (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_statement TEXT NOT NULL,
                formal_statement TEXT NOT NULL,
                domain TEXT NOT NULL,
                difficulty TEXT NOT NULL DEFAULT 'Basic',
                final_status TEXT NOT NULL,
                total_attempts INTEGER NOT NULL,
                execution_time REAL NOT NULL,
                mode TEXT NOT NULL DEFAULT 'Offline AI-assisted Proof Search',
                flag_note TEXT NOT NULL DEFAULT '',
                structured_explanation TEXT NOT NULL DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Safe column migration for existing databases
        existing_cols = {r["name"] for r in conn.execute("PRAGMA table_info(theorems)").fetchall()}
        if "difficulty" not in existing_cols:
            conn.execute("ALTER TABLE theorems ADD COLUMN difficulty TEXT NOT NULL DEFAULT 'Basic'")
        if "flag_note" not in existing_cols:
            conn.execute("ALTER TABLE theorems ADD COLUMN flag_note TEXT NOT NULL DEFAULT ''")
        if "structured_explanation" not in existing_cols:
            conn.execute("ALTER TABLE theorems ADD COLUMN structured_explanation TEXT NOT NULL DEFAULT ''")

        # Flag historical records where Real was silently replaced by Int or odd+odd matched even+even
        conn.execute(
            """
            UPDATE theorems
            SET flag_note = 'Historical Bug Flagged: Original statement requested Real numbers, but legacy formalizer silently substituted Int.'
            WHERE lower(original_statement) LIKE '%real%'
              AND formal_statement LIKE '%: Int%'
              AND flag_note = ''
            """
        )
        conn.execute(
            """
            UPDATE theorems
            SET flag_note = 'Historical Bug Flagged: Legacy template matched even+even instead of odd+odd.'
            WHERE lower(original_statement) LIKE '%odd%'
              AND formal_statement NOT LIKE '%2 * k + 1%'
              AND flag_note = ''
            """
        )
        conn.execute(
            """
            UPDATE theorems
            SET flag_note = 'Historical Bug Flagged: Legacy formalizer misparsed two-odd premise with even conclusion.'
            WHERE lower(original_statement) LIKE '%two odd%'
              AND formal_statement NOT LIKE '%2 * m + 1%'
              AND flag_note = ''
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS proof_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                theorem_id INTEGER NOT NULL,
                attempt_number INTEGER NOT NULL,
                strategy TEXT NOT NULL DEFAULT '',
                candidate_proof TEXT NOT NULL,
                verification_status TEXT NOT NULL,
                error_message TEXT NOT NULL DEFAULT '',
                verification_time REAL NOT NULL,
                FOREIGN KEY (theorem_id) REFERENCES theorems(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS evaluation_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                problem_id TEXT NOT NULL,
                theorem_name TEXT NOT NULL,
                dataset_split TEXT NOT NULL,
                difficulty TEXT NOT NULL DEFAULT 'Advanced',
                verification_status TEXT NOT NULL,
                attempts INTEGER NOT NULL,
                time_taken REAL NOT NULL,
                execution_mode TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        ev_cols = {r["name"] for r in conn.execute("PRAGMA table_info(evaluation_results)").fetchall()}
        if "difficulty" not in ev_cols:
            conn.execute("ALTER TABLE evaluation_results ADD COLUMN difficulty TEXT NOT NULL DEFAULT 'Advanced'")
        conn.commit()


def save_theorem_run(
    original_statement: str,
    formal_statement: str,
    domain: str,
    difficulty: str,
    final_status: str,
    total_attempts: int,
    execution_time: float,
    mode: str,
    attempts: list[dict[str, Any]],
    structured_explanation: dict[str, Any] | None = None,
    db_path: Path = DB_PATH,
) -> int:
    """Persist a theorem submission and all of its proof attempts."""
    init_db(db_path)
    expl_json = json.dumps(structured_explanation or {}, ensure_ascii=False)
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO theorems (
                original_statement, formal_statement, domain, difficulty,
                final_status, total_attempts, execution_time, mode, structured_explanation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                original_statement,
                formal_statement,
                domain,
                difficulty,
                final_status,
                total_attempts,
                execution_time,
                mode,
                expl_json,
            ),
        )
        theorem_id = int(cur.lastrowid)
        for att in attempts:
            conn.execute(
                """
                INSERT INTO proof_attempts (
                    theorem_id, attempt_number, strategy, candidate_proof,
                    verification_status, error_message, verification_time
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    theorem_id,
                    att.get("attempt_number", 1),
                    att.get("strategy", ""),
                    att.get("lean_code", att.get("candidate_tactics", "")),
                    att.get("status", "NOT VERIFIED"),
                    att.get("error_message", ""),
                    att.get("execution_time", 0.0),
                ),
            )
        conn.commit()
        return theorem_id


def get_history(limit: int = 50, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM theorems ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]


def get_theorem_detail(theorem_id: int, db_path: Path = DB_PATH) -> dict[str, Any] | None:
    init_db(db_path)
    with get_connection(db_path) as conn:
        thm = conn.execute("SELECT * FROM theorems WHERE id = ?", (theorem_id,)).fetchone()
        if not thm:
            return None
        attempts = conn.execute(
            "SELECT * FROM proof_attempts WHERE theorem_id = ? ORDER BY attempt_number ASC",
            (theorem_id,),
        ).fetchall()
        data = dict(thm)
        if data.get("structured_explanation"):
            try:
                data["structured_explanation"] = json.loads(data["structured_explanation"])
            except Exception:
                pass
        data["attempts"] = [dict(a) for a in attempts]
        return data


def get_dashboard_stats(db_path: Path = DB_PATH) -> dict[str, Any]:
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                COUNT(DISTINCT original_statement) AS unique_total,
                SUM(CASE WHEN final_status = 'VERIFIED' THEN 1 ELSE 0 END) AS verified,
                SUM(CASE WHEN final_status != 'VERIFIED' THEN 1 ELSE 0 END) AS failed,
                AVG(execution_time) AS avg_time
            FROM theorems
            """
        ).fetchone()
        total = int(row["total"] or 0)
        unique_total = int(row["unique_total"] or 0)
        verified = int(row["verified"] or 0)
        failed = int(row["failed"] or 0)
        avg_time = round(float(row["avg_time"] or 0.0), 3)
        success_rate = round((verified / total * 100.0), 1) if total > 0 else 0.0
        return {
            "total_submitted": total,
            "unique_submitted": unique_total,
            "verified_theorems": verified,
            "failed_theorems": failed,
            "success_rate": success_rate,
            "avg_verification_time": avg_time,
        }


def save_evaluation_results(results: list[dict[str, Any]], db_path: Path = DB_PATH) -> None:
    init_db(db_path)
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM evaluation_results")
        for r in results:
            conn.execute(
                """
                INSERT INTO evaluation_results (
                    problem_id, theorem_name, dataset_split, difficulty,
                    verification_status, attempts, time_taken, execution_mode
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    r["problem_id"],
                    r["theorem_name"],
                    r["dataset_split"],
                    r.get("difficulty", "Advanced"),
                    r["verification_status"],
                    r["attempts"],
                    r["time_taken"],
                    r["execution_mode"],
                ),
            )
        conn.commit()
