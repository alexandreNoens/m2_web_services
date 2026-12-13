SHELL := /bin/bash

ROOT := ../../..
PYTHON := .venv/bin/python
COMPOSE := docker compose -f $(ROOT)/docker-compose.yml
PORT ?= 8107
BASE_URL := http://127.0.0.1:$(PORT)
RESTAURANT_ID := abedf6ef-f9d1-5e09-a215-9b8530374385
USER_ID := c0717134-f8ba-57b2-a72a-2ea5ea7b14f3
MENU_ITEM_ID := b7138268-6bcf-5175-804d-c83bd11cf13c
TMP_PREFIX := /tmp/miamzy-bloc2-etape-7

.PHONY: help check proof run

help:
	@echo "Commandes disponibles :"
	@echo "  make check - Verifier la liste blanche et les valeurs"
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
		token=$$(curl -sS -X POST "$(BASE_URL)/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"user1@example.test","password":"MiamzyDemo123!"}' | jq -r .accessToken); \
		test "$$token" != null; \
		negative=$$(curl -sS -o "$(TMP_PREFIX)-negative.json" -w '%{http_code}' -X POST "$(BASE_URL)/v1/restaurants/$(RESTAURANT_ID)/orders" -H "Authorization: Bearer $$token" -H 'Content-Type: application/json' -d '{"userId":"$(USER_ID)","items":[{"menuItemId":"$(MENU_ITEM_ID)","quantity":-1}]}'); \
		status=$$(curl -sS -o "$(TMP_PREFIX)-status.json" -w '%{http_code}' -X POST "$(BASE_URL)/v1/restaurants/$(RESTAURANT_ID)/orders" -H "Authorization: Bearer $$token" -H 'Content-Type: application/json' -d '{"userId":"$(USER_ID)","status":"invented","items":[{"menuItemId":"$(MENU_ITEM_ID)","quantity":1}]}'); \
		price=$$(curl -sS -o "$(TMP_PREFIX)-price.json" -w '%{http_code}' -X POST "$(BASE_URL)/v1/restaurants/$(RESTAURANT_ID)/orders" -H "Authorization: Bearer $$token" -H 'Content-Type: application/json' -d '{"userId":"$(USER_ID)","items":[{"menuItemId":"$(MENU_ITEM_ID)","quantity":2,"unitPriceCents":1}]}'); \
		role=$$(curl -sS -o "$(TMP_PREFIX)-role.json" -w '%{http_code}' -X POST "$(BASE_URL)/v1/auth/register" -H 'Content-Type: application/json' -d '{"firstName":"Proof","lastName":"Client","email":"proof-step7@example.test","phone":"0600000000","password":"ProofPassword123!","role":"admin"}'); \
		test "$$negative" = 422; test "$$status" = 422; test "$$price" = 201; test "$$role" = 201; \
		jq -e '.status == 422' "$(TMP_PREFIX)-negative.json" "$(TMP_PREFIX)-status.json" >/dev/null; \
		jq -e '.totalAmountCents == 1780 and .items[0].unitPriceCents == 890 and .status == "pending_payment"' "$(TMP_PREFIX)-price.json" >/dev/null; \
		jq -e '.role == "client"' "$(TMP_PREFIX)-role.json" >/dev/null; \
		if [ "$(SHOW)" = 1 ]; then { echo 'Quantite negative'; jq -c '{status,title}' "$(TMP_PREFIX)-negative.json"; echo 'Statut client refuse'; jq -c '{status,title}' "$(TMP_PREFIX)-status.json"; echo 'Prix client ignore'; jq -c '{totalAmountCents,status,unitPriceCents:.items[0].unitPriceCents}' "$(TMP_PREFIX)-price.json"; echo 'Role client ignore'; jq -c '{role}' "$(TMP_PREFIX)-role.json"; } | tee "$(TMP_PREFIX)-proof.txt"; if [ "$(CAPTURE)" = 1 ]; then cp "$(TMP_PREFIX)-proof.txt" validation_ecritures.txt; fi; fi
	@echo "Etape 7 validee : champs et valeurs controles, prix et role produits par le serveur."
