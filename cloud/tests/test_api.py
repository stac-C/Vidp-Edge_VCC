import time

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def make(eid="evt-00000001", t=None):
    t = t or int(time.time() * 1000)
    return {"event_id": eid, "video_id": "vid-1", "source": "cam-01", "seq": 1,
            "t_capture_ms": t - 20, "t_edge_ms": t - 5,
            "detections": [{"class": "person", "confidence": 0.9, "bbox": [1, 2, 3, 4]}],
            "clip_required": True, "clip_id": "clip-evt-1"}


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_create_then_duplicate_is_idempotent():
    assert client.post("/events", json=make("evt-aaaaaaaa")).status_code == 201
    r = client.post("/events", json=make("evt-aaaaaaaa"))
    assert r.status_code == 200 and r.json()["status"] == "duplicate"
    assert client.get("/stats").json()["total_events"] == 1


def test_invalid_event_rejected():
    bad = make("evt-bbbbbbbb")
    bad["detections"][0]["confidence"] = 1.7
    assert client.post("/events", json=bad).status_code == 422
    extra = make("evt-cccccccc"); extra["inconnu"] = 1
    assert client.post("/events", json=extra).status_code == 422


def test_stats_and_list_and_metrics():
    client.post("/events", json=make("evt-dddddddd"))
    s = client.get("/stats").json()
    assert s["total_events"] >= 2 and s["edge_connected"] is True
    assert s["latency_ms"]["p50"] is not None
    assert client.get("/events?limit=1").json()[0]["detections"][0]["class"] == "person"
    assert client.get("/events?limit=1").json()[0]["clip_id"] == "clip-evt-1"
    assert s["latency_edge_to_cloud_ms"]["p95"] is not None
    assert "cloud_events_total" in client.get("/metrics").text
