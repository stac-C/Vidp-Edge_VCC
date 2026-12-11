"""Logique de la machine à états, avec un détecteur scripté (aucune dépendance au contenu vidéo)."""
import os

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")

from vidp_edge.pipeline import PipelineConfig, VideoPipeline


class FakeCap:
    def __init__(self, n_frames, fps=10.0, size=(48, 64)):
        self.n, self.fps, self.size, self.i = n_frames, fps, size, 0

    def isOpened(self): return True
    def get(self, prop): return self.fps if prop == cv2.CAP_PROP_FPS else 0
    def release(self): pass

    def read(self):
        if self.i >= self.n:
            return False, None
        self.i += 1
        return True, np.zeros((*self.size, 3), dtype=np.uint8)


def run(tmp_path, hits, conf=0.9, **over):
    """hits : une valeur 0/1 par image ANALYSÉE (process_fps=5, fps=10 -> 1 image sur 2)."""
    cfg = PipelineConfig(process_fps=5, min_frames=3, gap_s=1.0, pre_roll_s=0.5, clip_width=64, **over)
    it = iter(hits)
    det = lambda frame: [{"class": "motion", "confidence": conf, "bbox": [1, 2, 3, 4]}] if next(it, 0) else []
    events = []
    pipe = VideoPipeline(cfg, det, str(tmp_path / "clips"), "edge-t", on_event=events.append)
    summary = pipe.run("fake.mp4", cap=FakeCap(len(hits) * 2 + 2), video_id="v")
    return events, summary


def test_isolated_hits_are_noise(tmp_path):
    events, s = run(tmp_path, [0, 1, 0, 1, 1, 0, 1, 0, 0, 0])
    assert events == [] and s["n_episodes"] == 0


def test_sustained_motion_emits_one_event_and_one_clip(tmp_path):
    events, s = run(tmp_path, [0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0])
    assert len(events) == 1 and s["n_episodes"] == 1
    ev = events[0]
    assert ev["event_id"] == "edge-t-v-L0-E0000" and ev["clip_id"] == "clip-edge-t-v-L0-E0000"
    assert os.path.getsize(s["episodes"][0]["path"]) > 0
    assert s["episodes"][0]["start_s"] < s["episodes"][0]["end_s"]


def test_short_gap_is_merged_into_one_episode(tmp_path):
    # 2 images sans détection = 0,4 s < gap_s (1,0 s) : même épisode
    events, s = run(tmp_path, [1, 1, 1, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0])
    assert len(events) == 1


def test_long_gap_creates_two_episodes(tmp_path):
    events, s = run(tmp_path, [1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0])
    assert len(events) == 2
    assert events[0]["event_id"] != events[1]["event_id"]


def test_selection_rule_uses_confidence(tmp_path):
    ev_hi, _ = run(tmp_path / "a", [1, 1, 1, 0, 0, 0, 0, 0, 0], conf=0.9, clip_min_conf=0.75)
    ev_lo, _ = run(tmp_path / "b", [1, 1, 1, 0, 0, 0, 0, 0, 0], conf=0.6, clip_min_conf=0.75)
    assert ev_hi[0]["clip_required"] is True and ev_lo[0]["clip_required"] is False


def test_max_episode_duration_splits(tmp_path):
    events, _ = run(tmp_path, [1] * 20, max_episode_s=2.0)
    assert len(events) >= 2


def test_event_ids_are_deterministic_across_runs(tmp_path):
    a, _ = run(tmp_path / "x", [1, 1, 1, 0, 0, 0, 0, 0, 0])
    b, _ = run(tmp_path / "y", [1, 1, 1, 0, 0, 0, 0, 0, 0])
    assert a[0]["event_id"] == b[0]["event_id"]      # un rejeu = mêmes ids -> dédupliqués par le Cloud
