SHELL := /bin/bash

ROOT := ../../..
PYTHON := .venv/bin/python
COMPOSE := docker compose -f $(ROOT)/docker-compose.yml
PORT ?= 8108
BASE_URL := http://127.0.0.1:$(PORT)
TMP_PREFIX := /tmp/miamzy-bloc2-etape-8

.PHONY: help check proof run

help:
	@echo "Commandes disponibles :"
	@echo "  make check - Verifier les recherches normale et hostile"
	@echo "  make proof - Generer la sortie de preuve a capturer"

check:
	@$(MAKE) --no-print-directory run SHOW=0 CAPTURE=0

proof:
	@$(MAKE) --no-print-directory run SHOW=1 CAPTURE=1

run:
	@set -euo pipefail; \
		$(COMPOSE) up -d --wait postgres >/dev/null; \
		(cd "$(ROOT)" && $(PYTHON) -m app.seed >/dev/null); \
		(cd "$(ROOT)" && exec $(PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port "$(PORT)") >"$(TMP_PREFIX)-server.log" 2>&1 & \
		server_pid=$$!; \
		trap 'kill $$server_pid 2>/dev/null || true; wait $$server_pid 2>/dev/null || true' EXIT; \
		for attempt in $$(seq 1 50); do curl -s -o /dev/null "$(BASE_URL)/docs" && break; sleep 0.1; done; \
		normal=$$(curl -sS -G "$(BASE_URL)/v1/restaurants" --data-urlencode 'q=piz'); \
		injection=$$(curl -sS -G "$(BASE_URL)/v1/restaurants" --data-urlencode "q=' OR '1'='1"); \
		test "$$(printf '%s' "$$normal" | jq 'length')" = 4; \
		test "$$(printf '%s' "$$injection" | jq 'length')" = 0; \
		if [ "$(SHOW)" = 1 ]; then { echo 'Recherche q=piz'; printf '%s\n' "$$normal" | jq -c '.[] | {id,name,isOpen}'; echo "Recherche q=' OR '1'='1"; printf '%s\n' "$$injection" | jq -c .; echo 'Construction SQLAlchemy'; (cd "$(ROOT)" && grep -n 'name\.ilike' app/main.py); } | tee "$(TMP_PREFIX)-proof.txt"; if [ "$(CAPTURE)" = 1 ]; then cp "$(TMP_PREFIX)-proof.txt" recherche_sans_injection.txt; fi; fi
	@echo "Etape 8 validee : la recherche est parametree et l'injection ne retourne aucun restaurant."
