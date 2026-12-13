SHELL := /bin/bash

ROOT := ../../..

.PHONY: check proof

check:
	@$(MAKE) -C $(ROOT) test

proof:
	@set -o pipefail; $(MAKE) -C $(ROOT) test | tee tests_securite.txt
