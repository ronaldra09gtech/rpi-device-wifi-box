# Web Applications for RPi Piso WiFi

This directory contains the web applications that run locally on the Raspberry Pi device.

## Directory Structure

```
webapp/
├── captive-portal/          ← User-facing captive portal (runs on RPi)
│   ├── src/                 React source code
│   ├── dist/                Built production files
│   ├── package.json         Dependencies
│   └── vite.config.js       Build configuration
│
└── README.md               This file
```

## Captive Portal

The captive portal is the user-facing interface that customers see when they connect to the Piso WiFi hotspot.

### Features
- Landing page with WiFi session options
- Rate plan selection
- Payment/coin insertion detection
- Active session management
- Real-time countdown timer
- Session pause/resume
- Branding customization

### Technology Stack
- **Framework**: React 18 with Vite
- **Styling**: Tailwind CSS
- **Backend**: Firebase (Cloud Functions + Realtime Database)
- **Routing**: React Router
- **Build Tool**: Vite

---

## Development

### Prerequisites
- Node.js 16+ and npm
- Firebase project configured
- RPi device on network (for deployment)

### Local Development

1. **Navigate to captive portal**:
   ```bash
   cd captive-portal
   ```

2. **Install dependencies**:
   ```bash
   npm install
   ```

3. **Create environment file** (`.env.local`):
   ```env
   VITE_FIREBASE_API_KEY=your_api_key
   VITE_FIREBASE_AUTH_DOMAIN=your_project.firebaseapp.com
   VITE_FIREBASE_DATABASE_URL=https://your_project.firebaseio.com
   VITE_FIREBASE_PROJECT_ID=your_project_id
   ```

4. **Start development server**:
   ```bash
   npm run dev
   ```

5. **Access at**: http://localhost:5173

### Build for Production

```bash
npm run build
```

Built files will be in `dist/` directory.

---

## Deployment to RPi

### Automated Deployment (Recommended)

Use the automated deployment script:

```bash
cd ../scripts
./deploy-webapp.sh <RPI_IP> [RPI_USER]
```

**Example**:
```bash
./deploy-webapp.sh 192.168.1.100 pi
```

**What the script does**:
1. Builds captive portal (production)
2. Builds admin dashboard (production)
3. Packages both applications
4. Deploys to RPi via SSH/rsync
5. Configures nginx
6. Sets proper permissions
7. Reloads nginx

**Requirements**:
- SSH access to RPi
- `rsync` installed
- Sudo permissions on RPi

---

### Manual Deployment

If you prefer to deploy manually:

#### 1. Build the Application

```bash
cd captive-portal
npm install
npm run build
```

#### 2. Copy to RPi

```bash
# Create directory on RPi
ssh pi@192.168.1.100 "sudo mkdir -p /var/www/pisowifi/captive-portal"

# Copy files
rsync -avz --delete dist/ pi@192.168.1.100:/var/www/pisowifi/captive-portal/
```

#### 3. Set Permissions

```bash
ssh pi@192.168.1.100 "sudo chown -R www-data:www-data /var/www/pisowifi && \
                      sudo chmod -R 755 /var/www/pisowifi"
```

#### 4. Configure Nginx

```bash
# Copy nginx config
scp ../infrastructure/nginx/pisowifi.conf pi@192.168.1.100:/tmp/

# Install config
ssh pi@192.168.1.100 "sudo mv /tmp/pisowifi.conf /etc/nginx/sites-available/pisowifi && \
                      sudo ln -sf /etc/nginx/sites-available/pisowifi /etc/nginx/sites-enabled/pisowifi && \
                      sudo rm -f /etc/nginx/sites-enabled/default && \
                      sudo nginx -t && \
                      sudo systemctl reload nginx"
```

---

## Accessing the Applications

Once deployed, the applications are accessible at:

### Captive Portal
- **From network**: http://192.168.1.100/ (replace with your RPi IP)
- **From WiFi hotspot**: http://192.168.4.1/
- **Direct path**: http://192.168.4.1/portal

### Admin Dashboard
- **From network**: http://192.168.1.100/admin
- **From WiFi hotspot**: http://192.168.4.1/admin

### Health Check
- **Status endpoint**: http://192.168.4.1/status

---

## Configuration

### Firebase Connection

The captive portal connects to Firebase for:
- **Authentication**: Admin login
- **Realtime Database**: Session data, device status
- **Cloud Functions**: Business logic (session creation, rate plans)
- **Storage**: Branding assets (logos, etc.)

Firebase configuration is in:
- `captive-portal/src/firebase-config.js`
- Shared with: `../../firebase-deployment/hosting/shared/firebase-config.js`

### Environment Variables

Production environment (`.env.production`):
```env
VITE_FIREBASE_API_KEY=your_api_key
VITE_FIREBASE_AUTH_DOMAIN=your_project.firebaseapp.com
VITE_FIREBASE_DATABASE_URL=https://your_project.firebaseio.com
VITE_FIREBASE_PROJECT_ID=your_project_id
```

---

## Nginx Configuration

The nginx configuration handles:
- Serving captive portal from root (`/`)
- Serving admin dashboard from `/admin`
- Captive portal detection (iOS, Android)
- API proxy to Firebase Cloud Functions
- Gzip compression
- Security headers
- Cache control

Config location: `../infrastructure/nginx/pisowifi.conf`

---

## Troubleshooting

### Captive Portal Not Loading

1. **Check nginx status**:
   ```bash
   ssh pi@192.168.1.100 "sudo systemctl status nginx"
   ```

2. **Check nginx logs**:
   ```bash
   ssh pi@192.168.1.100 "sudo tail -f /var/log/nginx/error.log"
   ```

3. **Verify files exist**:
   ```bash
   ssh pi@192.168.1.100 "ls -la /var/www/pisowifi/captive-portal/"
   ```

4. **Test nginx config**:
   ```bash
   ssh pi@192.168.1.100 "sudo nginx -t"
   ```

### Firebase Connection Issues

1. **Check Firebase config** in `src/firebase-config.js`
2. **Verify API keys** in `.env.production`
3. **Check browser console** for Firebase errors
4. **Test Firebase connection**:
   ```javascript
   // In browser console
   firebase.database().ref('.info/connected').once('value')
   ```

### Build Errors

1. **Clear node_modules**:
   ```bash
   rm -rf node_modules package-lock.json
   npm install
   ```

2. **Update dependencies**:
   ```bash
   npm update
   ```

3. **Check Node version**:
   ```bash
   node --version  # Should be 16+
   ```

### Deployment Fails

1. **Check SSH access**:
   ```bash
   ssh pi@192.168.1.100
   ```

2. **Verify rsync installed**:
   ```bash
   which rsync
   ```

3. **Check disk space on RPi**:
   ```bash
   ssh pi@192.168.1.100 "df -h"
   ```

---

## Performance Optimization

### Build Optimizations

The production build includes:
- Code splitting (vendor, firebase chunks)
- Minification (Terser)
- Tree shaking (dead code elimination)
- Asset optimization (images, fonts)
- No source maps (smaller bundle size)

### Runtime Optimizations

- Lazy loading of routes
- Firebase connection pooling
- Gzip compression (nginx)
- Asset caching (7 days for static assets)
- Service worker (for offline support)

---

## Security

### Headers

Nginx adds security headers:
- `X-Frame-Options: SAMEORIGIN`
- `X-Content-Type-Options: nosniff`
- `X-XSS-Protection: 1; mode=block`

### Firebase Security

- Authentication required for admin actions
- Database rules restrict access
- Cloud Functions validate all inputs
- Rate limiting on API calls

### File Permissions

- Web root owned by `www-data:www-data`
- Files: `644` (read for all, write for owner)
- Directories: `755` (read/execute for all, write for owner)

---

## Maintenance

### Update Captive Portal

1. Make changes in `captive-portal/src/`
2. Test locally: `npm run dev`
3. Build: `npm run build`
4. Deploy: `../scripts/deploy-webapp.sh <RPI_IP>`

### Update Branding

1. Go to Admin Dashboard → Branding
2. Update logo, colors, text
3. Changes apply instantly (no redeployment needed)

### Monitor Logs

```bash
# Nginx access logs
ssh pi@192.168.1.100 "sudo tail -f /var/log/nginx/access.log"

# Nginx error logs
ssh pi@192.168.1.100 "sudo tail -f /var/log/nginx/error.log"

# System logs
ssh pi@192.168.1.100 "sudo journalctl -u nginx -f"
```

---

## Architecture

```
User Device
    ↓
WiFi Hotspot (192.168.4.1)
    ↓
Nginx Web Server
    ↓
├── Captive Portal (/)
│   └── React App (built, static files)
│       ↓
│       Firebase Cloud Functions (API)
│       ↓
│       Firebase Realtime Database
│
└── Admin Dashboard (/admin)
    └── React App (built, static files)
```

---

## Next Steps

1. **Deploy to RPi**: Run deployment script
2. **Test captive portal**: Connect to WiFi, insert coin
3. **Customize branding**: Update logo, colors
4. **Monitor performance**: Check nginx logs
5. **Set up backups**: Firebase automated backups

---

## Support

For issues or questions:
1. Check troubleshooting section above
2. Review nginx error logs
3. Check Firebase console for errors
4. Verify network connectivity

---

**Version**: 2.0.0 (Local RPi Deployment)
**Last Updated**: 2025-12-08
