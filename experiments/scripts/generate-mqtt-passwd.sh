#!/bin/bash

set -e

PASSWD_FILE="configs/mqtt/passwd"

# Verzeichnis erstellen
mkdir -p "$(dirname "$PASSWD_FILE")"

# Password file erstellen mit mosquitto_passwd
docker run --rm -v "$(pwd)/$PASSWD_FILE:/passwd" eclipse-mosquitto:2 \
    mosquitto_passwd -c -b /passwd username password