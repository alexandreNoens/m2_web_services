SHELL := /bin/bash

ROOT := ../../..
PYTHON := .venv/bin/python
COMPOSE := docker compose -f $(ROOT)/docker-compose.yml
PORT ?= 8106
BASE_URL := http://127.0.0.1:$(PORT)
TMP_PREFIX := /tmp/miamzy-bloc2-etape-6

.PHONY: help check proof run

help:
	@echo "Commandes disponibles :"
	@echo "  make check - Verifier le blocage apres cinq echecs"
	@echo "  make proof - Generer la sortie de preuve a capturer"

check:
	@$(MAKE) --no-print-directory run SHOW=0 CAPTURE=0

proof:
	@$(MAKE) --no-print-directory run SHOW=1 CAPTURE=1

run:
	@set -eu; \
		$(COMPOSE) up -d --wait postgres >/dev/null; \
		(cd "$(ROOT)" && $(PYTHON) -m app.seed >/dev/null); \
		(cd "$(ROOT)" && exec $(PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port "$(PORT)") >"$(TMP_PREFIX)-server.log" 2>&1 & \
		server_pid=$$!; \
		trap 'kill $$server_pid 2>/dev/null || true; wait $$server_pid 2>/dev/null || true' EXIT; \
		for attempt in $$(seq 1 50); do curl -s -o /dev/null "$(BASE_URL)/docs" && break; sleep 0.1; done; \
		for attempt in $$(seq 1 6); do \
			result=$$(curl -sS -D "$(TMP_PREFIX)-$$attempt.headers" -o "$(TMP_PREFIX)-$$attempt.json" -w "%{http_code} %{content_type}" -X POST "$(BASE_URL)/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"user2@example.test","password":"wrong-password"}'); \
			test "$${result%% *}" = "$$(if [ $$attempt -le 5 ]; then echo 401; else echo 429; fi)"; \
		done; \
		test "$$(awk 'tolower($$1) == "retry-after:" { print $$2 }' "$(TMP_PREFIX)-6.headers" | tr -d '\r')" -gt 0; \
		good_password_result=$$(curl -sS -D "$(TMP_PREFIX)-good.headers" -o "$(TMP_PREFIX)-good.json" -w "%{http_code} %{content_type}" -X POST "$(BASE_URL)/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"user2@example.test","password":"MiamzyDemo123!"}'); \
		test "$$good_password_result" = "429 application/problem+json"; \
		jq -e '.status == 429' "$(TMP_PREFIX)-6.json" "$(TMP_PREFIX)-good.json" >/dev/null; \
		if [ "$(SHOW)" = "1" ]; then \
			{ \
				echo 'Tentatives 1 a 5 : identifiants invalides'; \
				for attempt in $$(seq 1 5); do jq -c '{status, title}' "$(TMP_PREFIX)-$$attempt.json"; done; \
				echo 'Tentative 6 : compte bloque'; \
				jq -c '{status, title, detail}' "$(TMP_PREFIX)-6.json"; \
				printf 'Retry-After: '; awk 'tolower($$1) == "retry-after:" { print $$2 }' "$(TMP_PREFIX)-6.headers" | tr -d '\r'; \
				echo 'Bon mot de passe pendant le blocage'; \
				jq -c '{status, title}' "$(TMP_PREFIX)-good.json"; \
			} | tee "$(TMP_PREFIX)-proof.txt"; \
			if [ "$(CAPTURE)" = "1" ]; then cp "$(TMP_PREFIX)-proof.txt" force_brute.txt; fi; \
		fi
	@echo "Etape 6 validee : le compte est bloque apres cinq echecs consecutifs."
