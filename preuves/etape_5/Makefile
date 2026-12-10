SHELL := /bin/bash

BASE_URL := http://localhost:8000
COMPOSE_FILE := ../../docker-compose.yml
USER_ID := c0717134-f8ba-57b2-a72a-2ea5ea7b14f3
ORDER_ID := 4c637586-ea95-55b6-8910-b6254e8b2b8c
TMP_PREFIX := /tmp/miamzy-etape-5

.PHONY: help check show-proof

help:
	@echo "Commandes disponibles :"
	@echo "  make check       - Verifier automatiquement l'absence de fuite"
	@echo "  make show-proof  - Afficher la base et les reponses a capturer"

check:
	@set -eu; \
		profile_result=$$(curl -sS -o "$(TMP_PREFIX)-profile.json" -w "%{http_code} %{content_type}" \
			"$(BASE_URL)/v1/users/$(USER_ID)/profile"); \
		test "$$profile_result" = "200 application/json"; \
		jq -e 'keys | sort == ["createdAt", "firstName", "id", "lastName"]' \
			"$(TMP_PREFIX)-profile.json" >/dev/null; \
		jq -e 'has("email") or has("phone") or has("passwordHash") or has("password_hash") | not' \
			"$(TMP_PREFIX)-profile.json" >/dev/null; \
		order_result=$$(curl -sS -o "$(TMP_PREFIX)-order.json" -w "%{http_code} %{content_type}" \
			"$(BASE_URL)/v1/orders/$(ORDER_ID)"); \
		test "$$order_result" = "200 application/json"; \
		jq -e 'has("userId") and (has("user") | not)' "$(TMP_PREFIX)-order.json" >/dev/null; \
		jq -e '[paths(scalars) as $$path | getpath($$path) | strings | select(test("@example\\.test|^060000|demonstration-hash"))] | length == 0' \
			"$(TMP_PREFIX)-order.json" >/dev/null; \
		columns=$$(docker compose -f "$(COMPOSE_FILE)" exec -T postgres psql -U miamzy -d miamzy -Atc \
			"SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'users' AND column_name IN ('email', 'phone', 'password_hash');"); \
		test "$$columns" = "3"
	@echo "Etape 5 validee : donnees sensibles en base, jamais exposees par l'API."

show-proof:
	@echo "========== CHAMPS DE LA TABLE USERS =========="
	@docker compose -f "$(COMPOSE_FILE)" exec -T postgres psql -U miamzy -d miamzy -P pager=off -c \
		"SELECT column_name, data_type FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'users' ORDER BY ordinal_position;"
	@echo "========== UTILISATEUR EN BASE =========="
	@docker compose -f "$(COMPOSE_FILE)" exec -T postgres psql -U miamzy -d miamzy -P pager=off -c \
		"SELECT id, first_name, last_name, email, phone, password_hash, created_at FROM users WHERE id = '$(USER_ID)';"
	@echo "========== PROFIL PUBLIC =========="
	@curl --fail-with-body -sS "$(BASE_URL)/v1/users/$(USER_ID)/profile" | jq .
	@echo "========== COMMANDE =========="
	@curl --fail-with-body -sS "$(BASE_URL)/v1/orders/$(ORDER_ID)" | jq .
