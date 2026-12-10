SHELL := /bin/bash

BASE_URL := http://localhost:8000
RUN_ID := $(shell date +%s%N)
CLIENT_OCTET := $(shell expr $$(date +%N) % 200 + 20)
CLIENT_IP := 127.0.0.$(CLIENT_OCTET)
OTHER_IP := 127.0.1.$(CLIENT_OCTET)
TMP_PREFIX := /tmp/miamzy-etape-6-$(RUN_ID)

.PHONY: help check rate-limit

help:
	@echo "Commandes disponibles :"
	@echo "  make check       - Verifier automatiquement toute la limitation"
	@echo "  make rate-limit  - Afficher le bilan de 200 requetes et la reponse 429"

check:
	@set -eu; \
		: > "$(TMP_PREFIX)-statuses.txt"; \
		for request in $$(seq 1 200); do \
			curl --interface "$(CLIENT_IP)" -sS -o /dev/null -w "%{http_code}\n" \
				"$(BASE_URL)/v1/orders?limit=1" >> "$(TMP_PREFIX)-statuses.txt"; \
		done; \
		test "$$(sort "$(TMP_PREFIX)-statuses.txt" | uniq -c | awk '$$2 == 200 {print $$1}')" = "100"; \
		test "$$(sort "$(TMP_PREFIX)-statuses.txt" | uniq -c | awk '$$2 == 429 {print $$1}')" = "100"; \
		result=$$(curl --interface "$(CLIENT_IP)" -sS -D "$(TMP_PREFIX)-headers.txt" \
			-o "$(TMP_PREFIX)-response.json" -w "%{http_code} %{content_type}" \
			"$(BASE_URL)/v1/orders?limit=1"); \
		test "$$result" = "429 application/problem+json"; \
		retry_after=$$(awk 'BEGIN {IGNORECASE=1} /^retry-after:/ {gsub("\r", "", $$2); print $$2}' "$(TMP_PREFIX)-headers.txt"); \
		test "$$retry_after" -ge 1; \
		jq -e '.status == 429 and .instance == "/v1/orders" and (.detail | contains("Reessayez dans"))' \
			"$(TMP_PREFIX)-response.json" >/dev/null; \
		second_status=$$(curl --interface "$(OTHER_IP)" -sS -o /dev/null -w "%{http_code}" \
			"$(BASE_URL)/v1/orders?limit=1"); \
		test "$$second_status" = "200"
	@echo "Etape 6 validee : 100 succes, 100 refus 429, Retry-After present et second client admis."

rate-limit:
	@set -eu; \
		: > "$(TMP_PREFIX)-statuses.txt"; \
		for request in $$(seq 1 200); do \
			curl --interface "$(CLIENT_IP)" -sS -o /dev/null -w "%{http_code}\n" \
				"$(BASE_URL)/v1/orders?limit=1" >> "$(TMP_PREFIX)-statuses.txt"; \
		done; \
		echo "========== BILAN DES 200 REQUETES =========="; \
		sort "$(TMP_PREFIX)-statuses.txt" | uniq -c | awk '{print $$1 " reponses HTTP " $$2}'; \
		curl --interface "$(CLIENT_IP)" -sS -D "$(TMP_PREFIX)-headers.txt" \
			-o "$(TMP_PREFIX)-response.json" "$(BASE_URL)/v1/orders?limit=1"; \
		echo "========== REPONSE APRES LA LIMITE =========="; \
		awk 'BEGIN {IGNORECASE=1} /^HTTP\/|^content-type:|^retry-after:|^x-ratelimit-/ {gsub("\r", ""); print}' \
			"$(TMP_PREFIX)-headers.txt"; \
		jq . "$(TMP_PREFIX)-response.json"; \
		echo "========== DEUXIEME CLIENT =========="; \
		status=$$(curl --interface "$(OTHER_IP)" -sS -o /dev/null -w "%{http_code}" \
			"$(BASE_URL)/v1/orders?limit=1"); \
		echo "Adresse $(OTHER_IP) : HTTP $$status"
