SCENARIOS_DIR := ./configs/scenarios
# Standard
SCEN ?= 0-baseline
SCENARIO := $(SCENARIOS_DIR)/$(SCEN).env
RUN_ID ?= $(shell date +%Y%m%d-%H%M%S)

.PHONY: build up down

build:
	docker compose build

up:
	@echo "Using scenario: $(SCENARIO)"
	@echo "RUN_ID: $(RUN_ID)"
	SCENARIO_FILE=$(SCENARIO) RUN_ID=$(RUN_ID) docker compose up

config:
	@echo "Compose with scenario: $(SCENARIO)"
	@echo "RUN_ID: $(RUN_ID)"
	SCENARIO_FILE=$(SCENARIO) RUN_ID=$(RUN_ID) docker compose config

down:
	docker compose down -v