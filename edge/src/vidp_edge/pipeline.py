"""Pipeline vidéo Edge (propriété de Steve) : lecture -> détection -> épisode -> événement + extrait local.

Machine à états, sur les images ANALYSÉES (PROCESS_FPS) :
  idle -> candidate : une détection apparaît
  candidate -> idle : une image sans détection avant la confirmation (bruit filtré)
  candidate -> active : MIN_FRAMES détections consécutives -> l'ÉVÉNEMENT est émis immédiatement (faible latence)
                        et l'enregistrement de l'extrait commence (avec pré-roll tiré d'un tampon circulaire)
  active -> idle : aucune détection pendant GAP_S (post-roll), ou durée > MAX_EPISODE_S -> extrait finalisé

Trois flux de données distincts (cahier des charges) :
  1. vidéo source : reste en local, jamais modifiée
  2. métadonnées : événement JSON (schemas/event.json) -> buffer -> Cloud
  3. extraits sélectionnés : clip_required = True si la confiance de confirmation >= CLIP_MIN_CONF (transfert en phase 4)
"""
import json
import os
import time
from collections import deque
from dataclasses import dataclass

import cv2
from prometheus_client import Counter, Histogram

FRAMES_READ = Counter("edge_frames_read_total", "Images lues depuis la source")
FRAMES_ANALYZED = Counter("edge_frames_analyzed_total", "Images analysées par le détecteur")
EPISODES = Counter("edge_episodes_total", "Épisodes confirmés (événements émis)")
CLIPS_SELECTED = Counter("edge_clips_selected_total", "Extraits sélectionnés pour le transfert")
CLIP_BYTES = Counter("edge_clip_bytes_total", "Octets d'extraits enregistrés localement")
DETECT_SECONDS = Histogram("edge_detect_seconds", "Durée de détection par image analysée",
                           buckets=(0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.25, 0.5, 1))


@dataclass
class PipelineConfig:
    process_fps: float = 5.0
    min_frames: int = 3
    gap_s: float = 1.5
    pre_roll_s: float = 2.0
    clip_width: int = 640
    clip_min_conf: float = 0.75
    max_episode_s: float = 30.0
    realtime: bool = False


def open_capture(src):
    """src : chemin de fichier, index de webcam ("0"), ou URL (rtsp://, http://)."""
    if isinstance(src, str) and src.isdigit():
        src = int(src)
    return cv2.VideoCapture(src)


def _resize_to_width(frame, width):
    h, w = frame.shape[:2]
    if w <= width:
        return frame
    return cv2.resize(frame, (width, int(h * width / w)), interpolation=cv2.INTER_AREA)


class _Episode:
    def __init__(self, event, clip_path, start_ts, writer):
        self.event, self.clip_path, self.start_ts, self.writer = event, clip_path, start_ts, writer
        self.last_hit_ts = start_ts
        self.peak_conf = max((d["confidence"] for d in event["detections"]), default=0.0)
        self.frames = 0


class VideoPipeline:
    def __init__(self, cfg: PipelineConfig, detector, clip_dir, source_id, on_event=None,
                 now_ms=lambda: int(time.time() * 1000)):
        self.cfg, self.detector, self.clip_dir = cfg, detector, clip_dir
        self.source_id, self.on_event, self.now_ms = source_id, on_event, now_ms
        os.makedirs(clip_dir, exist_ok=True)

    # ------------------------------------------------------------------ run
    def run(self, src, video_id=None, loop=0, cap=None, stop=None):
        cfg = self.cfg
        cap = cap or open_capture(src)
        if not cap.isOpened():
            raise FileNotFoundError(f"Source vidéo illisible : {src}")
        live = (not isinstance(src, str)) or "://" in src or src.isdigit()
        video_id = video_id or (os.path.splitext(os.path.basename(str(src)))[0] if not live else "live")
        fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
        if not (1.0 <= fps <= 240.0):
            fps = 15.0 if live else 25.0
        step = max(1, round(fps / cfg.process_fps))
        ring = deque(maxlen=int((cfg.pre_roll_s + cfg.min_frames / cfg.process_fps) * fps) + 2)

        state, cand, ep, n_ep = "idle", [], None, 0
        episodes, events_bytes = [], 0
        stats = {"read": 0, "analyzed": 0, "detect_s": 0.0}
        wall0, mono0, idx = self.now_ms(), time.monotonic(), 0

        def finish(ep_, end_ts):
            ep_.writer.release()
            size = os.path.getsize(ep_.clip_path) if os.path.exists(ep_.clip_path) else 0
            CLIP_BYTES.inc(size)
            rec = {"event_id": ep_.event["event_id"], "clip_id": ep_.event["clip_id"], "video_id": video_id,
                   "start_s": round(ep_.start_ts, 3), "end_s": round(ep_.last_hit_ts, 3),
                   "clip_s": round(ep_.frames / fps, 2), "clip_bytes": size, "peak_conf": ep_.peak_conf,
                   "clip_required": ep_.event["clip_required"], "path": ep_.clip_path}
            episodes.append(rec)
            with open(os.path.join(self.clip_dir, "index.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

        t_start = time.monotonic()
        try:
            while not (stop is not None and stop.is_set()):
                ok, frame = cap.read()
                if not ok:
                    break
                ts = (time.monotonic() - mono0) if live else idx / fps
                if cfg.realtime and not live:
                    delay = mono0 + ts - time.monotonic()
                    if delay > 0:
                        time.sleep(delay)
                cap_ms = wall0 + int(ts * 1000) if (cfg.realtime and not live) else self.now_ms()
                stats["read"] += 1
                FRAMES_READ.inc()
                small = _resize_to_width(frame, cfg.clip_width)
                ring.append(small)
                just_started = False

                if idx % step == 0:
                    t0 = time.perf_counter()
                    dets = self.detector(frame)
                    dt = time.perf_counter() - t0
                    DETECT_SECONDS.observe(dt)
                    stats["analyzed"] += 1
                    stats["detect_s"] += dt
                    FRAMES_ANALYZED.inc()
                    hit = bool(dets)
                    if state == "idle":
                        if hit:
                            state, cand = "candidate", [(ts, cap_ms, dets)]
                    elif state == "candidate":
                        if hit:
                            cand.append((ts, cap_ms, dets))
                        else:
                            state, cand = "idle", []                      # bruit filtré
                        if state == "candidate" and len(cand) >= cfg.min_frames:
                            ep = self._start_episode(cand, video_id, loop, n_ep, ring, fps)
                            n_ep += 1
                            events_bytes += len(json.dumps(ep.event, separators=(",", ":")))
                            state, just_started = "active", True
                    elif state == "active" and hit:
                        ep.last_hit_ts = ts
                        ep.peak_conf = max(ep.peak_conf, max(d["confidence"] for d in dets))

                if state == "active":
                    if not just_started:
                        ep.writer.write(small)
                        ep.frames += 1
                    if (ts - ep.last_hit_ts >= cfg.gap_s) or (ts - ep.start_ts >= cfg.max_episode_s):
                        finish(ep, ts)
                        state, ep, cand = "idle", None, []
                idx += 1
            if state == "active" and ep is not None:
                finish(ep, ts)
        finally:
            if ep is not None and state == "active" and ep.writer.isOpened():
                ep.writer.release()
            cap.release()

        wall = time.monotonic() - t_start
        src_bytes = os.path.getsize(src) if (isinstance(src, str) and os.path.isfile(src)) else None
        sel = [e for e in episodes if e["clip_required"]]
        return {
            "video_id": video_id, "fps": fps, "frames_read": stats["read"], "frames_analyzed": stats["analyzed"],
            "wall_s": round(wall, 2), "proc_fps": round(stats["read"] / wall, 1) if wall else None,
            "detect_ms_mean": round(1000 * stats["detect_s"] / max(1, stats["analyzed"]), 2),
            "episodes": episodes, "n_episodes": len(episodes), "n_selected": len(sel),
            "source_bytes": src_bytes, "events_bytes": events_bytes,
            "clips_bytes_all": sum(e["clip_bytes"] for e in episodes),
            "clips_bytes_selected": sum(e["clip_bytes"] for e in sel),
        }

    # ------------------------------------------------------------ internals
    def _start_episode(self, cand, video_id, loop, n, ring, fps):
        cfg = self.cfg
        first_ts, first_cap_ms, _ = cand[0]
        last_dets = cand[-1][2]
        event_id = f"{self.source_id}-{video_id}-L{loop}-E{n:04d}"      # déterministe : un rejeu ne crée pas de doublon
        clip_id = f"clip-{event_id}"
        best = max(max(d["confidence"] for d in c[2]) for c in cand)
        event = {
            "event_id": event_id, "video_id": video_id, "source": self.source_id, "seq": n,
            "t_capture_ms": first_cap_ms, "t_edge_ms": self.now_ms(),
            "detections": last_dets, "clip_required": best >= cfg.clip_min_conf, "clip_id": clip_id,
        }
        if event["clip_required"]:
            CLIPS_SELECTED.inc()
        EPISODES.inc()
        path = os.path.join(self.clip_dir, f"{clip_id}.mp4")
        h, w = ring[-1].shape[:2]
        writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
        ep = _Episode(event, path, first_ts, writer)
        for fr in ring:                        # pré-roll + images de confirmation + image courante
            writer.write(fr)
            ep.frames += 1
        if self.on_event:
            self.on_event(event)
        return ep
