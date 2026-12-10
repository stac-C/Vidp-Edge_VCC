"""Boucle Edge de la phase 1 : générer -> bufferiser -> envoyer (avec reprise après coupure)."""
import random
import signal
import threading
import time

from prometheus_client import Counter, Gauge, Histogram, start_http_server

from . import config as cfg
from .buffer import Buffer
from .generator import make_event
from .sender import Sender

GENERATED = Counter("edge_events_generated_total", "Événements produits par l'Edge")
ACKED = Counter("edge_events_acked_total", "Événements acquittés par le Cloud")
FAILURES = Counter("edge_send_failures_total", "Envois échoués (réseau ou Cloud indisponible)")
BACKLOG = Gauge("edge_backlog", "Événements en attente dans le buffer")
WAN_UP = Gauge("edge_wan_up", "1 si le dernier envoi a réussi, 0 sinon")
SEND_SECONDS = Histogram("edge_send_seconds", "Durée d'un envoi réussi",
                         buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5))


def producer(buf: Buffer, stop: threading.Event):
    rng = random.Random(cfg.SEED)
    interval, seq = 1.0 / cfg.EVENT_RATE, 0
    nxt = time.monotonic()
    while not stop.is_set():
        buf.add(make_event(seq, cfg.SOURCE_ID, rng))
        GENERATED.inc()
        seq += 1
        nxt += interval
        stop.wait(max(0.0, nxt - time.monotonic()))


def sender_loop(buf: Buffer, stop: threading.Event):
    sender = Sender(cfg.CLOUD_URL, cfg.SEND_TIMEOUT)
    fails = 0
    while not stop.is_set():
        batch = buf.next_batch(cfg.BATCH_SIZE)
        BACKLOG.set(buf.backlog())
        if not batch:
            stop.wait(0.02)  # sondage fréquent : n'ajoute que ~20 ms au délai mesuré
            continue
        for event_id, event in batch:
            if stop.is_set():
                return
            buf.mark_attempt(event_id)
            t0 = time.monotonic()
            if sender.send(event):
                SEND_SECONDS.observe(time.monotonic() - t0)
                buf.mark_acked(event_id)
                ACKED.inc()
                WAN_UP.set(1)
                fails = 0
            else:
                FAILURES.inc()
                WAN_UP.set(0)
                stop.wait(min(cfg.BACKOFF_MAX, cfg.BACKOFF_BASE * (2 ** fails)))
                fails += 1
                break  # on repart du plus ancien événement en attente (ordre conservé)


def main():
    buf = Buffer(cfg.BUFFER_DB)
    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    start_http_server(cfg.METRICS_PORT)
    print(f"[edge] source={cfg.SOURCE_ID} cloud={cfg.CLOUD_URL} rate={cfg.EVENT_RATE}/s", flush=True)
    threads = [threading.Thread(target=producer, args=(buf, stop), daemon=True),
               threading.Thread(target=sender_loop, args=(buf, stop), daemon=True)]
    for t in threads:
        t.start()
    while not stop.is_set():
        stop.wait(1)
    for t in threads:
        t.join(timeout=3)
    buf.close()


if __name__ == "__main__":
    main()
