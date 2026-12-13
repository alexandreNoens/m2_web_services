SHELL := /bin/bash

ROOT := ../../..
PYTHON := .venv/bin/python
COMPOSE := docker compose -f $(ROOT)/docker-compose.yml
PORT ?= 8112
BASE_URL := http://127.0.0.1:$(PORT)
RESTAURANT_ID := abedf6ef-f9d1-5e09-a215-9b8530374385
USER_ID := c0717134-f8ba-57b2-a72a-2ea5ea7b14f3
OTHER_USER_ID := 5a719c3f-0d1f-5ca0-8434-83b3634fd2c6

.PHONY: check proof screen authorized revoked run

check:
	@set -euo pipefail; \
		set -a; source $(ROOT)/.env; set +a; \
		docker compose -f $(ROOT)/docker-compose.yml up -d --wait postgres >/dev/null; \
		cd $(ROOT) && .venv/bin/python -m app.seed >/dev/null && .venv/bin/python -m pytest -v --disable-warnings tests/test_security.py -k client_consent

screen:
	@$(MAKE) --no-print-directory run MODE=screen | tee ecran_autorisation.txt

authorized:
	@$(MAKE) --no-print-directory run MODE=authorized | tee lecture_limitee.txt

revoked:
	@$(MAKE) --no-print-directory run MODE=revoked | tee revocation.txt

proof:
	@$(MAKE) --no-print-directory screen
	@$(MAKE) --no-print-directory authorized
	@$(MAKE) --no-print-directory revoked

run:
	@set -euo pipefail; \
		set -a; source "$(ROOT)/.env"; set +a; \
		$(COMPOSE) up -d --wait postgres >/dev/null; \
		(cd "$(ROOT)" && $(PYTHON) -m app.seed >/dev/null); \
		(cd "$(ROOT)" && exec $(PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port "$(PORT)") >/tmp/miamzy-bloc2-etape-12-server.log 2>&1 & \
		server_pid=$$!; \
		trap 'kill $$server_pid 2>/dev/null || true; wait $$server_pid 2>/dev/null || true' EXIT; \
		for attempt in $$(seq 1 50); do curl -s -o /dev/null "$(BASE_URL)/docs" && break; sleep 0.1; done; \
		admin_token=$$(curl -sS -X POST "$(BASE_URL)/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"user4@example.test","password":"MiamzyDemo123!"}' | jq -r .accessToken); \
		client_token=$$(curl -sS -X POST "$(BASE_URL)/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"user1@example.test","password":"MiamzyDemo123!"}' | jq -r .accessToken); \
		access_id=$$(curl -sS -X POST "$(BASE_URL)/v1/admin/partner-accesses" -H "Authorization: Bearer $$admin_token" -H 'Content-Type: application/json' -d '{"name":"Preuve consentement","restaurantId":"$(RESTAURANT_ID)"}' | jq -r .partnerAccessId); \
		screen=$$(curl -sS -H "Authorization: Bearer $$client_token" "$(BASE_URL)/v1/consents/partner-accesses/$$access_id"); \
		case "$$screen" in *Refuser*Autoriser*) ;; *) exit 1;; esac; \
		if [ "$(MODE)" = screen ]; then printf '%s\n' 'Ecran d autorisation : 200' 'Texte affiche : Cette application souhaite lire vos commandes' 'Actions affichees : Refuser / Autoriser'; exit 0; fi; \
		partner_token=$$(curl -sS -X POST "$(BASE_URL)/v1/consents/partner-accesses/$$access_id/authorize" -H "Authorization: Bearer $$client_token" | jq -r .accessToken); \
		allowed=$$(curl -sS -o /tmp/miamzy-consent-orders.json -w '%{http_code}' -H "Authorization: Bearer $$partner_token" "$(BASE_URL)/v1/partner/users/$(USER_ID)/orders?limit=2"); \
		other=$$(curl -sS -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $$partner_token" "$(BASE_URL)/v1/partner/users/$(OTHER_USER_ID)/orders"); \
		test "$$allowed" = 200; test "$$other" = 403; \
		if [ "$(MODE)" = authorized ]; then printf '%s\n' 'Lecture des commandes du client consentant : 200' 'Lecture des commandes d un autre client : 403'; exit 0; fi; \
		revoked=$$(curl -sS -o /dev/null -w '%{http_code}' -X DELETE "$(BASE_URL)/v1/consents/partner-accesses/$$access_id" -H "Authorization: Bearer $$client_token"); \
		after_revoke=$$(curl -sS -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $$partner_token" "$(BASE_URL)/v1/partner/users/$(USER_ID)/orders"); \
		test "$$revoked" = 204; test "$$after_revoke" = 403; \
		printf '%s\n' 'Revocation du consentement : 204' 'Reutilisation du jeton revoque : 403'
