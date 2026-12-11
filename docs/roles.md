# Rôles et zones de travail

| Membre | Rôle | Dossiers dont il est responsable | Présente en démo |
|---|---|---|---|
| **Steve** | Vidéo Edge (OpenCV, détection) | `edge/src/vidp_edge/detector.py`, `pipeline.py`, `synth.py`, `evaluate.py`, `run_video.py`, `video_probe.py` | Traitement local et sélection des extraits |
| **Divane** | Buffer, résilience, synchronisation | `edge/src/vidp_edge/buffer.py`, `sender.py`, `edge/tests/` | Coupure WAN et reprise sans doublon |
| **Princesse** | AWS, Terraform, S3 (binôme : Claudy, 2 premières semaines) | `infra/terraform/` | Infrastructure as Code et déploiement AWS |
| **Lynn Sha** | Dashboard React, Grafana, rapport | `web/`, `monitoring/grafana/`, `docs/rapport/` | Dashboard et résultats des mesures |
| **Claudy** | Chef de projet, DevOps, intégration, squelette API | `docker-compose.yml`, `cloud/`, `scripts/`, `.github/` | Architecture globale, redéploiement en direct |

Règle : on ne modifie pas le dossier d'un autre sans le prévenir dans la PR (évite les conflits).
Règle : chaque outil critique (compose, Terraform, `wan.sh`) doit avoir été exécuté au moins une fois par un second membre.

## Convention Git
`main` toujours démontrable · branches `feature/<prénom>-<sujet>` · 1 PR relue par un autre membre avant merge · commits en français ou anglais, mais clairs.
