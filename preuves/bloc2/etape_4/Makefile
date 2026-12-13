SHELL := /bin/bash

ROOT := ../../..
PYTHON := .venv/bin/python
COMPOSE := docker compose -f $(ROOT)/docker-compose.yml
PORT ?= 8104
BASE_URL := http://127.0.0.1:$(PORT)
TMP_PREFIX := /tmp/miamzy-bloc2-etape-4
CLIENT_1_ORDER := 4c637586-ea95-55b6-8910-b6254e8b2b8c
CLIENT_2_ID := 5a719c3f-0d1f-5ca0-8434-83b3634fd2c6
CLIENT_2_ORDER := aa6963b4-e2ff-56c9-aa17-bed40a3c5f4c

.PHONY: help check proof run

help:
	@echo "Commandes disponibles :"
	@echo "  make check - Verifier les restrictions par proprietaire"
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
		test "$$token" != "null"; \
		list_result=$$(curl -sS -o "$(TMP_PREFIX)-list.json" -w "%{http_code} %{content_type}" "$(BASE_URL)/v1/orders?limit=100" -H "Authorization: Bearer $$token"); \
		test "$$list_result" = "200 application/json"; \
		jq -e --arg user_id "$(CLIENT_2_ID)" '(.data | length > 0) and ([.data[].userId] | index($$user_id) | not)' "$(TMP_PREFIX)-list.json" >/dev/null; \
		own_result=$$(curl -sS -o "$(TMP_PREFIX)-own-order.json" -w "%{http_code} %{content_type}" "$(BASE_URL)/v1/orders/$(CLIENT_1_ORDER)" -H "Authorization: Bearer $$token"); \
		test "$$own_result" = "200 application/json"; \
		for resource in "orders/$(CLIENT_2_ORDER)" "users/$(CLIENT_2_ID)/profile"; do \
			result=$$(curl -sS -o "$(TMP_PREFIX)-$${resource//\//-}.json" -w "%{http_code} %{content_type}" "$(BASE_URL)/v1/$$resource" -H "Authorization: Bearer $$token"); \
			test "$$result" = "404 application/problem+json"; \
		done; \
		payment_result=$$(curl -sS -o "$(TMP_PREFIX)-payment.json" -w "%{http_code} %{content_type}" -X POST "$(BASE_URL)/v1/orders/$(CLIENT_2_ORDER)/payments" -H "Authorization: Bearer $$token" -H 'Idempotency-Key: owner-proof-key' -H 'Content-Type: application/json' -d '{"method":"card","cardToken":"tok_owner_proof"}'); \
		test "$$payment_result" = "404 application/problem+json"; \
		jq -e '.status == 404' "$(TMP_PREFIX)-orders-$(CLIENT_2_ORDER).json" "$(TMP_PREFIX)-users-$(CLIENT_2_ID)-profile.json" "$(TMP_PREFIX)-payment.json" >/dev/null; \
		if [ "$(SHOW)" = "1" ]; then \
			{ \
				echo 'Client 1 : liste de ses commandes'; \
				jq '{count: (.data | length), userIds: ([.data[].userId] | unique)}' "$(TMP_PREFIX)-list.json"; \
				echo 'Client 1 : sa commande'; jq '{id, userId, status}' "$(TMP_PREFIX)-own-order.json"; \
				echo 'Client 1 : commande, profil et paiement du client 2'; \
				jq '{status, title, detail}' "$(TMP_PREFIX)-orders-$(CLIENT_2_ORDER).json" "$(TMP_PREFIX)-users-$(CLIENT_2_ID)-profile.json" "$(TMP_PREFIX)-payment.json"; \
			} | tee "$(TMP_PREFIX)-proof.txt"; \
			if [ "$(CAPTURE)" = "1" ]; then cp "$(TMP_PREFIX)-proof.txt" comparaison_clients.txt; fi; \
		fi
	@echo "Etape 4 validee : les ressources du second client restent inaccessibles."
