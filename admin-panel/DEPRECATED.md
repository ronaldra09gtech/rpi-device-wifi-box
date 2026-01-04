# DEPRECATED - Python Admin Panel

This Python Flask-based admin panel has been **replaced** by the new React-based admin dashboard.

## Migration

The old Python admin panel functionality has been replaced by:

**New Location**: `rpi-device/webapp/admin-dashboard/`

### Why Replaced?

1. **Modern UI**: React + Tailwind CSS provides better UX
2. **Consistency**: Same tech stack as captive portal
3. **Real-time Updates**: WebSocket support for live data
4. **Better Integration**: Direct integration with Node.js backend
5. **Easier Maintenance**: Single codebase architecture

### What to Do

This directory can be safely removed if you're using the new admin dashboard.

```bash
# After confirming the new dashboard works
rm -rf rpi-device/admin-panel/
```

### New Admin Dashboard

- **Location**: `rpi-device/webapp/admin-dashboard/`
- **Technology**: React + Vite + Tailwind CSS
- **Backend**: Node.js API at `http://10.0.0.1:3000/api/v1`
- **Access**: `http://10.0.0.1/admin`

See the main `PROJECT_STRUCTURE.md` for full details.
