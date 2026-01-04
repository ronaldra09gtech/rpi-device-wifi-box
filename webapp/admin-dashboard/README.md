# Piso WiFi - Device Admin Dashboard

Local device administration dashboard for Piso WiFi system.

## Features

- **Dashboard**: Real-time device statistics and monitoring
- **Sessions**: Manage active user sessions
- **Rate Plans**: Configure pricing and time packages
- **Vouchers**: Generate and manage voucher codes
- **Reports**: View sales and usage reports
- **Branding**: Customize captive portal appearance
- **Calibration**: Calibrate coin acceptor hardware
- **Settings**: Configure device and network settings

## Development

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build
```

## Environment Variables

Copy `.env.example` to `.env` and configure:

- `VITE_API_BASE_URL`: Local backend API URL (default: http://10.0.0.1:3000/api/v1)
- `VITE_MODE`: Mode setting (always "device" for local admin)

## Architecture

This dashboard communicates with the local Node.js backend API running on the Raspberry Pi. It does NOT use Firebase authentication or cloud services - everything runs locally on the device.

## Deployment

This dashboard is deployed to `/var/www/pisowifi/admin-dashboard` on the Raspberry Pi and served by Nginx at `http://10.0.0.1/admin`.

Use the deployment script:
```bash
cd ../scripts
./deploy-webapp.sh <RPI_IP>
```
