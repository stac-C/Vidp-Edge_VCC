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
