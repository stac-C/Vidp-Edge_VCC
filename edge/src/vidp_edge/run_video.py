"""Exécute le pipeline sur une vidéo, sans Cloud ni buffer (outil de mise au point de Steve).

Usage : python -m vidp_edge.run_video video.mp4 [--gt video.gt.json] [--realtime] [--clip-dir out/clips] [--json resultats.json]
"""
import argparse
import json

from . import config as cfg
from .detector import MotionDetector
from .evaluate import evaluate
from .pipeline import PipelineConfig, VideoPipeline


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--gt")
    ap.add_argument("--realtime", action="store_true")
    ap.add_argument("--clip-dir", default="clips_out")
    ap.add_argument("--json")
    a = ap.parse_args()
    pc = PipelineConfig(process_fps=cfg.PROCESS_FPS, min_frames=cfg.MIN_FRAMES, gap_s=cfg.GAP_S, pre_roll_s=cfg.PRE_ROLL_S,
                        clip_width=cfg.CLIP_WIDTH, clip_min_conf=cfg.CLIP_MIN_CONF, max_episode_s=cfg.MAX_EPISODE_S,
                        realtime=a.realtime)
    pipe = VideoPipeline(pc, MotionDetector(min_area_ratio=cfg.MIN_AREA_RATIO), a.clip_dir, "edge-cli",
                         on_event=lambda e: print("EVENT", e["event_id"], "clip_required=%s" % e["clip_required"], flush=True))
    summary = pipe.run(a.video)
    result = {"summary": summary}
    if a.gt:
        result["evaluation"] = evaluate(summary, json.load(open(a.gt)))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if a.json:
        json.dump(result, open(a.json, "w"), indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
