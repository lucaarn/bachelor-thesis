#!/bin/bash

NETWORK_TYPE=${NETWORK_TYPE:-"none"}
INTERFACE=${INTERFACE:-"eth0"}

if [ "$NETWORK_TYPE" = "none" ]; then
    echo "No network emulation"
    exit 0
fi

tc qdisc del dev $INTERFACE root 2>/dev/null || true

case $NETWORK_TYPE in
  "4g")
    tc qdisc add dev $INTERFACE root netem \
        delay 40ms 10ms distribution normal \
        loss 1% \
        rate 20mbit
    echo "4G: 40ms±10ms, 1% loss, 20Mbps"
    ;;
  "5g")
    tc qdisc add dev $INTERFACE root netem \
        delay 15ms 5ms distribution normal \
        loss 0.2% \
        rate 100mbit
    echo "5G: 15ms±5ms, 0.2% loss, 100Mbps"
    ;;
  *)
    echo "Unknown network type: $NETWORK_TYPE"
    ;;
esac