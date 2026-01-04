#!/bin/bash

# Install Piso WiFi Backend as systemd service

echo "Installing Piso WiFi Backend Service..."

# Copy service file
sudo cp piso-wifi-backend.service /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable piso-wifi-backend

# Start service
sudo systemctl start piso-wifi-backend

# Check status
echo ""
echo "Service installed and started!"
echo "Check status with: sudo systemctl status piso-wifi-backend"
echo "View logs with: sudo journalctl -u piso-wifi-backend -f"
