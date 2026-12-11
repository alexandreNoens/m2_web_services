SHELL := /bin/bash

ROOT := ../../..
PYTHON := .venv/bin/python
COMPOSE := docker compose -f $(ROOT)/docker-compose.yml
PORT ?= 8102
BASE_URL := http://127.0.0.1:$(PORT)
TMP_PREFIX := /tmp/miamzy-bloc2-etape-2

.PHONY: help check login missing-token expired-token run

help:
	@echo "Commandes disponibles :"
	@echo "  make check         - Verifier la connexion et les refus JWT"
	@echo "  make login         - Afficher la connexion reussie sans afficher le jeton"
	@echo "  make missing-token - Afficher le refus d'une route sans jeton"
	@echo "  make expired-token - Afficher le refus d'un jeton expire"

check:
	@$(MAKE) --no-print-directory run SHOW=0

login:
	@$(MAKE) --no-print-directory run SHOW=login

missing-token:
	@$(MAKE) --no-print-directory run SHOW=missing

expired-token:
	@$(MAKE) --no-print-directory run SHOW=expired

run:
	@set -eu; \
		$(COMPOSE) up -d --wait postgres >/dev/null; \
		(cd "$(ROOT)" && $(PYTHON) -m app.seed >/dev/null); \
		(cd "$(ROOT)" && exec $(PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port "$(PORT)") >"$(TMP_PREFIX)-server.log" 2>&1 & \
		server_pid=$$!; \
		trap 'kill $$server_pid 2>/dev/null || true; wait $$server_pid 2>/dev/null || true' EXIT; \
		for attempt in $$(seq 1 50); do curl -s -o /dev/null "$(BASE_URL)/docs" && break; sleep 0.1; done; \
		login_result=$$(curl -sS -o "$(TMP_PREFIX)-login.json" -w "%{http_code} %{content_type}" -X POST "$(BASE_URL)/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"user1@example.test","password":"MiamzyDemo123!"}'); \
		test "$$login_result" = "200 application/json"; \
		jq -e 'keys == ["accessToken", "expiresIn", "tokenType"] and .tokenType == "Bearer" and (.expiresIn > 0 and .expiresIn <= 900) and (.accessToken | type == "string")' "$(TMP_PREFIX)-login.json" >/dev/null; \
		token=$$(jq -r .accessToken "$(TMP_PREFIX)-login.json"); \
		missing_result=$$(curl -sS -o "$(TMP_PREFIX)-missing.json" -w "%{http_code} %{content_type}" "$(BASE_URL)/v1/orders"); \
		test "$$missing_result" = "401 application/problem+json"; \
		jq -e '.status == 401 and .title == "Non authentifie"' "$(TMP_PREFIX)-missing.json" >/dev/null; \
		expired_token=$$(cd "$(ROOT)" && $(PYTHON) -c 'from datetime import datetime, timedelta, timezone; import jwt; from app.main import JWT_ALGORITHM, JWT_SECRET; print(jwt.encode({"sub":"c0717134-f8ba-57b2-a72a-2ea5ea7b14f3","role":"client","iat":datetime.now(timezone.utc)-timedelta(minutes=16),"exp":datetime.now(timezone.utc)-timedelta(minutes=1)}, JWT_SECRET, algorithm=JWT_ALGORITHM))'); \
		expired_result=$$(curl -sS -o "$(TMP_PREFIX)-expired.json" -w "%{http_code} %{content_type}" "$(BASE_URL)/v1/orders" -H "Authorization: Bearer $$expired_token"); \
		test "$$expired_result" = "401 application/problem+json"; \
		jq -e '.status == 401 and .title == "Non authentifie"' "$(TMP_PREFIX)-expired.json" >/dev/null; \
		if [ "$(SHOW)" = "login" ]; then jq '{tokenType, expiresIn, accessToken: "[masque]"}' "$(TMP_PREFIX)-login.json"; fi; \
		if [ "$(SHOW)" = "missing" ]; then jq . "$(TMP_PREFIX)-missing.json"; fi; \
		if [ "$(SHOW)" = "expired" ]; then jq . "$(TMP_PREFIX)-expired.json"; fi
	@echo "Etape 2 validee : connexion, protection des routes et expiration JWT."
