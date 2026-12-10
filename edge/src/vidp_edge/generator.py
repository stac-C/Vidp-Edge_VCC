"""Générateur d'événements factices (phase 1). Steve le remplacera par la vraie détection OpenCV (phase 2).

Le format respecte schemas/event.json. Une graine fixe rend la suite d'événements reproductible.
"""
import random
import time
import uuid

CLASSES = ["person", "car", "motorbike", "animal"]


def make_event(seq: int, source: str, rng: random.Random, video_id: str = "vid-demo", now_ms=None) -> dict:
    t_capture = now_ms if now_ms is not None else int(time.time() * 1000)
    detections = []
    for _ in range(rng.randint(1, 2)):
        detections.append({
            "class": rng.choice(CLASSES),
            "confidence": round(rng.uniform(0.5, 0.99), 2),
            "bbox": [rng.randint(0, 1200), rng.randint(0, 700), rng.randint(20, 300), rng.randint(20, 300)],
        })
    return {
        "event_id": f"{source}-{uuid.uuid4().hex[:12]}",
        "video_id": video_id,
        "source": source,
        "seq": seq,
        "t_capture_ms": t_capture,
        "t_edge_ms": int(time.time() * 1000),
        "detections": detections,
        "clip_required": any(d["confidence"] >= 0.8 for d in detections),
    }
