# Perturbations réseau

- **Par défaut** : Toxiproxy (`scripts/wan.sh`) : coupure, délai, débit limité (5 / 10 Mbit/s). Fonctionne sous Windows.
- **Si `experiments/check_env.sh` confirme que `netem` marche** : on peut ajouter les pertes de paquets (`tc qdisc ... netem loss 1%`),
  que Toxiproxy ne sait pas simuler au niveau TCP. Noter la décision dans `docs/decisions.md`.
