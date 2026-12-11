# VidP-Edge — Pipeline vidéo adaptatif Edge–Cloud

Traitement vidéo local (Edge), transfert sélectif vers le Cloud (AWS), reprise après coupure du WAN.
Dépôt de démarrage de la **phase 1** : un événement factice traverse tout le circuit `Edge → (WAN simulé) → API Cloud → page web`, avec monitoring.

```
edge (générateur + buffer SQLite + envoi avec reprise) ──► toxiproxy (WAN simulé) ──► cloud-api (FastAPI + SQLite)
        │ métriques :9100                                                                 │ métriques /metrics
        └───────────────────────────────► prometheus :9090 ──► grafana :3001             └──► web :3000
```

## Prérequis (tous les membres)
Windows 10/11 · **Docker Desktop (backend WSL2)** · Git · Python 3.11 · VS Code.

## Démarrer
```bash
git clone <url-du-depot> && cd vidp-edge
docker compose up -d --build
bash scripts/smoke_test.sh        # doit afficher SUCCES
```
| Service | URL |
|---|---|
| Dashboard (squelette) | http://localhost:3000 |
| API Cloud (doc interactive) | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Grafana (admin / admin, local) | http://localhost:3001 → dossier *VidP-Edge* |

## Perturber le WAN
```bash
bash scripts/wan.sh cut          # coupure
bash scripts/wan.sh restore      # rétablissement
bash scripts/wan.sh delay 100    # +100 ms
bash scripts/wan.sh limit 5      # 5 Mbit/s montant
bash scripts/wan.sh reset
CUT_SECONDS=120 bash scripts/resilience_check.sh   # scénario « coupure 2 min » automatisé
```
Pendant une coupure, `edge_backlog` monte dans Grafana ; au rétablissement il se vide, sans doublon côté Cloud.

## Tests unitaires (hors Docker)
```bash
cd edge  && pip install -r requirements-dev.txt && PYTHONPATH=src python -m pytest -q
cd ../cloud && pip install -r requirements-dev.txt && python -m pytest -q
```

## Tâches de la phase 1 (voir `docs/roles.md`)
| Qui | À faire | Preuve |
|---|---|---|
| Tous | `docker compose up` sur son poste | capture de `docker compose ps` |
| Steve | `python -m vidp_edge.video_probe /videos/x.mp4` sur 3–5 vidéos | sortie : images, fps, durée |
| Divane | lire/compléter `buffer.py` + tests ; proposer les états des transferts | `pytest` vert |
| Princesse + Claudy | compte IAM non-root + MFA, `terraform plan` | plan sans erreur |
| Lynn Sha | remplacer `web/index.html` par une app React/Vite ; 1er dashboard Grafana ; squelette du rapport | page « API OK » |
| Claudy | `bash experiments/check_env.sh` → renseigner `docs/decisions.md` | D1–D3 remplies |

## Phase 2 — détection réelle (Steve)
```bash
# déposer des .mp4 dans ./videos, puis :
SOURCE_MODE=video docker compose up -d --build        # PowerShell : $env:SOURCE_MODE="video"; docker compose up -d --build
```
Détails, paramètres, résultats de référence et travail attendu : **`docs/phase2-detection.md`**.
Outils : `python -m vidp_edge.synth` (vidéo de test + vérité terrain), `python -m vidp_edge.run_video` (essai sans Cloud), `python -m vidp_edge.evaluate`.

## Sécurité (règles dès le départ)
Aucun secret dans Git (`.env`, clés AWS, `*.tfvars` sont ignorés) · conteneurs non-root · identifiants Grafana par défaut **réservés au local**.

## Limites connues de la phase 1
Détection de mouvement uniquement (pas de classes d'objets) · extraits conservés en local, pas encore transférés vers S3 (phase 4) · SQLite côté Cloud · horloge commune Edge/Cloud.
