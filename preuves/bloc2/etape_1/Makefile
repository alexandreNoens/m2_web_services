ROOT := ../../..
PYTHON := $(ROOT)/.venv/bin/python
COMPOSE := docker compose -f $(ROOT)/docker-compose.yml

.PHONY: help setup accounts check

help:
	@echo "Commandes disponibles :"
	@echo "  make setup    - Demarrer PostgreSQL et rejouer le seed"
	@echo "  make accounts - Afficher les comptes, roles et hachages bcrypt"
	@echo "  make check    - Verifier automatiquement l'inscription et les roles"

setup:
	@$(COMPOSE) up -d postgres
	@PYTHONPATH=$(ROOT) $(PYTHON) -m app.seed

accounts: setup
	@$(COMPOSE) exec -T postgres psql -U miamzy -d miamzy -P pager=off -c "SELECT email, role, left(password_hash, 7) AS password_hash_prefix FROM users WHERE email IN ('user1@example.test', 'user2@example.test', 'user3@example.test', 'user4@example.test') ORDER BY email;"

check: setup
	@PYTHONPATH=$(ROOT) $(PYTHON) -m pytest -q $(ROOT)/tests/test_integration.py::test_registration_forces_client_role_and_never_exposes_password
