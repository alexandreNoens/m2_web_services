SHELL := /bin/bash

ROOT := ../..
DATABASE_URL ?= postgresql+psycopg://miamzy:miamzy@localhost:5432/miamzy

.PHONY: help check

help:
	@echo "Commandes disponibles :"
	@echo "  make check  - Reinitialiser la base et lancer les 6 tests automatiques"

check:
	@docker compose -f "$(ROOT)/docker-compose.yml" up -d --wait postgres
	@cd "$(ROOT)" && DATABASE_URL="$(DATABASE_URL)" \
		.venv/bin/python -m pytest -v --disable-warnings tests/test_integration.py
