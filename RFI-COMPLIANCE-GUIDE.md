# PisoWiFi RFI Compliance Guide

## Overview

This document maps the PLDT WiFi-in-a-Box RFI requirements to the current implementation status of the Raspberry Pi PisoWiFi system.

---

## Hardware Specifications

| Item | Component | RFI Requirement | Current Status | Notes |
|------|-----------|-----------------|----------------|-------|
| 1 | Main Board/System | Single-Board Computer (Raspberry Pi 3/4) | **COMPLIANT** | Using Raspberry Pi 4 |
| 2 | Wireless Module | IEEE 802.11 b/g/n/ac/ax, 2.4GHz, min 300Mbps | **COMPLIANT** | RPi4 built-in WiFi + optional external AP |
| 3 | Ports | Min 1x RJ-45 WAN/LAN (10/100/1000BaseTX) | **COMPLIANT** | Gigabit Ethernet port |
| 4 | Coin Mechanism | Universal programmable coin slot (PHP 1,5,10,20) | **COMPLIANT** | GPIO-connected coin acceptor |
| 5 | Enclosure/Casing | Durable metal/plastic with key-locks, ventilation | **PENDING** | Hardware enclosure needed |
| 6 | Power Supply | 110-240V AC input, 5V/12V DC output | **COMPLIANT** | Standard RPi power + coin slot power |
| 7 | Storage | High-speed Micro SD (8GB-16GB) | **COMPLIANT** | Using 16GB+ SD card |
| 8 | Optional Peripherals | External AP, thermal printer, bill acceptor, LEDs | **PARTIAL** | LED status via GPIO supported |

---

## Software Features - Authentication & Billing

| Item | Feature | RFI Requirement | Status | Implementation |
|------|---------|-----------------|--------|----------------|
| 9 | Payment Mechanism | Time-based & Volume-based billing, configurable rates | **COMPLIANT** | `dashboard/models.py`: RatePlan model with time_minutes, data_mb, price fields |
| 10 | Captive Portal | Auto-redirect, customizable login page with branding | **COMPLIANT** | `Portal.vue`: Full captive portal with logo, rate plans display |
| 11 | Coin Integration | Direct credit on coin insert, paperless, optional vouchers | **COMPLIANT** | `CoinAcceptorService`: GPIO listener, auto session creation |
| 12 | Session Control | Real-time timer, pause/resume option | **PARTIAL** | Timer display implemented, pause/resume **TODO** |
| 13 | Multi-Currency | Accept different denominations | **COMPLIANT** | Configurable coin values in settings |

### Key Files:
- Captive Portal: `quasar-project/src/pages/Portal.vue`
- Rate Plans: `dashboard/models.py` - RatePlan model
- Coin Integration: `dashboard/services/coin_acceptor.py`
- Session Management: `dashboard/models.py` - Session model

---

## Software Features - Network & Traffic Management

| Item | Feature | RFI Requirement | Status | Implementation |
|------|---------|-----------------|--------|----------------|
| 14 | Concurrent Users | 30-200 devices | **COMPLIANT** | iptables-based, scalable architecture |
| 15 | Bandwidth Limiter | Per-user bandwidth control (1Mbps default) | **COMPLIANT** | `tc` traffic control rules per client |
| 16 | Anti-Lag System | QoS/traffic prioritization for gaming/streaming | **TODO** | Needs QoS implementation |
| 17 | Content Filtering | Block/allow website categories | **TODO** | Needs DNS filtering implementation |
| 18 | Wireless Range | Up to 45m, expandable via external APs | **COMPLIANT** | hostapd configuration, supports external APs |
| 19 | Network Protocol | DHCP, NAT, IP Plug and Play | **COMPLIANT** | dnsmasq DHCP + iptables NAT |

### Key Files:
- Network Enforcer: `enforcer/piso_enforcer.py`
- Bandwidth Control: Uses `tc` (traffic control) via enforcer
- DHCP/DNS: `/etc/dnsmasq.conf`
- Access Point: `/etc/hostapd/hostapd.conf`

---

## Software Features - Administration & Reporting

| Item | Feature | RFI Requirement | Status | Implementation |
|------|---------|-----------------|--------|----------------|
| 20 | Admin Panel | Web-based UI at gateway IP | **COMPLIANT** | Vue.js dashboard at `http://192.168.0.244/dashboard` |
| 21 | Remote Management | Secure remote config/monitoring | **COMPLIANT** | Remote management API, device tokens, access control |
| 22 | Accounting System | Revenue dashboard, sales data, payment history | **COMPLIANT** | Dashboard home with stats, analytics page |
| 23 | User Monitoring | Real-time user list, sessions, data consumption | **COMPLIANT** | Sessions page with MAC, IP, data used |
| 24 | Configuration | SSID, pricing, bandwidth, security settings | **COMPLIANT** | Settings page with all configurations |
| 25 | Maintenance | Scheduled shutdown/reboot, firmware updates | **COMPLIANT** | Auto-reboot, operating hours, system actions |

### Admin Dashboard Pages:
| Page | Route | Features |
|------|-------|----------|
| Dashboard | `/dashboard/home` | Revenue stats, active sessions, earnings chart |
| Sessions | `/dashboard/sessions` | Active/expired sessions, MAC addresses, data usage |
| Vouchers | `/dashboard/vouchers` | Generate/manage vouchers, batch creation |
| Analytics | `/dashboard/analytics` | Revenue trends, usage patterns, peak hours |
| Logs | `/dashboard/logs` | System logs, transaction history, errors |
| Devices | `/dashboard/devices` | Multi-device management, sync, config templates |
| Settings | `/dashboard/settings` | WiFi config, rates, bandwidth, remote management, system settings |

---

## Implementation Priorities

### Phase 1 - Core Features (DONE)
- [x] Captive Portal with rate plans
- [x] Coin acceptor integration
- [x] Session management (start/expire)
- [x] Admin dashboard
- [x] User authentication
- [x] Basic bandwidth control
- [x] DHCP/DNS server
- [x] iptables firewall rules

### Phase 2 - Enhanced Features (DONE)
- [x] Analytics dashboard
- [x] Voucher system
- [x] Logs page
- [x] Pause/Resume sessions
- [x] QoS for gaming/streaming/VoIP
- [x] Content filtering (Adult, Gambling, Social Media)
- [x] Scheduled maintenance (auto-reboot, operating hours)
- [x] System actions (reboot, shutdown, restart services)

### Phase 3 - Advanced Features (PARTIAL)
- [x] Remote management portal
- [x] Multi-device sync (device groups, config templates, sync logs)
- [ ] Bill acceptor support
- [ ] Thermal printer integration
- [ ] SMS notifications

---

## API Endpoints

### Portal APIs (Public)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/portal/status/` | GET | Get user session status by MAC |
| `/api/portal/rates/` | GET | Get available rate plans |
| `/api/portal/voucher/` | POST | Redeem voucher code |

### Dashboard APIs (Authenticated)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dashboard/summary/` | GET | Dashboard statistics |
| `/api/dashboard/sessions/` | GET | Active sessions list |
| `/api/dashboard/sessions/<id>/` | DELETE | Terminate session |
| `/api/dashboard/vouchers/` | GET/POST | Manage vouchers |
| `/api/dashboard/vouchers/generate/` | POST | Batch generate vouchers |
| `/api/dashboard/analytics/` | GET | Analytics data |
| `/api/dashboard/settings/` | GET/PUT | System settings |
| `/api/dashboard/rates/` | GET/POST/PUT/DELETE | Rate plans CRUD |

### Remote Management APIs (Authenticated)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dashboard/remote/config/` | GET/PUT | Remote management config |
| `/api/dashboard/remote/config/status/` | GET | Get remote status |
| `/api/dashboard/remote/config/register/` | POST | Register with management server |
| `/api/dashboard/remote/config/regenerate_token/` | POST | Regenerate device token |
| `/api/dashboard/remote/tokens/` | GET/POST | Manage access tokens |
| `/api/dashboard/remote/tokens/generate/` | POST | Generate new access token |
| `/api/dashboard/remote/commands/` | GET | List remote commands |

### Multi-Device Sync APIs (Authenticated)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dashboard/devices/groups/` | GET/POST | Device groups CRUD |
| `/api/dashboard/devices/groups/<id>/sync_config/` | POST | Sync config to group |
| `/api/dashboard/devices/linked/` | GET/POST | Linked devices CRUD |
| `/api/dashboard/devices/linked/<id>/ping/` | POST | Ping device |
| `/api/dashboard/devices/linked/<id>/sync_config/` | POST | Sync config to device |
| `/api/dashboard/devices/linked/<id>/sync_rates/` | POST | Sync rate plans |
| `/api/dashboard/devices/templates/` | GET/POST | Config templates |
| `/api/dashboard/devices/templates/create_from_current/` | POST | Create template from current config |
| `/api/dashboard/devices/stats/` | GET | Aggregated stats across all devices |
| `/api/dashboard/devices/sync-logs/` | GET | Sync operation logs |

### Remote API Endpoints (Token Auth)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dashboard/remote/apply-config/` | POST | Apply config from remote device |
| `/api/dashboard/remote/sync-rates/` | POST | Sync rate plans from remote |
| `/api/dashboard/remote/status/` | GET | Get device status (for other devices) |
| `/api/dashboard/remote/command/` | POST | Execute remote command |

---

## System Architecture

```
                    Internet
                        |
                   [eth0: WAN]
                        |
              +-------------------+
              |   Raspberry Pi    |
              |                   |
              |  Django Backend   |
              |  Vue.js Frontend  |
              |  iptables/tc      |
              |  hostapd/dnsmasq  |
              |  CoinAcceptor     |
              +-------------------+
                   [wlan0: AP]
                        |
            +-----------+-----------+
            |           |           |
        Client 1    Client 2    Client N
         (WiFi)      (WiFi)      (WiFi)
```

---

## Configuration Files

| File | Purpose |
|------|---------|
| `/etc/hostapd/hostapd.conf` | WiFi AP configuration |
| `/etc/dnsmasq.conf` | DHCP & DNS settings |
| `/etc/nginx/sites-available/pisowifi` | Web server config |
| `/etc/systemd/system/piso-wifi-*.service` | System services |
| `core/settings.py` | Django application settings |

---

## Compliance Summary

| Category | Total Items | Compliant | Partial | TODO |
|----------|-------------|-----------|---------|------|
| Hardware | 8 | 6 | 1 | 1 |
| Auth & Billing | 5 | 5 | 0 | 0 |
| Network Management | 6 | 6 | 0 | 0 |
| Administration | 6 | 6 | 0 | 0 |
| **TOTAL** | **25** | **23 (92%)** | **1 (4%)** | **1 (4%)** |

### Remaining Items:
- **Hardware Enclosure** - Physical hardware component needed
- **Bill Acceptor** - Hardware integration for bill acceptance
- **Thermal Printer** - Hardware integration for receipt printing
- **SMS Notifications** - External SMS gateway integration

---

## Contact

**Technical Contact:**
- Gunther S. Guia - Product Development Manager (gsguia@pldt.com.ph)
- Jeremy Cheng - Sr. Product Development Specialist (jbcheng@pldt.com.ph)
