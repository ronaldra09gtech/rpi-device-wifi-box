#!/bin/bash
# Wait for eth0 to have an IP address before nginx starts
# This prevents nginx from failing when binding to eth0's IP

INTERFACE="eth0"
MAX_WAIT=60
WAIT_INTERVAL=2

echo "Waiting for $INTERFACE to obtain an IP address..."

elapsed=0
while [ $elapsed -lt $MAX_WAIT ]; do
    # Check if eth0 has an IPv4 address
    if ip addr show "$INTERFACE" 2>/dev/null | grep -q "inet "; then
        IP=$(ip addr show "$INTERFACE" | grep "inet " | awk '{print $2}' | cut -d'/' -f1)
        echo "$INTERFACE has IP: $IP"
        exit 0
    fi

    sleep $WAIT_INTERVAL
    elapsed=$((elapsed + WAIT_INTERVAL))
    echo "Waiting... ($elapsed/${MAX_WAIT}s)"
done

echo "Warning: $INTERFACE did not obtain an IP within ${MAX_WAIT}s"
exit 0  # Exit 0 anyway to not block nginx entirely
