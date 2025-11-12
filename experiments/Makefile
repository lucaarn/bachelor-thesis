SCENARIOS_DIR := ./configs/scenarios
# Variables
SCEN ?= 0-baseline
SCENARIO := $(SCENARIOS_DIR)/$(SCEN).env
RUN_ID ?= $(shell date +%Y%m%d-%H%M%S)
PUBLISHERS ?= 1
SUBSCRIBERS ?= 1
SCALE := --scale mqtt-publisher=$(PUBLISHERS) --scale mqtt-subscriber=$(SUBSCRIBERS)

.PHONY: build up down

build:
	docker compose build

up:
	@echo "Using scenario: $(SCENARIO)"
	@echo "RUN_ID: $(RUN_ID)"
	@echo "SCALE: $(SCALE)"
	SCENARIO_FILE=$(SCENARIO) RUN_ID=$(RUN_ID) PUBLISHERS=$(PUBLISHERS) SUBSCRIBERS=$(SUBSCRIBERS) docker compose up $(SCALE)

config:
	@echo "Compose with scenario: $(SCENARIO)"
	@echo "RUN_ID: $(RUN_ID)"
	SCENARIO_FILE=$(SCENARIO) RUN_ID=$(RUN_ID) PUBLISHERS=$(PUBLISHERS) SUBSCRIBERS=$(SUBSCRIBERS) docker compose config

down:
	docker compose down -v