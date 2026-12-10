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
