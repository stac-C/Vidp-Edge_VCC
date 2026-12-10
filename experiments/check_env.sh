#!/usr/bin/env bash
# Vérifie les 3 risques liés à Windows/WSL2 (à lancer par Claudy, jour 2). Reporter les résultats dans docs/decisions.md.
echo "== Versions =="; docker --version; docker compose version; git --version
echo; echo "== Test 1 : tc netem (délai réseau noyau) =="
if docker run --rm --cap-add NET_ADMIN alpine sh -c "apk add -q iproute2 >/dev/null 2>&1 && tc qdisc add dev eth0 root netem delay 100ms && tc qdisc show dev eth0" 2>&1 | grep -q netem; then
  echo "RESULTAT : netem DISPONIBLE (on peut aussi simuler les pertes de paquets)"
else
  echo "RESULTAT : netem INDISPONIBLE -> utiliser Toxiproxy (scripts/wan.sh), pertes de paquets non simulables"
fi
echo; echo "== Test 2 : eBPF =="
uname -r
if [ -e /sys/kernel/btf/vmlinux ]; then echo "BTF présent (eBPF CO-RE possible)"; else echo "BTF absent -> eBPF limité"; fi
command -v bpftrace >/dev/null && bpftrace -V || echo "bpftrace non installé (sudo apt install bpftrace dans WSL2, puis relancer)"
echo; echo "== Test 3 : énergie =="
if [ -d /sys/class/powercap/intel-rapl ]; then echo "RAPL disponible"; else echo "RAPL indisponible -> estimation (temps CPU x puissance mesurée avec HWiNFO/Intel Power Gadget)"; fi
