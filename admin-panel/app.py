#!/usr/bin/env python3
"""
Piso WiFi Local Admin Panel
Runs on RPi at http://192.168.4.1:5000
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
import firebase_admin
from firebase_admin import credentials, db, auth
import subprocess
import json
import os
from functools import wraps
from loguru import logger

app = Flask(__name__)
app.secret_key = os.urandom(24)  # Generate random secret key
CORS(app)

# Configuration
CONFIG_PATH = '/opt/pisowifi/config.json'
FIREBASE_KEY_PATH = '/opt/pisowifi/firebase-key.json'
HOSTAPD_CONFIG = '/etc/hostapd/hostapd.conf'
LOG_FILE = '/var/log/pisowifi/client.log'

# Initialize Firebase
try:
    cred = credentials.Certificate(FIREBASE_KEY_PATH)
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://piso-wifi-vendo-default-rtdb.firebaseio.com'
    })
    logger.info("Firebase Admin initialized for admin panel")
except Exception as e:
    logger.error(f"Failed to initialize Firebase: {e}")

# ==================== Authentication ====================

def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    """Captive portal landing page"""
    return render_template('captive_portal.html')

@app.route('/admin')
def admin_index():
    """Redirect to admin login or dashboard"""
    if 'user' in session:
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('admin_login'))

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Login page"""
    if request.method == 'GET':
        return render_template('login.html')

    try:
        data = request.get_json()
        id_token = data.get('idToken')

        # Verify Firebase ID token
        decoded_token = auth.verify_id_token(id_token)
        uid = decoded_token['uid']
        email = decoded_token.get('email', '')

        # Check if user has admin role
        user_ref = db.reference(f'users/{uid}')
        user_data = user_ref.get()

        if not user_data:
            return jsonify({'success': False, 'message': 'User not found'}), 403

        if user_data.get('role') not in ['super_admin', 'admin']:
            return jsonify({'success': False, 'message': 'Unauthorized. Admin access required.'}), 403

        # Store user in session
        session['user'] = {
            'uid': uid,
            'email': email,
            'role': user_data.get('role')
        }

        logger.info(f"Admin login successful: {email}")
        return jsonify({'success': True, 'redirect': '/admin/dashboard'})

    except Exception as e:
        logger.error(f"Login error: {e}")
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/admin/logout')
def admin_logout():
    """Logout"""
    session.pop('user', None)
    return redirect(url_for('admin_login'))

# ==================== Dashboard ====================

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    """Main dashboard"""
    return render_template('dashboard.html', user=session['user'])

# ==================== Logs ====================

@app.route('/admin/api/logs')
@login_required
def get_logs():
    """Get system logs"""
    try:
        lines = request.args.get('lines', 100, type=int)

        # Get pisowifi service logs
        result = subprocess.run(
            ['journalctl', '-u', 'pisowifi', '-n', str(lines), '--no-pager'],
            capture_output=True,
            text=True
        )

        logs = result.stdout if result.returncode == 0 else "Error fetching logs"

        return jsonify({
            'success': True,
            'logs': logs,
            'lines': lines
        })

    except Exception as e:
        logger.error(f"Error fetching logs: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/api/logs/download')
@login_required
def download_logs():
    """Download log file"""
    try:
        from flask import send_file
        return send_file(LOG_FILE, as_attachment=True, download_name='pisowifi.log')
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== Configuration ====================

@app.route('/admin/api/config', methods=['GET'])
@login_required
def get_config():
    """Get current configuration"""
    try:
        with open(CONFIG_PATH, 'r') as f:
            config = json.load(f)

        # Don't send sensitive data
        safe_config = config.copy()
        safe_config.pop('firebase_credentials', None)

        return jsonify({
            'success': True,
            'config': safe_config
        })

    except Exception as e:
        logger.error(f"Error reading config: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/api/config', methods=['POST'])
@login_required
def update_config():
    """Update configuration"""
    try:
        data = request.get_json()

        # Read current config
        with open(CONFIG_PATH, 'r') as f:
            config = json.load(f)

        # Update allowed fields
        allowed_fields = [
            'coin_pin', 'coin_enable_pin', 'pulse_duration_ms',
            'coin_accept_timeout', 'coin_detection', 'network', 'logging'
        ]

        for field in allowed_fields:
            if field in data:
                config[field] = data[field]

        # Write updated config
        with open(CONFIG_PATH, 'w') as f:
            json.dump(config, f, indent=2)

        logger.info(f"Config updated by {session['user']['email']}")

        return jsonify({
            'success': True,
            'message': 'Configuration updated successfully. Restart service to apply changes.'
        })

    except Exception as e:
        logger.error(f"Error updating config: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== WiFi Settings ====================

@app.route('/admin/api/wifi', methods=['GET'])
@login_required
def get_wifi_settings():
    """Get WiFi hotspot settings"""
    try:
        settings = {}

        with open(HOSTAPD_CONFIG, 'r') as f:
            for line in f:
                line = line.strip()
                if '=' in line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    settings[key] = value

        return jsonify({
            'success': True,
            'settings': {
                'ssid': settings.get('ssid', ''),
                'channel': settings.get('channel', ''),
                'password': settings.get('wpa_passphrase', ''),
                'hidden': settings.get('ignore_broadcast_ssid', '0') == '1',
                'country': settings.get('country_code', 'PH')
            }
        })

    except Exception as e:
        logger.error(f"Error reading WiFi settings: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/api/wifi', methods=['POST'])
@login_required
def update_wifi_settings():
    """Update WiFi hotspot settings"""
    try:
        data = request.get_json()

        # Read current config
        with open(HOSTAPD_CONFIG, 'r') as f:
            lines = f.readlines()

        # Update settings
        new_lines = []
        settings_map = {
            'ssid': data.get('ssid'),
            'channel': data.get('channel'),
            'wpa_passphrase': data.get('password'),
            'ignore_broadcast_ssid': '1' if data.get('hidden') else '0',
            'country_code': data.get('country', 'PH')
        }

        updated_keys = set()
        for line in lines:
            if '=' in line and not line.startswith('#'):
                key = line.split('=')[0].strip()
                if key in settings_map and settings_map[key] is not None:
                    new_lines.append(f"{key}={settings_map[key]}\n")
                    updated_keys.add(key)
                else:
                    new_lines.append(line)
            else:
                new_lines.append(line)

        # Add any settings that weren't in the file
        for key, value in settings_map.items():
            if key not in updated_keys and value is not None:
                new_lines.append(f"{key}={value}\n")

        # Write updated config
        with open(HOSTAPD_CONFIG, 'w') as f:
            f.writelines(new_lines)

        logger.info(f"WiFi settings updated by {session['user']['email']}")

        return jsonify({
            'success': True,
            'message': 'WiFi settings updated. Restart hostapd service to apply changes.',
            'requiresRestart': True
        })

    except Exception as e:
        logger.error(f"Error updating WiFi settings: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

# ==================== System Control ====================

@app.route('/admin/api/system/restart', methods=['POST'])
@login_required
def restart_system():
    """Restart the Raspberry Pi"""
    try:
        logger.warning(f"System restart initiated by {session['user']['email']}")

        # Schedule reboot (gives time to return response)
        subprocess.Popen(['sudo', 'shutdown', '-r', '+1'],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL)

        return jsonify({
            'success': True,
            'message': 'System will restart in 1 minute. Please wait...'
        })

    except Exception as e:
        logger.error(f"Error restarting system: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/api/service/restart', methods=['POST'])
@login_required
def restart_service():
    """Restart specific service"""
    try:
        data = request.get_json()
        service = data.get('service', 'pisowifi')

        allowed_services = ['pisowifi', 'hostapd', 'dnsmasq']
        if service not in allowed_services:
            return jsonify({'success': False, 'message': 'Invalid service'}), 400

        result = subprocess.run(
            ['sudo', 'systemctl', 'restart', service],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            logger.info(f"Service {service} restarted by {session['user']['email']}")
            return jsonify({
                'success': True,
                'message': f'{service} service restarted successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': f'Failed to restart {service}: {result.stderr}'
            }), 500

    except Exception as e:
        logger.error(f"Error restarting service: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/api/system/status', methods=['GET'])
@login_required
def get_system_status():
    """Get system status"""
    try:
        # Get service status
        services = {}
        for service in ['pisowifi', 'hostapd', 'dnsmasq']:
            result = subprocess.run(
                ['systemctl', 'is-active', service],
                capture_output=True,
                text=True
            )
            services[service] = result.stdout.strip()

        # Get system info
        with open('/proc/uptime', 'r') as f:
            uptime_seconds = float(f.read().split()[0])

        # Get memory info
        with open('/proc/meminfo', 'r') as f:
            meminfo = {}
            for line in f:
                parts = line.split(':')
                if len(parts) == 2:
                    key = parts[0].strip()
                    value = parts[1].strip().split()[0]
                    meminfo[key] = int(value)

        memory_used = meminfo.get('MemTotal', 0) - meminfo.get('MemAvailable', 0)
        memory_percent = (memory_used / meminfo.get('MemTotal', 1)) * 100

        # Get CPU temperature
        try:
            with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                cpu_temp = int(f.read()) / 1000.0
        except:
            cpu_temp = None

        return jsonify({
            'success': True,
            'status': {
                'services': services,
                'uptime': uptime_seconds,
                'memory': {
                    'total': meminfo.get('MemTotal', 0),
                    'used': memory_used,
                    'percent': memory_percent
                },
                'cpu_temp': cpu_temp
            }
        })

    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

if __name__ == '__main__':
    # Setup logging
    logger.add("/var/log/pisowifi/admin-panel.log", rotation="1 MB", retention="10 days")

    # Run Flask app
    app.run(
        host='0.0.0.0',  # Listen on all interfaces
        port=80,  # HTTP default port
        debug=False
    )
