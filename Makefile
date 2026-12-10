# Raccourcis (sous Windows : à lancer depuis WSL2 ou Git Bash ; sinon utiliser les commandes docker compose du README).
.PHONY: up down logs test smoke cut restore reset
up:      ; docker compose up -d --build
down:    ; docker compose down
logs:    ; docker compose logs -f --tail=50
test:    ; cd edge && PYTHONPATH=src python -m pytest -q && cd ../cloud && python -m pytest -q
smoke:   ; scripts/smoke_test.sh
cut:     ; scripts/wan.sh cut
restore: ; scripts/wan.sh restore
reset:   ; scripts/wan.sh reset
