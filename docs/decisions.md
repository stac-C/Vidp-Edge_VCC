# Journal des décisions techniques

## D1 — Perturbations réseau : `tc netem` ou Toxiproxy ?
- Test : `experiments/check_env.sh` (test 1)
- Résultat : _à remplir (netem disponible / indisponible)_
- Décision : _Toxiproxy par défaut ; netem ajouté seulement si disponible_ — date, auteur

## D2 — eBPF
- Test : `experiments/check_env.sh` (test 2)
- Résultat : _à remplir_
- Décision / limite à documenter dans le rapport : _à remplir_

## D3 — Mesure d'énergie
- Test : `experiments/check_env.sh` (test 3)
- Résultat : _à remplir_
- Méthode retenue (RAPL ou estimation CPU × puissance mesurée) : _à remplir_

## D4 — Base de données Cloud
- Phase 1 : SQLite (API). Cible phase 4 : PostgreSQL. Décision finale : _à valider en équipe_

## D5 — Région AWS
- Défaut Terraform : `eu-west-3`. _À valider (latence, coûts, quotas du compte fourni)._

## D6 — Codec des extraits
- Phase 2 : `mp4v` (OpenCV sans dépendance). Lisible dans VLC, **pas dans un navigateur**.
- Option : ré-encodage H.264 par ffmpeg (image Docker plus lourde, CPU Edge en plus) à mesurer avant de décider. Décision : _à prendre en phase 5 (dashboard)_.

## D7 — Détecteur : mouvement seul ou classes d'objets (YOLO-nano) ?
- Mouvement (MOG2) : ≈ 1 ms/image, aucune dépendance. YOLO-nano : classes utiles mais coût CPU/énergie plus élevé.
- Décision : _à prendre par Steve après mesures sur vidéos réelles (précision, rappel, ms/image, CPU)_.

## D8 — Rétention des extraits sur l'Edge
- Phase 2 : aucune suppression. Décision à prendre en phase 3 avec Divane (quota disque, purge des extraits acquittés ou anciens).

## D9 — Caméra
- Webcam USB inaccessible aux conteneurs sous Docker Desktop/Windows : exécuter l'Edge hors Docker ou passer par une caméra IP/URL. _Choix à documenter après test par Steve._
