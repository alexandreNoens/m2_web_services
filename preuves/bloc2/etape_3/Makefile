SHELL := /bin/bash

ROOT := ../../..
PYTHON := .venv/bin/python
COMPOSE := docker compose -f $(ROOT)/docker-compose.yml
PORT ?= 8103
BASE_URL := http://127.0.0.1:$(PORT)
TMP_PREFIX := /tmp/miamzy-bloc2-etape-3

.PHONY: help check role-tampered unsigned-token other-key-token run

help:
	@echo "Commandes disponibles :"
	@echo "  make check           - Verifier les trois falsifications de JWT"
	@echo "  make role-tampered   - Afficher le refus du role modifie"
	@echo "  make unsigned-token  - Afficher le refus du jeton non signe"
	@echo "  make other-key-token - Afficher le refus d'une autre cle"

check:
	@$(MAKE) --no-print-directory run SHOW=0

role-tampered:
	@$(MAKE) --no-print-directory run SHOW=role

unsigned-token:
	@$(MAKE) --no-print-directory run SHOW=unsigned

other-key-token:
	@$(MAKE) --no-print-directory run SHOW=other-key

run:
	@set -eu; \
		$(COMPOSE) up -d --wait postgres >/dev/null; \
		(cd "$(ROOT)" && $(PYTHON) -m app.seed >/dev/null); \
		(cd "$(ROOT)" && exec $(PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port "$(PORT)") >"$(TMP_PREFIX)-server.log" 2>&1 & \
		server_pid=$$!; \
		trap 'kill $$server_pid 2>/dev/null || true; wait $$server_pid 2>/dev/null || true' EXIT; \
		for attempt in $$(seq 1 50); do curl -s -o /dev/null "$(BASE_URL)/docs" && break; sleep 0.1; done; \
		valid_token=$$(curl -sS -X POST "$(BASE_URL)/v1/auth/login" -H 'Content-Type: application/json' -d '{"email":"user1@example.test","password":"MiamzyDemo123!"}' | jq -r .accessToken); \
		role_tampered_token=$$(cd "$(ROOT)" && VALID_TOKEN="$$valid_token" $(PYTHON) -c 'import base64, json, os; header, payload, signature = os.environ["VALID_TOKEN"].split("."); data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))); data["role"] = "admin"; changed = base64.urlsafe_b64encode(json.dumps(data, separators=(",", ":")).encode()).decode().rstrip("="); print(f"{header}.{changed}.{signature}")'); \
		unsigned_token=$$(cd "$(ROOT)" && VALID_TOKEN="$$valid_token" $(PYTHON) -c 'import base64, json, os; _, payload, _ = os.environ["VALID_TOKEN"].split("."); header = base64.urlsafe_b64encode(b"{\"alg\":\"none\",\"typ\":\"JWT\"}").decode().rstrip("="); print(f"{header}.{payload}.")'); \
		other_key_token=$$(cd "$(ROOT)" && $(PYTHON) -c 'from datetime import datetime, timedelta, timezone; import jwt, secrets; from app.main import JWT_ALGORITHM; now = datetime.now(timezone.utc); print(jwt.encode({"sub":"c0717134-f8ba-57b2-a72a-2ea5ea7b14f3","role":"admin","iat":now,"exp":now + timedelta(minutes=15)}, secrets.token_urlsafe(48), algorithm=JWT_ALGORITHM))'); \
		for attack in role_tampered unsigned other_key; do \
			eval "token=\$${attack}_token"; \
			result=$$(curl -sS -o "$(TMP_PREFIX)-$$attack.json" -w "%{http_code} %{content_type}" "$(BASE_URL)/v1/orders" -H "Authorization: Bearer $$token"); \
			test "$$result" = "401 application/problem+json"; \
			jq -e '.status == 401 and .title == "Non authentifie"' "$(TMP_PREFIX)-$$attack.json" >/dev/null; \
		done; \
		if [ "$(SHOW)" = "role" ]; then jq . "$(TMP_PREFIX)-role_tampered.json"; fi; \
		if [ "$(SHOW)" = "unsigned" ]; then jq . "$(TMP_PREFIX)-unsigned.json"; fi; \
		if [ "$(SHOW)" = "other-key" ]; then jq . "$(TMP_PREFIX)-other_key.json"; fi
	@echo "Etape 3 validee : les trois JWT falsifies sont refuses avec 401."
