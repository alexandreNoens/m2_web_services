SHELL := /bin/bash

ROOT := ../../..
ENV_FILE := $(ROOT)/.env

.PHONY: help check proof run

help:
	@echo "Commandes disponibles :"
	@echo "  make check - Verifier que les secrets sont hors des fichiers suivis"
	@echo "  make proof - Generer la sortie d'audit a capturer"

check:
	@$(MAKE) --no-print-directory run CAPTURE=0

proof:
	@$(MAKE) --no-print-directory run CAPTURE=1

run:
	@set -euo pipefail; \
		test -f "$(ENV_FILE)"; \
		set -a; source "$(ENV_FILE)"; set +a; \
		test -n "$$DATABASE_URL"; \
		test "$${#JWT_SECRET}" -ge 32; \
		(cd "$(ROOT)" && git check-ignore -q .env); \
		! (cd "$(ROOT)" && git grep -nE "JWT_SECRET[[:space:]]*=[[:space:]]*['\"]" -- app); \
		! (cd "$(ROOT)" && git grep -n 'postgresql+psycopg://' -- app docker-compose.yml); \
		{ \
			echo 'Configuration courante : OK (variables definies, valeurs masquees)'; \
			echo '.env est ignore par Git : OK'; \
			echo 'JWT_SECRET fait au moins 32 caracteres : OK'; \
			echo 'Audit de l historique Git (sans afficher de secret) :'; \
			(cd "$(ROOT)" && git log --all -S'JWT_SECRET = "' --format='%h %s'); \
		} | tee historique_et_configuration.txt; \
		if [ "$(CAPTURE)" = 0 ]; then rm -f historique_et_configuration.txt; fi
	@echo "Etape 9 validee : les secrets actifs ne sont pas suivis par Git."
