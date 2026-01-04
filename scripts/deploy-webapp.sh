#!/bin/bash
#
# Deploy Web Apps to RPi
# Builds and copies captive portal and admin dashboard to RPi
#

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "================================================"
echo "  Piso WiFi - Web App Deployment to RPi"
echo "================================================"
echo ""

# Check if RPI_IP is provided
if [ -z "$1" ]; then
    echo -e "${YELLOW}Usage: ./deploy-webapp.sh <RPI_IP> [RPI_USER]${NC}"
    echo "Example: ./deploy-webapp.sh 192.168.1.100 pi"
    exit 1
fi

RPI_IP=$1
RPI_USER=${2:-pi}

echo "Target RPi: $RPI_USER@$RPI_IP"
echo ""

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$SCRIPT_DIR/.."

# Step 1: Build Captive Portal
echo "================================================"
echo "Step 1: Building Captive Portal (Local)"
echo "================================================"
echo ""

cd "$PROJECT_ROOT/webapp/captive-portal"
echo "Installing dependencies..."
npm install
echo "Building production bundle..."
npm run build
echo -e "${GREEN}✓ Captive Portal built${NC}"
echo ""

# Step 2: Build Admin Dashboard
echo "================================================"
echo "Step 2: Building Admin Dashboard (Local Device)"
echo "================================================"
echo ""

cd "$PROJECT_ROOT/webapp/admin-dashboard"
echo "Installing dependencies..."
npm install
echo "Building production bundle for local device..."
npm run build
echo -e "${GREEN}✓ Admin Dashboard built (using local backend)${NC}"
echo ""

# Step 3: Create temp directory structure
echo "================================================"
echo "Step 3: Preparing deployment package"
echo "================================================"
echo ""

TEMP_DIR="/tmp/pisowifi-webapp"
rm -rf $TEMP_DIR
mkdir -p $TEMP_DIR

# Copy built files
echo "Packaging captive portal..."
cp -r "$PROJECT_ROOT/webapp/captive-portal/dist" $TEMP_DIR/captive-portal
echo "Packaging admin dashboard..."
cp -r "$PROJECT_ROOT/webapp/admin-dashboard/dist" $TEMP_DIR/admin-dashboard

echo -e "${GREEN}✓ Deployment package ready${NC}"
echo ""

# Step 4: Deploy to RPi
echo "================================================"
echo "Step 4: Deploying to RPi"
echo "================================================"
echo ""

echo "Creating web directory on RPi..."
ssh $RPI_USER@$RPI_IP "sudo mkdir -p /var/www/pisowifi && sudo chown -R $RPI_USER:www-data /var/www/pisowifi"

echo "Copying captive portal..."
rsync -avz --delete $TEMP_DIR/captive-portal/ $RPI_USER@$RPI_IP:/var/www/pisowifi/captive-portal/

echo "Copying admin dashboard..."
rsync -avz --delete $TEMP_DIR/admin-dashboard/ $RPI_USER@$RPI_IP:/var/www/pisowifi/admin-dashboard/

echo -e "${GREEN}✓ Files deployed to RPi${NC}"
echo ""

# Step 5: Configure Nginx
echo "================================================"
echo "Step 5: Configuring Nginx"
echo "================================================"
echo ""

echo "Copying nginx configuration..."
scp "$PROJECT_ROOT/infrastructure/nginx/pisowifi.conf" $RPI_USER@$RPI_IP:/tmp/

echo "Installing nginx configuration..."
ssh $RPI_USER@$RPI_IP "sudo mv /tmp/pisowifi.conf /etc/nginx/sites-available/pisowifi && \
    sudo ln -sf /etc/nginx/sites-available/pisowifi /etc/nginx/sites-enabled/pisowifi && \
    sudo rm -f /etc/nginx/sites-enabled/default && \
    sudo nginx -t && \
    sudo systemctl reload nginx"

echo -e "${GREEN}✓ Nginx configured${NC}"
echo ""

# Step 6: Set permissions
echo "================================================"
echo "Step 6: Setting permissions"
echo "================================================"
echo ""

ssh $RPI_USER@$RPI_IP "sudo chown -R www-data:www-data /var/www/pisowifi && \
    sudo chmod -R 755 /var/www/pisowifi"

echo -e "${GREEN}✓ Permissions set${NC}"
echo ""

# Cleanup
rm -rf $TEMP_DIR

echo "================================================"
echo "  Deployment Complete! 🎉"
echo "================================================"
echo ""
echo "Web apps are now accessible at:"
echo ""
echo "📱 Captive Portal:"
echo "   http://$RPI_IP/"
echo "   http://192.168.4.1/ (when connected to WiFi)"
echo ""
echo "👨‍💼 Admin Dashboard:"
echo "   http://$RPI_IP/admin"
echo "   http://192.168.4.1/admin (when connected to WiFi)"
echo ""
echo "🔍 Status Check:"
echo "   http://$RPI_IP/status"
echo ""
echo "================================================"
echo ""

echo -e "${GREEN}All done! 🚀${NC}"
