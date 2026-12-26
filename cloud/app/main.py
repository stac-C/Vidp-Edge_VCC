"""API Cloud VidP-Edge (phase 1 : réception idempotente + statistiques + métriques).

- POST /events : 201 si nouvel événement, 200 si doublon (l'Edge traite les deux comme un accusé de réception).
- GET  /events : derniers événements reçus.
- GET  /stats  : total, percentiles de latence, état de connexion Edge.
- GET  /metrics: format Prometheus.
Phase ultérieure : SQLite -> PostgreSQL, ajout de l'envoi des extraits vers S3.
"""
import os
import sqlite3
import time
from contextlib import contextmanager

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, ConfigDict, Field

DB_PATH = os.getenv("DB_PATH", "cloud.db")
EDGE_TIMEOUT_S = float(os.getenv("EDGE_TIMEOUT_S", "10"))

EVENTS_TOTAL = Counter("cloud_events_total", "Événements nouveaux reçus")
DUPLICATES_TOTAL = Counter("cloud_duplicates_total", "Doublons détectés et ignorés")
LATENCY = Histogram(
    "cloud_event_latency_seconds",
    "Délai entre la capture et la disponibilité dans le Cloud",
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 60, 120, 300),
)


class Detection(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    cls: str = Field(alias="class")
    confidence: float = Field(ge=0, le=1)
    bbox: list[int] = Field(min_length=4, max_length=4)


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: str = Field(min_length=8)
    video_id: str = Field(min_length=1)
    source: str = Field(min_length=1)
    seq: int = Field(ge=0)
    t_capture_ms: int = Field(ge=0)
    t_edge_ms: int = Field(ge=0)
    detections: list[Detection]
    clip_required: bool
    clip_id: str | None = None


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH, timeout=2)
    conn.execute("PRAGMA busy_timeout=2000")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with db() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA busy_timeout=2000")
        c.execute(
            """CREATE TABLE IF NOT EXISTS events(
                event_id TEXT PRIMARY KEY, video_id TEXT, source TEXT, seq INTEGER,
                t_capture_ms INTEGER, t_edge_ms INTEGER, t_cloud_ms INTEGER, latency_ms INTEGER,
                clip_required INTEGER, payload TEXT)"""
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_cloud_time ON events(t_cloud_ms)")


init_db()
app = FastAPI(title="VidP-Edge Cloud API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])


def percentile(sorted_vals, p):
    if not sorted_vals:
        return None
    k = max(0, min(len(sorted_vals) - 1, int(round(p / 100 * len(sorted_vals) + 0.5)) - 1))
    return sorted_vals[k]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/events")
def post_event(ev: Event, response: Response):
    now_ms = int(time.time() * 1000)
    latency_ms = now_ms - ev.t_capture_ms
    with db() as c:
        cur = c.execute(
            "INSERT OR IGNORE INTO events VALUES (?,?,?,?,?,?,?,?,?,?)",
            (ev.event_id, ev.video_id, ev.source, ev.seq, ev.t_capture_ms, ev.t_edge_ms,
             now_ms, latency_ms, int(ev.clip_required), ev.model_dump_json(by_alias=True)),
        )
        created = cur.rowcount == 1
    if created:
        EVENTS_TOTAL.inc()
        LATENCY.observe(max(latency_ms, 0) / 1000)
        response.status_code = 201
        return {"status": "created", "event_id": ev.event_id}
    DUPLICATES_TOTAL.inc()
    response.status_code = 200
    return {"status": "duplicate", "event_id": ev.event_id}


@app.get("/events")
def list_events(limit: int = 50):
    limit = max(1, min(limit, 500))
    with db() as c:
        rows = c.execute(
            "SELECT event_id, video_id, source, seq, t_capture_ms, t_cloud_ms, latency_ms, clip_required, payload "
            "FROM events ORDER BY t_cloud_ms DESC, rowid DESC LIMIT ?", (limit,)).fetchall()
    import json
    return [
        {"event_id": r[0], "video_id": r[1], "source": r[2], "seq": r[3], "t_capture_ms": r[4],
         "t_cloud_ms": r[5], "latency_ms": r[6], "clip_required": bool(r[7]),
         "clip_id": json.loads(r[8]).get("clip_id"), "detections": json.loads(r[8])["detections"]}
        for r in rows
    ]


@app.get("/stats")
def stats():
    with db() as c:
        total = c.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        last = c.execute("SELECT MAX(t_cloud_ms) FROM events").fetchone()[0]
        lats = sorted(r[0] for r in c.execute(
            "SELECT latency_ms FROM events ORDER BY t_cloud_ms DESC LIMIT 10000"))
        wan = sorted(r[0] for r in c.execute(
            "SELECT t_cloud_ms - t_edge_ms FROM events ORDER BY t_cloud_ms DESC LIMIT 10000"))
    now_ms = int(time.time() * 1000)
    return {
        "total_events": total,
        "last_event_ms": last,
        "edge_connected": bool(last and (now_ms - last) / 1000 < EDGE_TIMEOUT_S),
        "latency_ms": {"p50": percentile(lats, 50), "p95": percentile(lats, 95),
                       "p99": percentile(lats, 99), "max": lats[-1] if lats else None},
        # délai entre la fin du traitement Edge et la disponibilité Cloud (isole réseau + Cloud du traitement Edge)
        "latency_edge_to_cloud_ms": {"p50": percentile(wan, 50), "p95": percentile(wan, 95),
                                     "p99": percentile(wan, 99), "max": wan[-1] if wan else None},
    }


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
