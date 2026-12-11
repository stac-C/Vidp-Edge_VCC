"""Évaluation d'un passage du pipeline contre la vérité terrain (précision, rappel, délai, volume évité)."""
import json
import sys


def _overlap(a0, a1, b0, b1, tol):
    return max(a0, b0) <= min(a1, b1) + tol


def evaluate(summary: dict, gt: dict, tol_s: float = 0.5) -> dict:
    det, gts = summary["episodes"], gt["episodes"]
    matched_gt, details, tp_det = set(), [], 0
    for d in det:
        hit = [i for i, g in enumerate(gts) if _overlap(d["start_s"], d["end_s"], g["start_s"], g["end_s"], tol_s)]
        tp_det += 1 if hit else 0
        matched_gt.update(hit)
        details.append({"event_id": d["event_id"], "start_s": d["start_s"], "end_s": d["end_s"],
                        "clip_required": d["clip_required"], "matches": [gts[i]["label"] for i in hit]})
    useful = [i for i, g in enumerate(gts) if g["useful"]]
    sel = [d for d in details if d["clip_required"]]
    sel_ok = [d for d in sel if any(gts[i]["label"] in d["matches"] and gts[i]["useful"] for i in range(len(gts)))]
    useful_covered = [i for i in useful if any(gts[i]["label"] in d["matches"] for d in sel)]
    delays = []
    for i in matched_gt:
        starts = [d["start_s"] for d in det if _overlap(d["start_s"], d["end_s"], gts[i]["start_s"], gts[i]["end_s"], tol_s)]
        delays.append(round(min(starts) - gts[i]["start_s"], 2))
    sent = summary["events_bytes"] + summary["clips_bytes_selected"]
    out = {
        "episodes_detected": len(det), "episodes_ground_truth": len(gts),
        "detection_precision": round(tp_det / len(det), 3) if det else None,
        "detection_recall": round(len(matched_gt) / len(gts), 3) if gts else None,
        "selection_precision": round(len(sel_ok) / len(sel), 3) if sel else None,
        "selection_recall_useful": round(len(useful_covered) / len(useful), 3) if useful else None,
        "detection_delay_s": {"mean": round(sum(delays) / len(delays), 2) if delays else None, "max": max(delays) if delays else None},
        "bytes_source": summary["source_bytes"], "bytes_to_transfer": sent,
        "volume_avoided_pct": round(100 * (1 - sent / summary["source_bytes"]), 1) if summary["source_bytes"] else None,
        "details": details,
    }
    return out


if __name__ == "__main__":
    s, g = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
    print(json.dumps(evaluate(s, g), indent=2, ensure_ascii=False))
