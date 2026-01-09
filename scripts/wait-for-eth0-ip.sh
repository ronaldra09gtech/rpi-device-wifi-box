#!/bin/bash
# Wait for eth0 to have an IP address and update nginx config
# This prevents nginx from failing when binding to eth0's IP

INTERFACE="eth0"
MAX_WAIT=90
WAIT_INTERVAL=2
NGINX_CONF="/etc/nginx/sites-available/pisowifi"
NGINX_ENABLED="/etc/nginx/sites-enabled/pisowifi"

echo "Waiting for $INTERFACE to obtain an IP address..."

elapsed=0
ETH0_IP=""

while [ $elapsed -lt $MAX_WAIT ]; do
    # Check if eth0 has an IPv4 address
    if ip addr show "$INTERFACE" 2>/dev/null | grep -q "inet "; then
        ETH0_IP=$(ip addr show "$INTERFACE" | grep "inet " | awk '{print $2}' | cut -d'/' -f1)
        echo "$INTERFACE has IP: $ETH0_IP"
        break
    fi

    sleep $WAIT_INTERVAL
    elapsed=$((elapsed + WAIT_INTERVAL))
    echo "Waiting... ($elapsed/${MAX_WAIT}s)"
done

if [ -z "$ETH0_IP" ]; then
    echo "Warning: $INTERFACE did not obtain an IP within ${MAX_WAIT}s"
    echo "Nginx may fail to start if it requires eth0 binding"
    exit 0
fi

# Update nginx config with actual eth0 IP
if [ -f "$NGINX_CONF" ]; then
    echo "Updating nginx config with eth0 IP: $ETH0_IP"

    # Replace any IP in the eth0 listen directive (pattern: listen X.X.X.X:80 where X is not 10.0.0.1)
    # Match IPs that start with 192.168 or similar WAN IPs
    sed -i "s/listen [0-9]\{1,3\}\.[0-9]\{1,3\}\.[0-9]\{1,3\}\.[0-9]\{1,3\}:80;/listen ${ETH0_IP}:80;/g" "$NGINX_CONF"

    # But restore the wlan0 captive portal IP (10.0.0.1)
    # Find the first 'listen' in the captive portal block and ensure it's 10.0.0.1
    sed -i '0,/listen.*:80 default_server;/s/listen [0-9.]*:80 default_server;/listen 10.0.0.1:80 default_server;/' "$NGINX_CONF"

    echo "Nginx config updated successfully"

    # Test nginx config
    if nginx -t 2>/dev/null; then
        echo "Nginx configuration test passed"
    else
        echo "Warning: Nginx configuration test failed"
    fi
else
    echo "Warning: Nginx config file not found at $NGINX_CONF"
fi

exit 0
