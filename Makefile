SHELL := /bin/bash

.PHONY: test

test:
	@set -euo pipefail; \
		set -a; source .env; set +a; \
		docker compose up -d --wait postgres; \
		.venv/bin/python -m app.seed >/dev/null; \
		.venv/bin/python -m pytest -v --disable-warnings tests
