HOST_UID := $(shell id -u)
HOST_GID := $(shell id -g)
COMPOSE := UID=$(HOST_UID) GID=$(HOST_GID) docker compose
RUN := $(COMPOSE) run --rm mechmake

.PHONY: build test lint format check shell

build:
	$(COMPOSE) build

test:
	$(RUN) pytest

lint:
	$(RUN) ruff check .

format:
	$(RUN) ruff format .

check: lint test

shell:
	$(RUN) bash
