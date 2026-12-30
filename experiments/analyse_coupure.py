"""Analyse les données brutes du test de coupure WAN (scénario D).

Usage, depuis la racine du dépôt :
    pip install matplotlib
    python experiments/analyse_coupure.py
Lit experiments/results/coupure_2min.csv, affiche les résultats et trace la courbe du rapport.
"""
import csv
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

RACINE = Path(__file__).resolve().parents[1]
SOURCE = RACINE / "experiments" / "results" / "coupure_2min.csv"
FIGURE = RACINE / "docs" / "rapport" / "captures" / "coupure-courbes.png"
TZ = timezone(timedelta(hours=1))  # heure de Douala
SEUIL_RETARD_MS = 1000


def percentile(valeurs, p):
    """Percentile au rang le plus proche."""
    v = sorted(valeurs)
    return v[max(0, math.ceil(p / 100 * len(v)) - 1)]


def heure(ms):
    return datetime.fromtimestamp(ms / 1000, TZ)


with open(SOURCE, newline="", encoding="utf-8") as f:
    ev = [{k: (v if k == "event_id" else int(v)) for k, v in ligne.items()} for ligne in csv.DictReader(f)]

attendus = ev[-1]["seq"] - ev[0]["seq"] + 1
retard = [e for e in ev if e["latency_ms"] > SEUIL_RETARD_MS]
debut, fin = retard[0]["seq"], retard[-1]["seq"]
print(f"Événements attendus : {attendus} | reçus : {len(ev)} | pertes : {attendus - len({e['seq'] for e in ev})}"
      f" | doublons en base : {len(ev) - len({e['event_id'] for e in ev})}")
for nom, lot in (("Avant la coupure", [e for e in ev if e["seq"] < debut]),
                 ("Retardés par la coupure", retard),
                 ("Après", [e for e in ev if e["seq"] > fin])):
    lat = [e["latency_ms"] for e in lot]
    print(f"{nom} : n={len(lat)} p50={percentile(lat, 50)} p95={percentile(lat, 95)}"
          f" p99={percentile(lat, 99)} max={max(lat)} ms")
print(f"Rattrapage : {(retard[-1]['t_cloud_ms'] - retard[0]['t_cloud_ms']) / 1000:.1f} s"
      f" ({heure(retard[0]['t_cloud_ms']):%H:%M:%S} -> {heure(retard[-1]['t_cloud_ms']):%H:%M:%S})")

# Backlog reconstruit : événements déjà capturés mais pas encore reçus par le Cloud.
marques = sorted([(e["t_capture_ms"], 1) for e in ev] + [(e["t_cloud_ms"], -1) for e in ev])
t, backlog, n = [], [], 0
for ms, delta in marques:
    n += delta
    t.append(heure(ms))
    backlog.append(n)
print(f"Backlog maximal reconstruit : {max(backlog)}")

plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#c9c8c2", "text.color": "#26251f",
                     "axes.labelcolor": "#55534b", "xtick.color": "#55534b", "ytick.color": "#55534b"})
fig, axes = plt.subplots(2, 1, figsize=(10, 6.4), sharex=True, layout="constrained")
g, d = heure(retard[0]["t_capture_ms"]), heure(retard[0]["t_cloud_ms"])
axes[0].step(t, backlog, where="post", color="#2a78d6", lw=2)
axes[0].set_title("Événements en attente (backlog)", loc="left", fontweight="bold", fontsize=12)
axes[1].plot([heure(e["t_capture_ms"]) for e in ev], [e["latency_ms"] / 1000 for e in ev], color="#2a78d6", lw=2)
axes[1].set_title("Latence de chaque événement, selon son heure de capture (secondes)", loc="left",
                  fontweight="bold", fontsize=12)
for ax in axes:
    ax.axvspan(g, d, color="#ecebe5", lw=0, zorder=0)
    ax.grid(axis="y", color="#e4e3dd", lw=0.8)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0)
    ax.set_ylim(bottom=0)
axes[0].set_ylim(0, max(backlog) * 1.2)
axes[0].text(g + (d - g) / 2, max(backlog) * 1.08, "WAN coupé", ha="center", color="#55534b")
axes[0].annotate(f"{max(backlog)} en attente", (d, max(backlog)), xytext=(10, -4), textcoords="offset points")
axes[1].annotate(f"{max(e['latency_ms'] for e in ev) / 1000:.0f} s au maximum",
                 (g, max(e["latency_ms"] for e in ev) / 1000), xytext=(-10, -4), textcoords="offset points", ha="right")
axes[1].set_xlim(g - timedelta(minutes=2), d + timedelta(minutes=2))
axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=TZ))
axes[1].xaxis.set_major_locator(mdates.MinuteLocator(tz=TZ))
fig.savefig(FIGURE, dpi=150)
print(f"Courbe : {FIGURE.relative_to(RACINE)}")
