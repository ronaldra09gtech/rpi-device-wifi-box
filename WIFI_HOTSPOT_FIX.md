# WiFi Hotspot Auto-Start Fix

This document explains the fix for the WiFi hotspot not starting automatically on boot.

## Problem

After reboot, the WiFi hotspot (using built-in wlan0) was not turning on automatically. The issues were:

1. **WiFi soft-blocked by rfkill** - System was blocking WiFi on boot
2. **wlan0 interface not coming up** - Interface was DOWN when services tried to start
3. **Service startup order** - hostapd and dnsmasq were starting before wlan0 was ready

## Solution

Created a new systemd service `wlan0-setup.service` that:

1. **Runs before hostapd** - Ensures wlan0 is ready before WiFi AP starts
2. **Unblocks WiFi** - Automatically runs `rfkill unblock wifi` on boot
3. **Configures interface** - Brings up wlan0 and assigns IP address 10.0.0.1/24
4. **Proper dependencies** - hostapd and dnsmasq now wait for wlan0-setup to complete

## Files Created/Modified

### 1. wlan0-setup.service
Location: `/etc/systemd/system/wlan0-setup.service`

```ini
[Unit]
Description=Setup wlan0 for Access Point
Before=hostapd.service
After=network-pre.target
Wants=network-pre.target

[Service]
Type=oneshot
RemainAfterExit=yes

# Unblock WiFi
ExecStartPre=/usr/sbin/rfkill unblock wifi

# Bring up interface
ExecStart=/usr/sbin/ip link set wlan0 up

# Assign IP address
ExecStart=/usr/sbin/ip addr flush dev wlan0
ExecStart=/usr/sbin/ip addr add 10.0.0.1/24 dev wlan0

# Bring down on stop
ExecStop=/usr/sbin/ip addr flush dev wlan0
ExecStop=/usr/sbin/ip link set wlan0 down

[Install]
WantedBy=multi-user.target
```

### 2. hostapd Service Override
Location: `/etc/systemd/system/hostapd.service.d/override.conf`

```ini
[Unit]
After=wlan0-setup.service
Requires=wlan0-setup.service

[Service]
Restart=on-failure
RestartSec=5
```

### 3. dnsmasq Service Override
Location: `/etc/systemd/system/dnsmasq.service.d/override.conf`

```ini
[Unit]
After=wlan0-setup.service hostapd.service
Requires=wlan0-setup.service

[Service]
Restart=on-failure
RestartSec=5
```

## Startup Order

The new service dependency chain ensures proper startup order:

```
1. network-pre.target
   ↓
2. wlan0-setup.service (unblock WiFi, bring up wlan0, assign IP)
   ↓
3. hostapd.service (start WiFi Access Point)
   ↓
4. dnsmasq.service (start DHCP/DNS server)
```

## Verification Commands

### Check Service Status

```bash
# Check all services
sudo systemctl status wlan0-setup
sudo systemctl status hostapd
sudo systemctl status dnsmasq

# Verify all are enabled for boot
systemctl is-enabled wlan0-setup hostapd dnsmasq
```

### Check WiFi Status

```bash
# Check rfkill status (should show "Soft blocked: no")
sudo rfkill list all

# Check wlan0 interface (should show "UP" and "10.0.0.1")
ip addr show wlan0

# Check WiFi AP details
sudo iw dev wlan0 info
```

### Check Dependencies

```bash
# View service dependencies
systemctl list-dependencies hostapd.service
systemctl list-dependencies dnsmasq.service
```

## Manual Troubleshooting

If the hotspot still doesn't start after reboot:

### 1. Check rfkill

```bash
sudo rfkill list all
# If WiFi is blocked:
sudo rfkill unblock wifi
```

### 2. Manually start wlan0-setup

```bash
sudo systemctl start wlan0-setup
sudo systemctl status wlan0-setup
```

### 3. Check wlan0 interface

```bash
ip addr show wlan0
# Should show:
# - state UP
# - inet 10.0.0.1/24

# If not up, bring it up manually:
sudo ip link set wlan0 up
sudo ip addr add 10.0.0.1/24 dev wlan0
```

### 4. Restart services in order

```bash
sudo systemctl restart wlan0-setup
sudo systemctl restart hostapd
sudo systemctl restart dnsmasq
```

### 5. Check logs

```bash
# wlan0-setup logs
sudo journalctl -u wlan0-setup -n 50

# hostapd logs
sudo journalctl -u hostapd -n 50

# dnsmasq logs
sudo journalctl -u dnsmasq -n 50
```

## Testing the Fix

To test that the fix works:

```bash
# Reboot the system
sudo reboot

# After reboot, check that all services started:
sudo systemctl status wlan0-setup hostapd dnsmasq

# Verify WiFi is broadcasting
sudo iw dev wlan0 info

# Try to connect with a device
# - SSID: Piso_WiFi
# - Password: None (Open network)
# - Should get IP in range 10.0.0.2-10.0.0.100
```

## Installation

The fix has been integrated into the main `install.sh` script at:
- **Step 5.5**: Creates wlan0-setup service
- **Step 6**: Adds hostapd service override
- **Step 7**: Adds dnsmasq service override

For new installations, simply run:

```bash
cd /home/piso/pldt_wifi_box/rpi-device
sudo ./install.sh
```

For existing installations, the services have already been created and configured on your system.

## Network Configuration

- **WiFi Interface**: wlan0
- **IP Address**: 10.0.0.1/24
- **SSID**: Piso_WiFi
- **Security**: Open (no password)
- **Channel**: 6 (2437 MHz)
- **DHCP Range**: 10.0.0.2 - 10.0.0.100

## Related Files

- `/etc/hostapd/hostapd.conf` - WiFi AP configuration
- `/etc/dnsmasq.conf` - DHCP/DNS configuration
- `/etc/dhcpcd.conf` - Contains `denyinterfaces wlan0`
- `/etc/network/interfaces.d/wlan0` - Static IP configuration (not used by systemd)

## Notes

- The fix uses systemd services instead of `/etc/network/interfaces.d/wlan0` because Raspberry Pi OS uses dhcpcd by default
- rfkill unblock is necessary because some Raspberry Pi models soft-block WiFi on boot
- The `RemainAfterExit=yes` setting keeps the service active so dependencies work correctly
- Auto-restart is enabled for hostapd and dnsmasq to handle transient failures

## Support

If you continue to have issues:

1. Check system logs: `sudo journalctl -b`
2. Verify wlan0 exists: `ip link show`
3. Check for conflicting services: `systemctl list-units | grep -i wpa`
4. Ensure firmware is up to date: `sudo rpi-update`

## Credits

Fix implemented: 2025-12-10
System: Raspberry Pi with built-in WiFi (wlan0)
