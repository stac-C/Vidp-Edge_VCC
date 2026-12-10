import json
import random
from pathlib import Path

import jsonschema

from vidp_edge.generator import make_event

SCHEMA = json.loads((Path(__file__).resolve().parents[2] / "schemas" / "event.json").read_text())


def test_events_follow_schema_and_are_unique():
    rng = random.Random(1)
    evs = [make_event(i, "edge-test", rng) for i in range(200)]
    for e in evs:
        jsonschema.validate(e, SCHEMA)
    assert len({e["event_id"] for e in evs}) == 200
