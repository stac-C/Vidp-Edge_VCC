r"""Balayage des réglages du pipeline Edge : précision, rappel, volume évité.

Usage (depuis le dossier edge) :
    $env:PYTHONPATH="src"
    python ..\experiments\sweep_reglages.py

Pour chaque fichier experiments/ground_truth/<nom>.gt.json, le script cherche
la vidéo videos/<nom>.* , lance le pipeline de l'équipe avec chaque combinaison
de réglages, puis écrit experiments/results/sweep.csv.
On fait varier UN réglage à la fois autour des valeurs par défaut.
"""
import csv
import json
import shutil
import tempfile
import time
from pathlib import Path

from vidp_edge import config as cfg
from vidp_edge.detector import MotionDetector
from vidp_edge.evaluate import evaluate
from vidp_edge.pipeline import PipelineConfig, VideoPipeline

RACINE = Path(__file__).resolve().parents[1]
GT_DIR = RACINE / "experiments" / "ground_truth"
SORTIE = RACINE / "experiments" / "results"

BASE = {
    "min_area_ratio": cfg.MIN_AREA_RATIO,
    "min_frames": cfg.MIN_FRAMES,
    "gap_s": cfg.GAP_S,
    "clip_min_conf": cfg.CLIP_MIN_CONF,
}
VARIATIONS = {
    "min_area_ratio": [BASE["min_area_ratio"] * k for k in (0.5, 2, 4)],
    "min_frames": [1, 2, 5],
    "gap_s": [0.5, 3.0],
    "clip_min_conf": [0.5, 0.9],
}


def jeux_de_test():
    jeux = []
    for gt_path in sorted(GT_DIR.glob("*.gt.json")):
        nom = gt_path.name[: -len(".gt.json")]
        videos = list((RACINE / "videos").glob(nom + ".*"))
        if not videos:
            print(f"  [ignoré] aucune vidéo trouvée pour {gt_path.name}")
            continue
        gt = json.loads(gt_path.read_text(encoding="utf-8-sig"))
        jeux.append((nom, videos[0], gt))
    return jeux


def configurations():
    confs = [("défaut", dict(BASE))]
    for param, valeurs in VARIATIONS.items():
        for v in valeurs:
            if v != BASE[param]:
                confs.append((f"{param}={v:g}", {**BASE, param: v}))
    return confs


def lancer(video, gt, p):
    pc = PipelineConfig(
        process_fps=cfg.PROCESS_FPS, min_frames=p["min_frames"], gap_s=p["gap_s"],
        pre_roll_s=cfg.PRE_ROLL_S, clip_width=cfg.CLIP_WIDTH,
        clip_min_conf=p["clip_min_conf"], max_episode_s=cfg.MAX_EPISODE_S,
    )
    tmp = tempfile.mkdtemp(prefix="sweep_")
    try:
        pipe = VideoPipeline(pc, MotionDetector(min_area_ratio=p["min_area_ratio"]),
                             tmp, "sweep")
        summary = pipe.run(str(video))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return summary, evaluate(summary, gt)


def main():
    jeux = jeux_de_test()
    if not jeux:
        raise SystemExit("Aucun couple vidéo + .gt.json trouvé.")
    confs = configurations()
    print(f"{len(jeux)} vidéo(s), {len(confs)} configuration(s)")
    lignes = []
    for i, (etiquette, p) in enumerate(confs, start=1):
        t0 = time.time()
        tp = n_det = n_gt = 0
        trouves = set()
        source = envoye = 0
        ms = []
        for nom, video, gt in jeux:
            summary, ev = lancer(video, gt, p)
            details = ev["details"]
            n_det += len(details)
            tp += sum(1 for d in details if d["matches"])
            for d in details:
                for m in d["matches"]:
                    trouves.add((nom, m))
            n_gt += ev["episodes_ground_truth"]
            source += ev["bytes_source"]
            envoye += ev["bytes_to_transfer"]
            ms.append(summary["detect_ms_mean"])
        precision = round(tp / n_det, 3) if n_det else ""
        rappel = round(len(trouves) / n_gt, 3) if n_gt else ""
        lignes.append({
            "reglage": etiquette,
            "min_area_ratio": round(p["min_area_ratio"], 6),
            "min_frames": p["min_frames"], "gap_s": p["gap_s"],
            "clip_min_conf": p["clip_min_conf"],
            "episodes_detectes": n_det, "episodes_verite": n_gt,
            "fausses_alertes": n_det - tp,
            "precision": precision, "rappel": rappel,
            "volume_evite_pct": round(100 * (1 - envoye / source), 1),
            "detect_ms_moyen": round(sum(ms) / len(ms), 2),
        })
        print(f"[{i}/{len(confs)}] {etiquette:<22} précision={precision} "
              f"rappel={rappel} volume évité={lignes[-1]['volume_evite_pct']} % "
              f"({time.time() - t0:.0f} s)")

    SORTIE.mkdir(parents=True, exist_ok=True)
    fichier = SORTIE / "sweep.csv"
    with open(fichier, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0].keys()))
        w.writeheader()
        w.writerows(lignes)
    print(f"\nTableau écrit dans {fichier}")


if __name__ == "__main__":
    main()
