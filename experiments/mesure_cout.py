r"""Mesure le CPU et la mémoire du pipeline Edge sur une vidéo.

Le pipeline (python -m vidp_edge.run_video) est lancé comme un processus, puis
échantillonné toutes les 0,5 s avec psutil. Sous Windows, la mémoire relevée est
le « working set » du processus (c'est la WSS de la feuille de route).

Usage (depuis la racine du dépôt, environnement virtuel actif) :
    pip install psutil
    python experiments\mesure_cout.py videos\vid-0004.mp4
Option --rapide : sans --realtime (traitement à pleine vitesse).
"""
import csv
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psutil

RACINE = Path(__file__).resolve().parents[1]
EDGE = RACINE / "edge"
SORTIE = RACINE / "experiments" / "results"
PERIODE_S = 0.5


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    video = Path(args[0]).resolve()
    if not video.exists():
        raise SystemExit(f"Vidéo introuvable : {video}")
    realtime = "--rapide" not in sys.argv

    tmp = tempfile.mkdtemp(prefix="cout_")
    journal = Path(tmp) / "sortie.log"
    cmd = [sys.executable, "-m", "vidp_edge.run_video", str(video),
           "--clip-dir", str(Path(tmp) / "clips")]
    if realtime:
        cmd.append("--realtime")
    env = {**os.environ, "PYTHONPATH": str(EDGE / "src")}

    lignes = []
    t0 = time.time()
    with open(journal, "w", encoding="utf-8") as log:
        proc = subprocess.Popen(cmd, cwd=EDGE, env=env, stdout=log, stderr=subprocess.STDOUT)
        p = psutil.Process(proc.pid)
        suivis = {}  # processus déjà observés : cpu_percent a besoin d'un relevé précédent
        while proc.poll() is None:
            time.sleep(PERIODE_S)
            try:
                arbre = [p] + p.children(recursive=True)
            except psutil.NoSuchProcess:
                break
            cpu = 0.0
            mem = 0.0
            for q in arbre:
                try:
                    if q.pid not in suivis:
                        suivis[q.pid] = q
                        q.cpu_percent(None)  # amorçage : le 1er relevé d'un processus vaut 0
                        mem += q.memory_info().rss / 1024 ** 2
                        continue
                    obj = suivis[q.pid]
                    cpu += obj.cpu_percent(None)
                    mem += obj.memory_info().rss / 1024 ** 2
                except psutil.NoSuchProcess:
                    continue
            lignes.append((round(time.time() - t0, 1), round(cpu, 1), round(mem, 1)))
    proc.wait()  # récupère le code de sortie, même si le processus s'est terminé entre deux relevés
    duree = time.time() - t0

    if proc.returncode != 0:
        print(f"Le pipeline a échoué (code de sortie {proc.returncode}). Dernières lignes du journal :")
        print("\n".join(journal.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]))
        shutil.rmtree(tmp, ignore_errors=True)
        raise SystemExit(1)
    shutil.rmtree(tmp, ignore_errors=True)
    if not lignes:
        raise SystemExit("Aucun relevé : le pipeline s'est terminé trop vite.")

    SORTIE.mkdir(parents=True, exist_ok=True)
    fichier = SORTIE / f"cout_{video.stem}.csv"
    with open(fichier, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t_s", "cpu_pct", "mem_mio"])
        w.writerows(lignes)

    cpu = [l[1] for l in lignes]
    mem = [l[2] for l in lignes]
    print(f"Vidéo : {video.name} | mode {'temps réel' if realtime else 'pleine vitesse'}"
          f" | durée du traitement {duree:.1f} s | {psutil.cpu_count(logical=True)} cœurs logiques")
    print(f"Relevés : {len(lignes)} (un toutes les {PERIODE_S} s)")
    print(f"CPU (100 % = 1 cœur) : moyenne {statistics.mean(cpu):.1f} %, maximum {max(cpu):.1f} %")
    print(f"Mémoire : moyenne {statistics.mean(mem):.1f} Mio, maximum {max(mem):.1f} Mio")
    print(f"Détail écrit dans {fichier}")


if __name__ == "__main__":
    main()
