SHELL := /bin/bash

BASE_URL := http://localhost:8000
RESTAURANT_ID := abedf6ef-f9d1-5e09-a215-9b8530374385
USER_ID := c0717134-f8ba-57b2-a72a-2ea5ea7b14f3
MENU_ITEM_ID := b7138268-6bcf-5175-804d-c83bd11cf13c
WITHOUT_PROMO := {"userId":"$(USER_ID)","items":[{"menuItemId":"$(MENU_ITEM_ID)","quantity":2}]}
WITH_PROMO := {"userId":"$(USER_ID)","items":[{"menuItemId":"$(MENU_ITEM_ID)","quantity":2}],"promoCode":"BIENVENUE10"}
INVALID_PROMO := {"userId":"$(USER_ID)","items":[{"menuItemId":"$(MENU_ITEM_ID)","quantity":2}],"promoCode":"INCONNU"}
TMP_PREFIX := /tmp/miamzy-etape-7

.PHONY: help check without-promo with-promo

help:
	@echo "Commandes disponibles :"
	@echo "  make check          - Verifier la compatibilite et la remise"
	@echo "  make without-promo  - Afficher la commande sans code promo"
	@echo "  make with-promo     - Afficher la meme commande avec BIENVENUE10"

check:
	@set -eu; \
		without_result=$$(curl -sS -o "$(TMP_PREFIX)-without.json" -w "%{http_code} %{content_type}" \
			-X POST "$(BASE_URL)/v1/restaurants/$(RESTAURANT_ID)/orders" \
			-H "Content-Type: application/json" -d '$(WITHOUT_PROMO)'); \
		test "$$without_result" = "201 application/json"; \
		with_result=$$(curl -sS -o "$(TMP_PREFIX)-with.json" -w "%{http_code} %{content_type}" \
			-X POST "$(BASE_URL)/v1/restaurants/$(RESTAURANT_ID)/orders" \
			-H "Content-Type: application/json" -d '$(WITH_PROMO)'); \
		test "$$with_result" = "201 application/json"; \
		jq -e '.totalAmountCents == 1780 and .items[0].unitPriceCents == 890 and .items[0].quantity == 2' \
			"$(TMP_PREFIX)-without.json" >/dev/null; \
		jq -e '.totalAmountCents == 1602 and .items[0].unitPriceCents == 890 and .items[0].quantity == 2' \
			"$(TMP_PREFIX)-with.json" >/dev/null; \
		jq -se 'all(.[]; .restaurantId == "$(RESTAURANT_ID)" and .userId == "$(USER_ID)" and .status == "pending_payment" and .currency == "EUR")' \
			"$(TMP_PREFIX)-without.json" "$(TMP_PREFIX)-with.json" >/dev/null; \
		jq -e 'keys | sort == ["createdAt", "currency", "id", "items", "restaurantId", "status", "totalAmountCents", "updatedAt", "userId"]' \
			"$(TMP_PREFIX)-without.json" >/dev/null; \
		jq -e 'keys | sort == ["createdAt", "currency", "id", "items", "restaurantId", "status", "totalAmountCents", "updatedAt", "userId"]' \
			"$(TMP_PREFIX)-with.json" >/dev/null; \
		jq -se 'all(.[]; (.items[0] | keys | sort) == ["menuItemId", "name", "quantity", "unitPriceCents"])' \
			"$(TMP_PREFIX)-without.json" "$(TMP_PREFIX)-with.json" >/dev/null; \
		jq -se 'all(.[]; .items[0].menuItemId == "$(MENU_ITEM_ID)" and .items[0].name == "Burger classique")' \
			"$(TMP_PREFIX)-without.json" "$(TMP_PREFIX)-with.json" >/dev/null; \
		invalid_result=$$(curl -sS -o "$(TMP_PREFIX)-invalid.json" -w "%{http_code} %{content_type}" \
			-X POST "$(BASE_URL)/v1/restaurants/$(RESTAURANT_ID)/orders" \
			-H "Content-Type: application/json" -d '$(INVALID_PROMO)'); \
		test "$$invalid_result" = "422 application/problem+json"; \
		jq -e '.status == 422 and .title == "Code promotionnel invalide" and (.detail | contains("inconnu ou inactif")) and (keys | sort == ["detail", "instance", "status", "title", "type"])' \
			"$(TMP_PREFIX)-invalid.json" >/dev/null
	@echo "Etape 7 validee : 1780 cents sans promo, 1602 avec BIENVENUE10, contrat v1 preserve."

without-promo:
	@echo "========== REQUETE SANS CODE PROMO =========="
	@echo '$(WITHOUT_PROMO)' | jq .
	@echo "========== REPONSE HTTP 201 =========="
	@curl --fail-with-body -sS -X POST "$(BASE_URL)/v1/restaurants/$(RESTAURANT_ID)/orders" \
		-H "Content-Type: application/json" -d '$(WITHOUT_PROMO)' | jq .

with-promo:
	@echo "========== REQUETE AVEC BIENVENUE10 (-10 %) =========="
	@echo '$(WITH_PROMO)' | jq .
	@echo "========== REPONSE HTTP 201 =========="
	@curl --fail-with-body -sS -X POST "$(BASE_URL)/v1/restaurants/$(RESTAURANT_ID)/orders" \
		-H "Content-Type: application/json" -d '$(WITH_PROMO)' | jq .
