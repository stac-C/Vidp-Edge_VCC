"""Configuration de l'Edge : tout passe par des variables d'environnement (aucun secret dans le code)."""
import os
import socket


def _f(name, default):
    return float(os.getenv(name, default))


CLOUD_URL = os.getenv("CLOUD_URL", "http://localhost:8000").rstrip("/")
BUFFER_DB = os.getenv("BUFFER_DB", "buffer.db")
SOURCE_ID = os.getenv("SOURCE_ID", f"edge-{socket.gethostname()}")
EVENT_RATE = _f("EVENT_RATE", "2")            # événements générés par seconde (phase 1 : factices)
SEND_TIMEOUT = _f("SEND_TIMEOUT", "2.0")      # secondes avant d'abandonner un envoi
BACKOFF_BASE = _f("BACKOFF_BASE", "0.5")      # reprise : 0,5 s puis x2 jusqu'au plafond
BACKOFF_MAX = _f("BACKOFF_MAX", "5.0")
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "50"))
METRICS_PORT = int(os.getenv("METRICS_PORT", "9100"))
SEED = int(os.getenv("SEED", "42"))           # graine fixe : expériences reproductibles

# ---- Phase 2 : source vidéo réelle (propriété de Steve) ----
SOURCE_MODE = os.getenv("SOURCE_MODE", "synthetic")      # synthetic (phase 1) | video (MP4 ou caméra)
VIDEO_DIR = os.getenv("VIDEO_DIR", "/videos")
CAMERA_SOURCE = os.getenv("CAMERA_SOURCE", "")           # "0" (webcam locale), ou URL rtsp:// / http:// (caméra IP)
CLIP_DIR = os.getenv("CLIP_DIR", "clips")
REALTIME = os.getenv("REALTIME", "1") == "1"             # fichiers : rejouer au rythme de la vidéo
LOOP = os.getenv("LOOP", "1") == "1"                     # rejouer les fichiers en boucle (démos)
PROCESS_FPS = _f("PROCESS_FPS", "5")                     # images analysées par seconde
MIN_FRAMES = int(os.getenv("MIN_FRAMES", "3"))           # confirmations consécutives avant d'émettre un événement
GAP_S = _f("GAP_S", "1.5")                               # silence qui termine un épisode (= post-roll de l'extrait)
PRE_ROLL_S = _f("PRE_ROLL_S", "2.0")
CLIP_WIDTH = int(os.getenv("CLIP_WIDTH", "640"))         # largeur des extraits (réduit le volume transféré)
CLIP_MIN_CONF = _f("CLIP_MIN_CONF", "0.75")              # seuil de sélection pour le transfert
MIN_AREA_RATIO = _f("MIN_AREA_RATIO", "0.002")           # surface minimale d'un mouvement (part de l'image)
MAX_EPISODE_S = _f("MAX_EPISODE_S", "30")
