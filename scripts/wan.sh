#!/usr/bin/env bash
# Simule les perturbations du WAN entre l'Edge et le Cloud via Toxiproxy.
# Usage : scripts/wan.sh cut | restore | delay <ms> | limit <Mbit/s> | reset | status
set -euo pipefail
API="${TOXIPROXY_API:-http://localhost:8474}"
JSON='Content-Type: application/json'

add_toxic() { # nom type flux attributs
  curl -sf -X POST "$API/proxies/cloud/toxics" -H "$JSON" \
    -d "{\"name\":\"$1\",\"type\":\"$2\",\"stream\":\"$3\",\"attributes\":$4}" > /dev/null
}

case "${1:-}" in
  cut)     curl -sf -X POST "$API/proxies/cloud" -H "$JSON" -d '{"enabled":false}' > /dev/null; echo "WAN coupé" ;;
  restore) curl -sf -X POST "$API/proxies/cloud" -H "$JSON" -d '{"enabled":true}'  > /dev/null; echo "WAN rétabli" ;;
  delay)   ms="${2:-100}"
           add_toxic latency_up latency upstream "{\"latency\":$ms}"
           add_toxic latency_down latency downstream "{\"latency\":$ms}"
           echo "Délai ajouté : ${ms} ms dans chaque sens" ;;
  limit)   mbit="${2:-5}"; kbs=$(( mbit * 125 ))   # 1 Mbit/s = 125 Ko/s ; Toxiproxy attend des Ko/s
           add_toxic bw_up bandwidth upstream "{\"rate\":$kbs}"
           echo "Débit montant limité à ${mbit} Mbit/s (${kbs} Ko/s)" ;;
  reset)   curl -sf -X POST "$API/reset" > /dev/null; echo "Proxy remis à l'état nominal" ;;
  status)  curl -sf "$API/proxies/cloud"; echo ;;
  *) echo "Usage : $0 cut | restore | delay <ms> | limit <Mbit/s> | reset | status"; exit 1 ;;
esac
