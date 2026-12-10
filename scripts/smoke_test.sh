#!/usr/bin/env bash
# Test de bout en bout de la phase 1 : un événement part de l'Edge et arrive dans l'API Cloud.
set -euo pipefail
API="${CLOUD_API:-http://localhost:8000}"
echo "Attente de l'API..."
for i in $(seq 1 60); do curl -sf "$API/health" > /dev/null && break || sleep 1; done
curl -sf "$API/health" > /dev/null || { echo "ECHEC : API injoignable"; exit 1; }
echo "Attente des premiers événements de l'Edge..."
for i in $(seq 1 40); do
  total=$(curl -sf "$API/stats" | sed -n 's/.*"total_events":\([0-9]*\).*/\1/p')
  [ "${total:-0}" -ge 5 ] && { echo "SUCCES : $total événements reçus par le Cloud"; exit 0; }
  sleep 1
done
echo "ECHEC : moins de 5 événements reçus"; exit 1
