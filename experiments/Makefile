# Variablen
SCENARIO ?= 00_baseline
RUN_ID ?= $(shell date +%Y%m%d-%H%M%S)

# Publisher/Subscriber aus Szenario extrahieren
SCENARIO_FILE := ./configs/scenarios/$(SCENARIO).env
PUBS ?= $(shell grep '^PUBLISHERS=' $(SCENARIO_FILE) 2>/dev/null | cut -d'=' -f2 || echo 1)
SUBS ?= $(shell grep '^SUBSCRIBERS=' $(SCENARIO_FILE) 2>/dev/null | cut -d'=' -f2 || echo 1)

.PHONY: build mqtt nats down

build:
	docker compose --profile mqtt --profile nats build

mqtt:
	SCENARIO=$(SCENARIO) RUN_ID=$(RUN_ID) BROKER_TYPE=mqtt PUBLISHERS=$(PUBS) SUBSCRIBERS=$(SUBS) docker compose --profile mqtt up --scale mqtt-publisher=$(PUBS) --scale mqtt-subscriber=$(SUBS)

nats:
	SCENARIO_FILE=$(SCENARIO) RUN_ID=$(RUN_ID) BROKER_TYPE=nats PUBLISHERS=$(PUBS) SUBSCRIBERS=$(SUBS) docker compose --profile nats up --scale nats-publisher=$(PUBS) --scale nats-subscriber=$(SUBS)

down:
	docker compose --profile mqtt --profile nats down -v