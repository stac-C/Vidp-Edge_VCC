"""Test de bout en bout sur une vraie vidéo MP4 synthétique avec vérité terrain."""
import json
import os
import random
from pathlib import Path

import jsonschema
import pytest

cv2 = pytest.importorskip("cv2")

from vidp_edge.detector import MotionDetector
from vidp_edge.evaluate import evaluate
from vidp_edge.pipeline import PipelineConfig, VideoPipeline
from vidp_edge.synth import make_test_video
from vidp_edge.video_probe import probe

SCHEMA = json.loads((Path(__file__).resolve().parents[2] / "schemas" / "event.json").read_text())


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    d = tmp_path_factory.mktemp("vid")
    video = str(d / "test.mp4")
    gt = make_test_video(video)
    events = []
    pipe = VideoPipeline(PipelineConfig(), MotionDetector(), str(d / "clips"), "edge-t", on_event=events.append)
    summary = pipe.run(video)
    return events, summary, gt, d


def test_events_follow_contract(result):
    events, *_ = result
    assert events
    for e in events:
        jsonschema.validate(e, SCHEMA)


def test_detection_quality_against_ground_truth(result):
    _, summary, gt, _ = result
    ev = evaluate(summary, gt)
    assert ev["detection_recall"] == 1.0           # les 4 objets sont trouvés
    assert ev["detection_precision"] == 1.0        # le scintillement de 0,2 s est filtré
    assert ev["detection_delay_s"]["max"] <= 1.0


def test_only_useful_episodes_are_selected_for_transfer(result):
    _, summary, gt, _ = result
    ev = evaluate(summary, gt)
    assert ev["selection_precision"] == 1.0        # l'objet minuscule C n'est pas transféré
    assert ev["selection_recall_useful"] == 1.0
    assert summary["n_selected"] == 3 and summary["n_episodes"] == 4


def test_clips_are_readable_and_include_preroll(result):
    _, summary, _, _ = result
    for ep in summary["episodes"]:
        info = probe(ep["path"])
        assert info["frames_read"] > 0
        assert info["duration_s"] >= (ep["end_s"] - ep["start_s"]) + 1.5   # épisode + pré-roll/post-roll


def test_less_data_to_transfer_than_source(result):
    _, summary, gt, _ = result
    ev = evaluate(summary, gt)
    assert ev["bytes_to_transfer"] < ev["bytes_source"]


def test_static_video_produces_nothing(tmp_path):
    import numpy as np
    path = str(tmp_path / "static.mp4")
    w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 15, (320, 180))
    rng = np.random.default_rng(0)
    base = rng.integers(60, 120, (180, 320, 3)).astype("uint8")
    for _ in range(300):
        w.write(np.clip(base + rng.normal(0, 2, base.shape), 0, 255).astype("uint8"))
    w.release()
    summary = VideoPipeline(PipelineConfig(), MotionDetector(), str(tmp_path / "c"), "edge-t").run(path)
    assert summary["n_episodes"] == 0
