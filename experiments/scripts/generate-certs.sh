#!/bin/bash

set -e

MQTT_DIR="configs/mqtt/certs"
NATS_DIR="configs/nats/certs"

# Verzeichnisse erstellen
mkdir -p "$MQTT_DIR" "$NATS_DIR"


# CA Extensions File
cat > "$MQTT_DIR/ca_ext.cnf" << EOF
[ca]
basicConstraints = critical,CA:TRUE
keyUsage = critical,keyCertSign,cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always,issuer
EOF

# CA Key und Certificate mit Extensions
openssl genrsa -out "$MQTT_DIR/ca.key" 4096
openssl req -new -x509 -days 3650 -key "$MQTT_DIR/ca.key" -out "$MQTT_DIR/ca.crt" \
    -subj "/C=DE/ST=Lower Saxony/L=Wolfenbuettel/O=PubSub/CN=CA" \
    -extensions ca -config "$MQTT_DIR/ca_ext.cnf"


# Server Extensions File
cat > "$MQTT_DIR/server_ext.cnf" << EOF
[server]
basicConstraints = CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = DNS:mqtt-broker,DNS:localhost,IP:127.0.0.1
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer
EOF

# Server Key
openssl genrsa -out "$MQTT_DIR/server.key" 4096

# Server CSR
openssl req -new -key "$MQTT_DIR/server.key" -out "$MQTT_DIR/server.csr" \
    -subj "/C=DE/ST=Lower Saxony/L=Wolfenbuettel/O=PubSub/CN=mqtt-broker"

# Server Certificate mit Extensions
openssl x509 -req -in "$MQTT_DIR/server.csr" -CA "$MQTT_DIR/ca.crt" \
    -CAkey "$MQTT_DIR/ca.key" -CAcreateserial -out "$MQTT_DIR/server.crt" -days 3650 \
    -extfile "$MQTT_DIR/server_ext.cnf" -extensions server


# Kopieren für NATS
cp "$MQTT_DIR/ca.crt" "$NATS_DIR/"
cp "$MQTT_DIR/ca.key" "$NATS_DIR/"
cp "$MQTT_DIR/server.key" "$NATS_DIR/"
cp "$MQTT_DIR/server_ext.cnf" "$NATS_DIR"

# NATS Server Certificate mit Extensions
openssl req -new -key "$NATS_DIR/server.key" -out "$NATS_DIR/server.csr" \
    -subj "/C=DE/ST=Lower Saxony/L=Wolfenbuettel/O=PubSub/CN=nats-broker"
openssl x509 -req -in "$NATS_DIR/server.csr" -CA "$NATS_DIR/ca.crt" \
    -CAkey "$NATS_DIR/ca.key" -CAcreateserial -out "$NATS_DIR/server.crt" -days 3650 \
    -extfile "$NATS_DIR/server_ext.cnf" -extensions server

# Cleanup
rm -f "$MQTT_DIR"/*.csr "$MQTT_DIR"/*.srl "$MQTT_DIR"/*.cnf
rm -f "$NATS_DIR"/*.csr "$NATS_DIR"/*.srl "$NATS_DIR"/*.cnf

# Berechtigungen
chmod 644 "$MQTT_DIR"/*.crt "$NATS_DIR"/*.crt
chmod 600 "$MQTT_DIR"/*.key "$NATS_DIR"/*.key