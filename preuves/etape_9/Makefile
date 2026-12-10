SHELL := /bin/bash

ROOT := ../..
PORT ?= 8099
BASE_URL := http://localhost:$(PORT)
DATABASE_URL ?= postgresql+psycopg://miamzy:miamzy@localhost:5432/miamzy
COURIER_1 := bb0f98f0-9826-5a7c-b8a0-46c4c2720677
COURIER_2 := 5b9ec33d-b100-5808-8ab6-40d29d35ffbd
TMP_PREFIX := /tmp/miamzy-etape-9

.PHONY: help check two-couriers run

help:
	@echo "Commandes disponibles :"
	@echo "  make check         - Verifier automatiquement les deux livreurs"
	@echo "  make two-couriers  - Afficher la demonstration a capturer"

check:
	@$(MAKE) --no-print-directory run SHOW=0

two-couriers:
	@$(MAKE) --no-print-directory run SHOW=1

run:
	@set -eu; \
		docker compose -f "$(ROOT)/docker-compose.yml" up -d --wait postgres >/dev/null; \
		(cd "$(ROOT)" && DATABASE_URL="$(DATABASE_URL)" .venv/bin/python -m app.seed >/dev/null); \
		(cd "$(ROOT)" && exec env DATABASE_URL="$(DATABASE_URL)" \
			.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port "$(PORT)") \
			>"$(TMP_PREFIX)-server.log" 2>&1 & \
		server_pid=$$!; \
		trap 'kill $$server_pid 2>/dev/null || true; wait $$server_pid 2>/dev/null || true' EXIT; \
		for attempt in $$(seq 1 50); do \
			if curl -s -o /dev/null "$(BASE_URL)/docs"; then break; fi; \
			sleep 0.1; \
		done; \
		curl -sS -o /dev/null "$(BASE_URL)/docs"; \
		: > "$(TMP_PREFIX)-statuses.txt"; \
		for request in $$(seq 1 50); do \
			curl -sS -o /dev/null -w "%{http_code}\n" -X PUT \
				"$(BASE_URL)/v1/couriers/$(COURIER_1)/location" \
				-H "Content-Type: application/json" \
				-d "{\"latitude\":48.85,\"longitude\":2.$$request}" \
				>> "$(TMP_PREFIX)-statuses.txt"; \
		done; \
		test "$$(grep -c '^200$$' "$(TMP_PREFIX)-statuses.txt")" = "30"; \
		test "$$(grep -c '^429$$' "$(TMP_PREFIX)-statuses.txt")" = "20"; \
		limited_result=$$(curl -sS -D "$(TMP_PREFIX)-429-headers.txt" \
			-o "$(TMP_PREFIX)-429.json" -w "%{http_code} %{content_type}" -X PUT \
			"$(BASE_URL)/v1/couriers/$(COURIER_1)/location" \
			-H "Content-Type: application/json" \
			-d '{"latitude":48.85,"longitude":2.51}'); \
		test "$$limited_result" = "429 application/problem+json"; \
		retry_after=$$(sed -n 's/^[Rr]etry-[Aa]fter: \([0-9][0-9]*\).*/\1/p' "$(TMP_PREFIX)-429-headers.txt" | tr -d '\r'); \
		test "$$retry_after" -ge 1; \
		jq -e '.status == 429 and .title == "Trop de positions" and (.detail | contains("par livreur"))' \
			"$(TMP_PREFIX)-429.json" >/dev/null; \
		second_result=$$(curl -sS -o "$(TMP_PREFIX)-courier-2.json" \
			-w "%{http_code} %{content_type}" -X PUT \
			"$(BASE_URL)/v1/couriers/$(COURIER_2)/location" \
			-H "Content-Type: application/json" \
			-d '{"latitude":43.30,"longitude":3.14}'); \
		test "$$second_result" = "200 application/json"; \
		curl -sS "$(BASE_URL)/v1/couriers/$(COURIER_1)/location" \
			-o "$(TMP_PREFIX)-courier-1.json"; \
		curl -sS "$(BASE_URL)/v1/couriers/$(COURIER_2)/location" \
			-o "$(TMP_PREFIX)-courier-2-read.json"; \
		jq -e '.courierId == "$(COURIER_1)" and .latitude == 48.85 and .longitude == 2.30' \
			"$(TMP_PREFIX)-courier-1.json" >/dev/null; \
		jq -e '.courierId == "$(COURIER_2)" and .latitude == 43.30 and .longitude == 3.14' \
			"$(TMP_PREFIX)-courier-2-read.json" >/dev/null; \
		if [ "$(SHOW)" = "1" ]; then \
			echo "========== LIVREUR 1 : 50 POSITIONS =========="; \
			sort "$(TMP_PREFIX)-statuses.txt" | uniq -c | sed 's/^ *//; s/ / reponses HTTP /'; \
			echo "========== REFUS 429 =========="; \
			sed -n '/^HTTP\//p; /^[Rr]etry-[Aa]fter:/p; /^[Xx]-[Rr]ate[Ll]imit-/p' "$(TMP_PREFIX)-429-headers.txt" | tr -d '\r'; \
			jq . "$(TMP_PREFIX)-429.json"; \
			echo "========== POSITIONS COURANTES =========="; \
			jq . "$(TMP_PREFIX)-courier-1.json"; \
			jq . "$(TMP_PREFIX)-courier-2-read.json"; \
		fi
	@echo "Etape 9 validee : 30 positions acceptees, 20 refusees et second livreur admis."
