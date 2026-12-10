# Journal des décisions techniques

## D1 — Perturbations réseau : `tc netem` ou Toxiproxy ?
- Test : `experiments/check_env.sh` (test 1)
- Résultat : `netem DISPONIBLE` (simulation des délais réseau noyau et pertes de paquets fonctionnelle).
- Décision : **Toxiproxy par défaut + utilisation possible de `tc netem` pour les perturbations réseau au niveau noyau** — 10/12/2026, Claudy

## D2 — eBPF
- Test : `experiments/check_env.sh` (test 2)
- Résultat : Noyau `3.6.10-5a1665c8.x86_64`, **BTF absent** (`eBPF limité`) et **`bpftrace` non installé** (nécessite une installation via WSL2).
- Décision / limite à documenter dans le rapport : **eBPF non retenu / limité sur l'environnement Windows (absence de BTF et de `bpftrace`)** — documenter dans le rapport que l'observabilité noyau avancée via eBPF est restreinte par l'architecture hôte/WSL2, et privilégier les métriques applicatives et Docker standards (10/12/2026, Claudy).

## D3 — Mesure d'énergie
- Test : `experiments/check_env.sh` (test 3)
- Résultat : **RAPL indisponible** sur l'environnement d'exécution.
- Méthode retenue (RAPL ou estimation CPU × puissance mesurée) : **Estimation via la formule `temps CPU × puissance mesurée` (avec HWiNFO ou Intel Power Gadget sous Windows)** — 10/12/2026, Claudy

## D4 — Base de données Cloud
- Phase 1 : SQLite (API). Cible phase 4 : PostgreSQL. Décision finale : _à valider en équipe_

## D5 — Région AWS
- Défaut Terraform : `eu-west-3`. _À valider (latence, coûts, quotas du compte fourni)._
