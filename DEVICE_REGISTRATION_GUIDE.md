# Device Registration Guide

## Complete Workflow: Admin Dashboard → RPi Device

**IMPORTANT**: Devices must be registered in the Admin Dashboard **BEFORE** setting up the physical RPi device.

---

## 📋 Overview

The Piso WiFi system uses a **centralized registration** approach:
1. Operator registers device in cloud Admin Dashboard
2. RPi device is configured with the same device ID
3. RPi connects and syncs with Firebase

---

## Step 1: Register Device in Admin Dashboard

### Access Admin Dashboard
```
URL: https://piso-wifi-vendo.web.app
Login with super_admin account
```

### Navigate to Device Registration
1. Click **"Devices"** in sidebar
2. Click **"Register Device"** button

### Fill Device Information

#### Required Fields:
- **Device ID**: Unique identifier (e.g., `device_001`, `cafe_makati_01`)
  - Use only letters, numbers, underscores, hyphens
  - Cannot be changed after registration
  - Must match the ID in RPi config file

- **Device Name**: Friendly name (e.g., `Coffee Shop - Makati Branch`)
  - Used for identification in dashboard
  - Can be changed later

- **Location**: Physical address (e.g., `123 Main St, Makati City`)
  - Helps identify device location
  - Can be changed later

#### Optional Fields (Recommended):
- **Latitude**: GPS latitude coordinate (-90 to 90)
  - Example: `14.5995` (Manila)
  - Used for Device Map visualization
  - Find coordinates: Right-click on Google Maps

- **Longitude**: GPS longitude coordinate (-180 to 180)
  - Example: `120.9842` (Manila)
  - Used for Device Map visualization

### Register Device
Click **"Register Device"** button

### Confirmation
✅ Device created in Firebase
✅ Appears in device list
✅ Ready for RPi connection

---

## Step 2: Configure RPi Device

### SSH into Raspberry Pi
```bash
ssh pi@<rpi-ip-address>
```

### Edit Config File
```bash
sudo nano /opt/pisowifi/config.json
```

### Set Device ID (MUST MATCH)
```json
{
  "device_id": "device_001",  // ← Use EXACT same ID from dashboard
  "hardware_mode": "gpio",
  "firebase_credentials": "/opt/pisowifi/firebase-key.json",
  "firebase_database_url": "https://piso-wifi-vendo-default-rtdb.firebaseio.com",
  "firebase_functions_url": "https://us-central1-piso-wifi-vendo.cloudfunctions.net"
}
```

**CRITICAL**: The `device_id` must **exactly match** the ID used in Admin Dashboard registration.

### Add Firebase Service Account Key
```bash
sudo nano /opt/pisowifi/firebase-key.json
# Paste Firebase service account JSON
```

### Start Service
```bash
sudo systemctl start pisowifi
sudo systemctl enable pisowifi
```

### Verify Connection
```bash
sudo journalctl -u pisowifi -f
```

Look for:
```
✅ Firebase initialized successfully
✅ Device status updated: online
```

---

## Step 3: Verify in Admin Dashboard

### Check Device Status
1. Go to Admin Dashboard → Devices
2. Find your device in the list
3. Status should show: 🟢 **Online**
4. Last seen: Just now

### View on Device Map (if coordinates provided)
1. Click **"Device Map"** in sidebar
2. Your device should appear on the map
3. Click marker to see device details

---

## 🔍 Troubleshooting

### Device Not Appearing Online

**Problem**: RPi service started but device shows offline

**Check**:
1. Device ID matches exactly (case-sensitive)
2. Firebase credentials are correct
3. Internet connection works
4. Check logs: `sudo journalctl -u pisowifi -n 50`

**Solution**:
```bash
# Verify device_id in config
cat /opt/pisowifi/config.json | grep device_id

# Restart service
sudo systemctl restart pisowifi
```

### Device Not Found Error

**Problem**: RPi logs show "Device not found" or similar

**Cause**: Device was not registered in Admin Dashboard first

**Solution**:
1. Go to Admin Dashboard
2. Register device with correct ID
3. Restart RPi service

### Wrong Device ID Used

**Problem**: Registered device with one ID, configured RPi with different ID

**Solution**:
```bash
# Option 1: Update RPi config to match dashboard
sudo nano /opt/pisowifi/config.json
# Change device_id to match dashboard
sudo systemctl restart pisowifi

# Option 2: Register new device in dashboard with RPi's ID
# (Delete old device if needed)
```

---

## 📐 Finding GPS Coordinates

### Method 1: Google Maps (Desktop)
1. Open https://maps.google.com
2. Right-click on device location
3. Click first item (shows coordinates)
4. Copy latitude and longitude
5. Paste into Admin Dashboard registration form

### Method 2: Google Maps (Mobile)
1. Open Google Maps app
2. Press and hold on location
3. Coordinates appear at bottom
4. Tap to copy

### Method 3: GPS Coordinates App
1. Install GPS app on phone
2. Visit device location
3. Record coordinates
4. Enter in dashboard

### Example Coordinates:

| City | Latitude | Longitude |
|------|----------|-----------|
| Manila | 14.5995 | 120.9842 |
| Quezon City | 14.6760 | 121.0437 |
| Makati | 14.5547 | 121.0244 |
| Cebu City | 10.3157 | 123.8854 |
| Davao City | 7.0731 | 125.6128 |

---

## 🔄 Multiple Device Setup

### For Multiple Devices:

1. **Register ALL devices in Admin Dashboard first**
   ```
   device_001 → Coffee Shop Makati
   device_002 → Coffee Shop Quezon City
   device_003 → Restaurant BGC
   ```

2. **Configure each RPi with unique ID**
   - RPi #1: `device_id: "device_001"`
   - RPi #2: `device_id: "device_002"`
   - RPi #3: `device_id: "device_003"`

3. **Start services on all devices**

4. **Verify all online in dashboard**

---

## 📊 Device Naming Best Practices

### Good Device ID Examples:
- ✅ `device_001`, `device_002`
- ✅ `cafe_makati_01`, `cafe_qc_02`
- ✅ `branch_manila_shop1`
- ✅ `store-bgc-001`

### Bad Device ID Examples:
- ❌ `my device` (spaces not allowed)
- ❌ `café#1` (special characters not allowed)
- ❌ `Device-001` (inconsistent casing can cause issues)

### Good Device Name Examples:
- ✅ `Coffee Shop - Makati Branch`
- ✅ `Internet Cafe #1 - BGC`
- ✅ `Restaurant WiFi - Main Floor`

---

## ⚠️ Important Notes

1. **Register devices in Admin Dashboard BEFORE RPi setup**
   - Saves time troubleshooting
   - Ensures device exists in Firebase
   - Allows adding coordinates upfront

2. **Device ID cannot be changed**
   - Choose carefully
   - Use consistent naming scheme
   - Document your IDs

3. **Coordinates are optional but recommended**
   - Enables Device Map feature
   - Helps visualize device distribution
   - Useful for sales heat map analysis

4. **One RPi = One Device ID**
   - Each physical RPi needs unique ID
   - Cannot reuse IDs across devices
   - Delete old devices if replacing hardware

---

## 🎓 Quick Reference

### Device Registration Checklist:

- [ ] Access Admin Dashboard
- [ ] Navigate to Devices → Register Device
- [ ] Enter Device ID (e.g., `device_001`)
- [ ] Enter Device Name
- [ ] Enter Location address
- [ ] Add Latitude (optional)
- [ ] Add Longitude (optional)
- [ ] Click "Register Device"
- [ ] Verify device appears in list
- [ ] Configure RPi with SAME device_id
- [ ] Start RPi service
- [ ] Verify status shows "Online"
- [ ] Check Device Map (if coordinates added)

---

## 📞 Support

If devices fail to connect after following this guide:

1. Check system logs: `sudo journalctl -u pisowifi -n 100`
2. Verify Firebase credentials
3. Test internet connectivity
4. Review device list in Admin Dashboard
5. Ensure device_id matches exactly

---

**Last Updated**: December 9, 2025
**Applies to**: Piso WiFi System v2.2.0+
