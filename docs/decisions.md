@"
# Journal des décisions techniques

## D1 — Perturbations réseau : `tc netem` ou Toxiproxy ?
- Test : `experiments/check_env.sh` (test 1)
- Résultat : `netem DISPONIBLE (on peut aussi simuler les pertes de paquets)` sur noyau `6.18.58.1-microsoft-standard-WSL2`.
- Décision : **Toxiproxy par défaut (`scripts/wan.sh`) complété par `tc netem` au niveau noyau pour la simulation des pertes de paquets et délais fins** — 10/12/2026, Claudy

## D2 — eBPF
- Test : `experiments/check_env.sh` (test 2)
- Résultat : Noyau `6.18.58.1-microsoft-standard-WSL2`, **BTF présent (`eBPF CO-RE possible`)** et **`bpftrace v0.25.0` opérationnel**.
- Décision / limite à documenter dans le rapport : **eBPF CO-RE et `bpftrace v0.25.0` validés et retenus** pour le traçage noyau et réseau (sans limitation majeure sur cet environnement WSL2) — 10/12/2026, Claudy

## D3 — Mesure d'énergie
- Test : `experiments/check_env.sh` (test 3)
- Résultat : **RAPL indisponible** sur l'environnement virtualisé WSL2/Windows.
- Méthode retenue (RAPL ou estimation CPU × puissance mesurée) : **Estimation via la formule `temps CPU × puissance mesurée` (relevée sur l'hôte Windows via HWiNFO ou Intel Power Gadget)** — 10/12/2026, Claudy

## D4 — Base de données Cloud
- Phase 1 : SQLite (API). Cible phase 4 : PostgreSQL. Décision finale : _à valider en équipe_

## D5 — Région AWS
- Défaut Terraform : `eu-west-3`. _À valider (latence, coûts, quotas du compte fourni)._
"@ | Set-Content -Path docs/decisions.md -Encoding UTF8

