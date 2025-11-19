SCENARIOS_DIR := ./configs/scenarios
# Variables
SCEN ?= 0-baseline
SCENARIO := $(SCENARIOS_DIR)/$(SCEN).env
RUN_ID ?= $(shell date +%Y%m%d-%H%M%S)
NET ?= none
PUBS ?= 1
SUBS ?= 1

.PHONY: build mqtt nats down

build:
	docker compose --profile mqtt --profile nats build

mqtt:
	@echo "Running MQTT experiment"
	@echo "Using scenario: $(SCENARIO)"
	@echo "RUN_ID: $(RUN_ID)"
	@echo "SCALE: $(PUBS) publisher(s), $(SUBS) subscriber(s)"
	SCENARIO_FILE=$(SCENARIO) RUN_ID=$(RUN_ID) BROKER_TYPE=mqtt NETWORK_TYPE=$(NET) PUBLISHERS=$(PUBS) SUBSCRIBERS=$(SUBS) docker compose --profile mqtt up --scale mqtt-publisher=$(PUBS) --scale mqtt-subscriber=$(SUBS)

nats:
	@echo "Running NATS experiment"
	@echo "Using scenario: $(SCENARIO)"
	@echo "RUN_ID: $(RUN_ID)"
	@echo "SCALE: $(PUBS) publisher(s), $(SUBS) subscriber(s)"
	SCENARIO_FILE=$(SCENARIO) RUN_ID=$(RUN_ID) BROKER_TYPE=nats NETWORK_TYPE=$(NET) PUBLISHERS=$(PUBS) SUBSCRIBERS=$(SUBS) docker compose --profile nats up --scale nats-publisher=$(PUBS) --scale nats-subscriber=$(SUBS)

config:
	@echo "Compose with scenario: $(SCENARIO)"
	@echo "RUN_ID: $(RUN_ID)"
	SCENARIO_FILE=$(SCENARIO) RUN_ID=$(RUN_ID) PUBLISHERS=$(PUBS) SUBSCRIBERS=$(SUBS) docker compose config

down:
	docker compose --profile mqtt --profile nats down -v