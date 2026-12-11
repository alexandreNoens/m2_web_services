SHELL := /bin/bash

ROOT := ../../..
PYTHON := .venv/bin/python
COMPOSE := docker compose -f $(ROOT)/docker-compose.yml
PORT ?= 8105
BASE_URL := http://127.0.0.1:$(PORT)
TMP_PREFIX := /tmp/miamzy-bloc2-etape-5
DELIVERY_ORDER_ID := 8fbae415-b24c-5f80-86be-69733ce77221

.PHONY: help check proof run

help:
	@echo "Commandes disponibles :"
	@echo "  make check - Verifier les restrictions admin et livreur"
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
		client_token=$$(curl -sS -X POST "$(BASE_URL)/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"user1@example.test","password":"MiamzyDemo123!"}' | jq -r .accessToken); \
		courier_token=$$(curl -sS -X POST "$(BASE_URL)/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"user3@example.test","password":"MiamzyDemo123!"}' | jq -r .accessToken); \
		admin_token=$$(curl -sS -X POST "$(BASE_URL)/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"user4@example.test","password":"MiamzyDemo123!"}' | jq -r .accessToken); \
		test "$$client_token" != "null" && test "$$courier_token" != "null" && test "$$admin_token" != "null"; \
		anonymous_result=$$(curl -sS -o "$(TMP_PREFIX)-admin-anonymous.json" -w "%{http_code} %{content_type}" "$(BASE_URL)/v1/admin/orders"); \
		client_result=$$(curl -sS -o "$(TMP_PREFIX)-admin-client.json" -w "%{http_code} %{content_type}" "$(BASE_URL)/v1/admin/orders" -H "Authorization: Bearer $$client_token"); \
		admin_result=$$(curl -sS -o "$(TMP_PREFIX)-admin.json" -w "%{http_code} %{content_type}" "$(BASE_URL)/v1/admin/orders?limit=100" -H "Authorization: Bearer $$admin_token"); \
		test "$$anonymous_result" = "401 application/problem+json"; \
		test "$$client_result" = "403 application/problem+json"; \
		test "$$admin_result" = "200 application/json"; \
		jq -e '(.data | length > 1) and ([.data[].userId] | unique | length > 1)' "$(TMP_PREFIX)-admin.json" >/dev/null; \
		client_delivery=$$(curl -sS -o "$(TMP_PREFIX)-delivery-client.json" -w "%{http_code} %{content_type}" -X PATCH "$(BASE_URL)/v1/orders/$(DELIVERY_ORDER_ID)/delivery" -H "Authorization: Bearer $$client_token"); \
		courier_delivery=$$(curl -sS -o "$(TMP_PREFIX)-delivery-courier.json" -w "%{http_code} %{content_type}" -X PATCH "$(BASE_URL)/v1/orders/$(DELIVERY_ORDER_ID)/delivery" -H "Authorization: Bearer $$courier_token"); \
		test "$$client_delivery" = "403 application/problem+json"; \
		test "$$courier_delivery" = "200 application/json"; \
		jq -e '.status == 401' "$(TMP_PREFIX)-admin-anonymous.json" >/dev/null; \
		jq -e '.status == 403' "$(TMP_PREFIX)-admin-client.json" "$(TMP_PREFIX)-delivery-client.json" >/dev/null; \
		jq -e '.status == "delivered"' "$(TMP_PREFIX)-delivery-courier.json" >/dev/null; \
		if [ "$(SHOW)" = "1" ]; then \
			{ \
				echo 'Route admin : sans jeton, client, administrateur'; \
				jq '{status, title, detail}' "$(TMP_PREFIX)-admin-anonymous.json" "$(TMP_PREFIX)-admin-client.json"; \
				jq '{count: (.data | length), userIds: ([.data[].userId] | unique | length)}' "$(TMP_PREFIX)-admin.json"; \
				echo 'Livraison : client puis livreur affecte'; \
				jq '{status, title, detail}' "$(TMP_PREFIX)-delivery-client.json"; \
				jq '{id, status}' "$(TMP_PREFIX)-delivery-courier.json"; \
			} | tee "$(TMP_PREFIX)-proof.txt"; \
			if [ "$(CAPTURE)" = "1" ]; then cp "$(TMP_PREFIX)-proof.txt" autorisation_roles.txt; fi; \
		fi
	@echo "Etape 5 validee : les roles admin et livreur sont controles."
