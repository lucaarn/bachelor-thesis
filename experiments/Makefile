# Variablen
SCENARIO ?= 00_baseline
RUN_ID ?= $(shell date +%Y%m%d-%H%M%S)

# Variablen aus Szenario-Datei extrahieren
SCENARIO_FILE := ./configs/scenarios/$(SCENARIO).env
# Publisher/Subscriber
PUBS ?= $(shell grep '^PUBLISHERS=' $(SCENARIO_FILE) 2>/dev/null | cut -d'=' -f2 || echo 1)
SUBS ?= $(shell grep '^SUBSCRIBERS=' $(SCENARIO_FILE) 2>/dev/null | cut -d'=' -f2 || echo 1)
# Security (true/false)
SECURITY ?= $(shell grep '^SECURITY=' $(SCENARIO_FILE) 2>/dev/null | cut -d'=' -f2 || echo 1)
ifeq ($(SECURITY),true)
    MQTT_CONFIG_FILE := mosquitto-secure.conf
    MQTT_PORT := 8883
    NATS_CONFIG_FILE := nats-server-secure.conf
else
    MQTT_CONFIG_FILE := mosquitto.conf
    MQTT_PORT := 1883
    NATS_CONFIG_FILE := nats-server.conf
endif

.PHONY: build mqtt nats down certs

build:
	docker compose --profile mqtt --profile nats build

mqtt:
	SCENARIO=$(SCENARIO) \
	RUN_ID=$(RUN_ID) \
	BROKER_TYPE=mqtt \
	MQTT_CONFIG_FILE=$(MQTT_CONFIG_FILE) \
	MQTT_PORT=$(MQTT_PORT) \
	docker compose --profile mqtt up --scale mqtt-publisher=$(PUBS) --scale mqtt-subscriber=$(SUBS)

nats:
	SCENARIO=$(SCENARIO) \
	RUN_ID=$(RUN_ID) \
	BROKER_TYPE=nats \
	NATS_CONFIG_FILE=$(NATS_CONFIG_FILE) \
	docker compose --profile nats up --scale nats-publisher=$(PUBS) --scale nats-subscriber=$(SUBS)

down:
	docker compose --profile mqtt --profile nats down -v

certs:
	@rm -rf configs/mqtt/certs configs/nats/certs
	@./scripts/generate-certs.sh