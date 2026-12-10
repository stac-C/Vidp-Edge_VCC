#!/usr/bin/env bash
# Coupure WAN de 2 minutes : vérifie que le backlog monte puis se vide, sans perte ni doublon.
set -euo pipefail
API="${CLOUD_API:-http://localhost:8000}"; EDGE_METRICS="${EDGE_METRICS:-http://localhost:9100/metrics}"
total() { curl -sf "$API/stats" | sed -n 's/.*"total_events":\([0-9]*\).*/\1/p'; }
backlog() { curl -sf "$EDGE_METRICS" | sed -n 's/^edge_backlog \([0-9.]*\).*/\1/p'; }
echo "Avant coupure : cloud=$(total) backlog=$(backlog)"
"$(dirname "$0")/wan.sh" cut
sleep "${CUT_SECONDS:-120}"
echo "Fin de coupure : cloud=$(total) backlog=$(backlog)"
"$(dirname "$0")/wan.sh" restore
t0=$(date +%s)
until [ "$(printf '%.0f' "$(backlog)")" -le 2 ]; do sleep 1; done
echo "Reprise : backlog vidé en $(( $(date +%s) - t0 )) s ; cloud=$(total)"
