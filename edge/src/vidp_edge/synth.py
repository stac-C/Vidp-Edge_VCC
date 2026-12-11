"""Génère une vidéo de test avec vérité terrain (reproductible, graine fixe).

Contenu (40 s, 15 i/s, 640x360, bruit de capteur) :
  A  5.0 -  9.0 s  grand objet           -> utile
  B 15.0 - 17.5 s  grand objet           -> utile
  C 22.0 - 25.0 s  très petit objet      -> peu intéressant (ne doit PAS être transféré)
  D 31.0 - 37.0 s  grand objet           -> utile
  + un scintillement de 0,2 s à 28 s     -> faux positif à filtrer
Usage : python -m vidp_edge.synth sortie.mp4   (écrit aussi sortie.gt.json)
"""
import json
import sys

import cv2
import numpy as np

EPISODES = [
    {"label": "A", "start_s": 5.0, "end_s": 9.0, "w": 70, "h": 50, "y": 120, "useful": True},
    {"label": "B", "start_s": 15.0, "end_s": 17.5, "w": 70, "h": 50, "y": 200, "useful": True},
    {"label": "C", "start_s": 22.0, "end_s": 25.0, "w": 22, "h": 16, "y": 80, "useful": False},
    {"label": "D", "start_s": 31.0, "end_s": 37.0, "w": 90, "h": 60, "y": 150, "useful": True},
]
FLICKER = {"start_s": 28.0, "end_s": 28.2, "x": 300, "y": 40, "size": 40}


def make_test_video(path, seconds=40, fps=15, size=(640, 360), seed=7):
    W, H = size
    rng = np.random.default_rng(seed)
    grad = np.tile(np.linspace(70, 150, W, dtype=np.float32), (H, 1))
    texture = cv2.GaussianBlur(rng.normal(0, 12, (H, W)).astype(np.float32), (0, 0), 3)
    base = np.clip(grad + texture, 0, 255)
    base3 = np.dstack([base * 0.9, base, base * 1.05])
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
    if not writer.isOpened():
        raise RuntimeError("Encodeur mp4v indisponible")
    for i in range(int(seconds * fps)):
        t = i / fps
        frame = base3 + rng.normal(0, 2.0, base3.shape).astype(np.float32)   # bruit capteur
        for e in EPISODES:
            if e["start_s"] <= t < e["end_s"]:
                p = (t - e["start_s"]) / (e["end_s"] - e["start_s"])
                x = int(-e["w"] + (W + e["w"]) * p)
                x0, x1 = max(0, x), min(W, x + e["w"])
                if x1 > x0:
                    frame[e["y"]:e["y"] + e["h"], x0:x1] = (30, 40, 230)
        if FLICKER["start_s"] <= t < FLICKER["end_s"]:
            s = FLICKER["size"]
            frame[FLICKER["y"]:FLICKER["y"] + s, FLICKER["x"]:FLICKER["x"] + s] = 255
        writer.write(np.clip(frame, 0, 255).astype(np.uint8))
    writer.release()
    gt = {"video": path, "fps": fps, "episodes": [{k: e[k] for k in ("label", "start_s", "end_s", "useful")} for e in EPISODES],
          "distractors": [{"label": "flicker", **{k: FLICKER[k] for k in ("start_s", "end_s")}}]}
    with open(path.rsplit(".", 1)[0] + ".gt.json", "w", encoding="utf-8") as f:
        json.dump(gt, f, indent=2)
    return gt


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "test_video.mp4"
    make_test_video(out)
    print(f"écrit : {out} et {out.rsplit('.', 1)[0]}.gt.json")
