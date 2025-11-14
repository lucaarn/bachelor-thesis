SCENARIOS_DIR := ./configs/scenarios
# Variables
SCEN ?= 0-baseline
SCENARIO := $(SCENARIOS_DIR)/$(SCEN).env
RUN_ID ?= $(shell date +%Y%m%d-%H%M%S)
NET ?= none
PUBS ?= 1
SUBS ?= 1
SCALE := --scale mqtt-publisher=$(PUBS) --scale mqtt-subscriber=$(SUBS)

.PHONY: build up down

build:
	docker compose build

up:
	@echo "Using scenario: $(SCENARIO)"
	@echo "RUN_ID: $(RUN_ID)"
	@echo "SCALE: $(SCALE)"
	SCENARIO_FILE=$(SCENARIO) RUN_ID=$(RUN_ID) NETWORK_TYPE=$(NET) PUBLISHERS=$(PUBS) SUBSCRIBERS=$(SUBS) docker compose up $(SCALE)

config:
	@echo "Compose with scenario: $(SCENARIO)"
	@echo "RUN_ID: $(RUN_ID)"
	SCENARIO_FILE=$(SCENARIO) RUN_ID=$(RUN_ID) PUBLISHERS=$(PUBS) SUBSCRIBERS=$(SUBS) docker compose config

down:
	docker compose down -v