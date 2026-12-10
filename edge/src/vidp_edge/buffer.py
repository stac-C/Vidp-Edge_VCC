"""Buffer local persistant (SQLite) : propriété de Divane (résilience et synchronisation).

États d'un événement : pending -> acked. Un événement n'est jamais supprimé avant accusé de réception.
La clé primaire event_id garantit qu'un même événement n'est jamais enregistré deux fois.
"""
import json
import sqlite3
import threading
import time


class Buffer:
    def __init__(self, path):
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=NORMAL")
        self._db.execute(
            """CREATE TABLE IF NOT EXISTS events(
                event_id TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                state TEXT NOT NULL DEFAULT 'pending',
                attempts INTEGER NOT NULL DEFAULT 0,
                created_ms INTEGER NOT NULL,
                acked_ms INTEGER)"""
        )
        self._db.execute("CREATE INDEX IF NOT EXISTS idx_state ON events(state, created_ms)")
        self._db.commit()

    def add(self, event: dict) -> bool:
        """Retourne True si l'événement est nouveau, False si son event_id existait déjà."""
        with self._lock:
            cur = self._db.execute(
                "INSERT OR IGNORE INTO events(event_id, payload, created_ms) VALUES (?,?,?)",
                (event["event_id"], json.dumps(event, separators=(",", ":")), int(time.time() * 1000)),
            )
            self._db.commit()
            return cur.rowcount == 1

    def next_batch(self, n: int):
        with self._lock:
            rows = self._db.execute(
                "SELECT event_id, payload FROM events WHERE state='pending' ORDER BY created_ms, rowid LIMIT ?",
                (n,),
            ).fetchall()
        return [(eid, json.loads(p)) for eid, p in rows]

    def mark_attempt(self, event_id: str):
        with self._lock:
            self._db.execute("UPDATE events SET attempts = attempts + 1 WHERE event_id=?", (event_id,))
            self._db.commit()

    def mark_acked(self, event_id: str):
        with self._lock:
            self._db.execute(
                "UPDATE events SET state='acked', acked_ms=? WHERE event_id=? AND state='pending'",
                (int(time.time() * 1000), event_id),
            )
            self._db.commit()

    def backlog(self) -> int:
        with self._lock:
            return self._db.execute("SELECT COUNT(*) FROM events WHERE state='pending'").fetchone()[0]

    def counts(self) -> dict:
        with self._lock:
            rows = self._db.execute("SELECT state, COUNT(*) FROM events GROUP BY state").fetchall()
        return {s: n for s, n in rows}

    def close(self):
        with self._lock:
            self._db.close()
