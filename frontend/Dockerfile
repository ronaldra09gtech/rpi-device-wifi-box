# Multi-stage build for React frontends
# This Dockerfile builds both captive portal and admin dashboard

FROM node:18-alpine AS builder

# Build Captive Portal
WORKDIR /app/captive-portal
COPY captive-portal/package*.json ./
RUN npm install --legacy-peer-deps
COPY captive-portal/ ./
RUN npm run build

# Build Admin Dashboard
WORKDIR /app/admin-dashboard
COPY admin-dashboard/package*.json ./
RUN npm install --legacy-peer-deps
COPY admin-dashboard/ ./
RUN npm run build

# Production stage with Nginx
FROM nginx:1.25-alpine

# Copy built apps to nginx html directory
COPY --from=builder /app/captive-portal/dist /usr/share/nginx/html/portal
COPY --from=builder /app/admin-dashboard/dist /usr/share/nginx/html/admin

# Copy nginx configuration
COPY nginx.conf /etc/nginx/nginx.conf
COPY default.conf /etc/nginx/conf.d/default.conf

# Create log directory
RUN mkdir -p /var/log/nginx && \
    chmod 755 /var/log/nginx

# Expose port 80
EXPOSE 80

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost/status || exit 1

# Start nginx
CMD ["nginx", "-g", "daemon off;"]
