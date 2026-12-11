SHELL := /bin/bash

ROOT := ../../..
PYTHON := .venv/bin/python
COMPOSE := docker compose -f $(ROOT)/docker-compose.yml
PORT ?= 8110
BASE_URL := http://127.0.0.1:$(PORT)
TMP_PREFIX := /tmp/miamzy-bloc2-etape-10
RESTAURANT_ID := abedf6ef-f9d1-5e09-a215-9b8530374385
OTHER_RESTAURANT_ID := bed58475-ba07-5797-bf98-2fec62d4426a
ORDER_ID := 4c637586-ea95-55b6-8910-b6254e8b2b8c
MENU_ITEM_ID := b7138268-6bcf-5175-804d-c83bd11cf13c
USER_ID := c0717134-f8ba-57b2-a72a-2ea5ea7b14f3

.PHONY: help check proof run

help:
	@echo "Commandes disponibles :"
	@echo "  make check - Verifier les droits du jeton partenaire"
	@echo "  make proof - Generer la sortie de preuve a capturer"

check:
	@$(MAKE) --no-print-directory run CAPTURE=0

proof:
	@$(MAKE) --no-print-directory run CAPTURE=1

run:
	@set -euo pipefail; \
		set -a; source "$(ROOT)/.env"; set +a; \
		$(COMPOSE) up -d --wait postgres >/dev/null; \
		(cd "$(ROOT)" && $(PYTHON) -m app.seed >/dev/null); \
		(cd "$(ROOT)" && exec $(PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port "$(PORT)") >"$(TMP_PREFIX)-server.log" 2>&1 & \
		server_pid=$$!; \
		trap 'kill $$server_pid 2>/dev/null || true; wait $$server_pid 2>/dev/null || true' EXIT; \
		for attempt in $$(seq 1 50); do curl -s -o /dev/null "$(BASE_URL)/docs" && break; sleep 0.1; done; \
		admin_token=$$(curl -sS -X POST "$(BASE_URL)/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"user4@example.test","password":"MiamzyDemo123!"}' | jq -r .accessToken); \
		issued=$$(curl -sS -X POST "$(BASE_URL)/v1/admin/partner-accesses" -H "Authorization: Bearer $$admin_token" -H 'Content-Type: application/json' -d '{"name":"Preuve statistiques","restaurantId":"$(RESTAURANT_ID)"}'); \
		partner_token=$$(printf '%s' "$$issued" | jq -r .accessToken); access_id=$$(printf '%s' "$$issued" | jq -r .partnerAccessId); \
		allowed=$$(curl -sS -o /tmp/partner-allowed.json -w '%{http_code}' -H "Authorization: Bearer $$partner_token" "$(BASE_URL)/v1/partner/restaurants/$(RESTAURANT_ID)/orders?limit=2"); \
		other=$$(curl -sS -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $$partner_token" "$(BASE_URL)/v1/partner/restaurants/$(OTHER_RESTAURANT_ID)/orders"); \
		created=$$(curl -sS -o /dev/null -w '%{http_code}' -X POST "$(BASE_URL)/v1/restaurants/$(RESTAURANT_ID)/orders" -H "Authorization: Bearer $$partner_token" -H 'Content-Type: application/json' -d '{"userId":"$(USER_ID)","items":[{"menuItemId":"$(MENU_ITEM_ID)","quantity":1}]}'); \
		paid=$$(curl -sS -o /dev/null -w '%{http_code}' -X POST "$(BASE_URL)/v1/orders/$(ORDER_ID)/payments" -H "Authorization: Bearer $$partner_token" -H 'Idempotency-Key: partner-proof' -H 'Content-Type: application/json' -d '{"method":"card","cardToken":"tok_partner_proof"}'); \
		revoked=$$(curl -sS -o /dev/null -w '%{http_code}' -X DELETE "$(BASE_URL)/v1/admin/partner-accesses/$$access_id" -H "Authorization: Bearer $$admin_token"); \
		after_revoke=$$(curl -sS -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $$partner_token" "$(BASE_URL)/v1/partner/restaurants/$(RESTAURANT_ID)/orders"); \
		test "$$allowed" = 200; test "$$(jq '[.data[] | select(.restaurantId == "$(RESTAURANT_ID)")] | length' /tmp/partner-allowed.json)" = "$$(jq '.data | length' /tmp/partner-allowed.json)"; test "$$other" = 403; test "$$created" = 403; test "$$paid" = 403; test "$$revoked" = 204; test "$$after_revoke" = 403; \
		{ echo 'Lecture du restaurant autorise : 200'; echo 'Lecture d un autre restaurant : 403'; echo 'Creation de commande : 403'; echo 'Paiement de commande : 403'; echo 'Jeton revoque : 403'; } | tee "$(TMP_PREFIX)-proof.txt"; \
		if [ "$(CAPTURE)" = 1 ]; then cp "$(TMP_PREFIX)-proof.txt" appels_partenaire.txt; fi
	@echo "Etape 10 validee : le partenaire est limite a une lecture revocable par restaurant."
