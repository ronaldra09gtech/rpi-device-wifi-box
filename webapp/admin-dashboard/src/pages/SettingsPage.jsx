import { useState, useEffect } from 'react';
import Sidebar from '../components/Sidebar';
import { settingsAPI } from '../services/api';
import axios from 'axios';

const API_URL = import.meta.env.VITE_API_BASE_URL || 'http://10.0.0.1:3000/api/v1';

const SettingsPage = () => {
  const [config, setConfig] = useState({
    systemName: 'Piso WiFi System',
    currency: 'PHP',
    timezone: 'Asia/Manila',
    maintenanceMode: false,
    coinValue: 1.0,
    maxConcurrentSessions: 100,
    sessionTimeout: 3600,
    allowPause: true,
    requireVoucher: false
  });
  const [gpioConfig, setGpioConfig] = useState({
    coin_pin: 2,
    inhibit_pin: 20,
    pulse_timeout_ms: 200,
    debounce_ms: 50,
    pulse_value: 1,
    enabled: true
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savingGpio, setSavingGpio] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    loadConfig();
    loadGpioConfig();
  }, []);

  const loadConfig = async () => {
    try {
      setLoading(true);
      const result = await settingsAPI.getSystemConfig();
      if (result.data.success) {
        setConfig(result.data.config);
      }
    } catch (err) {
      console.error('Failed to load config:', err);
      setError('Failed to load system configuration');
    } finally {
      setLoading(false);
    }
  };

  const loadGpioConfig = async () => {
    try {
      const response = await axios.get(`${API_URL}/calibration`);
      if (response.data.success) {
        setGpioConfig(response.data.calibration);
      }
    } catch (err) {
      console.error('Failed to load GPIO config:', err);
    }
  };

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setConfig({
      ...config,
      [name]: type === 'checkbox' ? checked : (type === 'number' ? parseFloat(value) : value),
    });
  };

  const handleGpioChange = (field, value) => {
    setGpioConfig(prev => ({ ...prev, [field]: value }));
  };

  const handleSaveGpio = async () => {
    try {
      setSavingGpio(true);
      setError('');
      setSuccess('');

      const response = await axios.post(`${API_URL}/calibration`, gpioConfig);

      if (response.data.success) {
        setSuccess('GPIO settings saved! Restart the GPIO monitor service for changes to take effect.');
        setTimeout(() => setSuccess(''), 5000);
        loadGpioConfig();
      }
    } catch (err) {
      console.error('Failed to save GPIO config:', err);
      setError(err.response?.data?.error || 'Failed to save GPIO settings');
    } finally {
      setSavingGpio(false);
    }
  };

  const handleRestartGpioMonitor = async () => {
    try {
      setError('');
      const response = await axios.post(`${API_URL}/calibration/restart-monitor`);
      if (response.data.success) {
        setSuccess('GPIO monitor service restarted successfully!');
        setTimeout(() => setSuccess(''), 3000);
      }
    } catch (err) {
      console.error('Failed to restart GPIO monitor:', err);
      setError('Failed to restart GPIO monitor service');
    }
  };

  const [restarting, setRestarting] = useState(false);
  const [restartingBackend, setRestartingBackend] = useState(false);

  const handleRestartSystem = async () => {
    if (!confirm('Are you sure you want to restart the device? This will temporarily disconnect all users.')) {
      return;
    }

    try {
      setRestarting(true);
      setError('');
      setSuccess('System restart initiated. The device will reboot shortly...');

      await axios.post(`${API_URL}/admin/system/reboot`);
    } catch (err) {
      console.error('Failed to restart system:', err);
      setError('Failed to initiate system restart');
      setRestarting(false);
    }
  };

  const handleRestartBackend = async () => {
    if (!confirm('Are you sure you want to restart the backend service? Active sessions will be briefly interrupted.')) {
      return;
    }

    try {
      setRestartingBackend(true);
      setError('');

      await axios.post(`${API_URL}/admin/system/restart-backend`);
      setSuccess('Backend service is restarting...');

      // Wait a bit and then try to reconnect
      setTimeout(() => {
        setRestartingBackend(false);
        setSuccess('Backend service restarted successfully!');
        setTimeout(() => setSuccess(''), 3000);
      }, 5000);
    } catch (err) {
      console.error('Failed to restart backend:', err);
      setError('Failed to restart backend service');
      setRestartingBackend(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      setSaving(true);
      setError('');
      setSuccess('');

      const result = await settingsAPI.updateSystemConfig({ config });

      if (result.data.success) {
        setSuccess('Settings saved successfully! Changes will apply to all devices.');
        setTimeout(() => setSuccess(''), 3000);
      }
    } catch (err) {
      console.error('Failed to save config:', err);
      setError('Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-screen">
        <Sidebar />
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-4 text-gray-600">Loading settings...</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-screen bg-gray-50">
      <Sidebar />
      <div className="flex-1 overflow-auto">
        <div className="p-8">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900">Global System Settings</h1>
            <p className="text-gray-600 mt-1">Configure settings that apply to all devices</p>
          </div>

          {/* Messages */}
          {error && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-600">{error}</p>
            </div>
          )}

          {success && (
            <div className="mb-6 p-4 bg-green-50 border border-green-200 rounded-lg">
              <p className="text-green-600">{success}</p>
            </div>
          )}

          {/* Settings Form */}
          <form onSubmit={handleSubmit}>
            <div className="space-y-6">
              {/* General Settings */}
              <div className="bg-white rounded-lg shadow-md p-6">
                <h2 className="text-xl font-bold text-gray-900 mb-4">General Settings</h2>

                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      System Name
                    </label>
                    <input
                      type="text"
                      name="systemName"
                      value={config.systemName}
                      onChange={handleChange}
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      placeholder="Piso WiFi System"
                    />
                    <p className="mt-1 text-sm text-gray-500">Display name for your business</p>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Currency
                    </label>
                    <select
                      name="currency"
                      value={config.currency}
                      onChange={handleChange}
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    >
                      <option value="PHP">PHP - Philippine Peso</option>
                      <option value="USD">USD - US Dollar</option>
                      <option value="EUR">EUR - Euro</option>
                    </select>
                    <p className="mt-1 text-sm text-gray-500">Currency for all transactions</p>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Timezone
                    </label>
                    <select
                      name="timezone"
                      value={config.timezone}
                      onChange={handleChange}
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    >
                      <option value="Asia/Manila">Asia/Manila (GMT+8)</option>
                      <option value="Asia/Singapore">Asia/Singapore (GMT+8)</option>
                      <option value="Asia/Tokyo">Asia/Tokyo (GMT+9)</option>
                      <option value="UTC">UTC (GMT+0)</option>
                    </select>
                    <p className="mt-1 text-sm text-gray-500">Timezone for reports and analytics</p>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Coin Value (PHP)
                    </label>
                    <input
                      type="number"
                      name="coinValue"
                      value={config.coinValue}
                      onChange={handleChange}
                      step="0.25"
                      min="0"
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    />
                    <p className="mt-1 text-sm text-gray-500">Value of one coin in your currency</p>
                  </div>
                </div>
              </div>

              {/* Session Settings */}
              <div className="bg-white rounded-lg shadow-md p-6">
                <h2 className="text-xl font-bold text-gray-900 mb-4">Session Settings</h2>

                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Max Concurrent Sessions per Device
                    </label>
                    <input
                      type="number"
                      name="maxConcurrentSessions"
                      value={config.maxConcurrentSessions}
                      onChange={handleChange}
                      min="1"
                      max="500"
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    />
                    <p className="mt-1 text-sm text-gray-500">Maximum number of simultaneous sessions per RPi device</p>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Default Session Timeout (seconds)
                    </label>
                    <input
                      type="number"
                      name="sessionTimeout"
                      value={config.sessionTimeout}
                      onChange={handleChange}
                      min="60"
                      step="60"
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    />
                    <p className="mt-1 text-sm text-gray-500">Default timeout for sessions (3600 = 1 hour)</p>
                  </div>

                  <div className="flex items-center">
                    <input
                      type="checkbox"
                      name="allowPause"
                      checked={config.allowPause}
                      onChange={handleChange}
                      className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                    />
                    <label className="ml-2 block text-sm text-gray-700">
                      Allow users to pause sessions
                    </label>
                  </div>

                  <div className="flex items-center">
                    <input
                      type="checkbox"
                      name="requireVoucher"
                      checked={config.requireVoucher}
                      onChange={handleChange}
                      className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                    />
                    <label className="ml-2 block text-sm text-gray-700">
                      Require voucher code for sessions
                    </label>
                  </div>
                </div>
              </div>

              {/* Maintenance Mode */}
              <div className="bg-white rounded-lg shadow-md p-6">
                <h2 className="text-xl font-bold text-gray-900 mb-4">Maintenance Mode</h2>

                <div className="space-y-4">
                  <div className="flex items-start">
                    <input
                      type="checkbox"
                      name="maintenanceMode"
                      checked={config.maintenanceMode}
                      onChange={handleChange}
                      className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded mt-1"
                    />
                    <div className="ml-3">
                      <label className="block text-sm font-medium text-gray-700">
                        Enable Maintenance Mode
                      </label>
                      <p className="text-sm text-gray-500">
                        When enabled, all devices will stop accepting new sessions. Existing sessions will continue.
                      </p>
                    </div>
                  </div>

                  {config.maintenanceMode && (
                    <div className="p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
                      <p className="text-sm text-yellow-800">
                        ⚠️ <strong>Warning:</strong> Maintenance mode is currently ENABLED. All devices are not accepting new sessions.
                      </p>
                    </div>
                  )}
                </div>
              </div>

              {/* Coin Slot GPIO Configuration */}
              <div className="bg-white rounded-lg shadow-md p-6">
                <h2 className="text-xl font-bold text-gray-900 mb-4">Coin Slot Configuration</h2>
                <p className="text-gray-600 mb-4">Configure GPIO pins used by the coin acceptor hardware</p>

                <div className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Coin Pin (GPIO)
                      </label>
                      <input
                        type="number"
                        min="0"
                        max="27"
                        value={gpioConfig.coin_pin}
                        onChange={(e) => handleGpioChange('coin_pin', parseInt(e.target.value))}
                        className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                      <p className="mt-1 text-sm text-gray-500">GPIO pin for coin pulse detection (0-27)</p>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Inhibit Pin (GPIO)
                      </label>
                      <input
                        type="number"
                        min="0"
                        max="27"
                        value={gpioConfig.inhibit_pin}
                        onChange={(e) => handleGpioChange('inhibit_pin', parseInt(e.target.value))}
                        className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                      <p className="mt-1 text-sm text-gray-500">GPIO pin for enable/disable control (0-27)</p>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Pulse Timeout (ms)
                      </label>
                      <input
                        type="number"
                        min="50"
                        max="5000"
                        step="10"
                        value={gpioConfig.pulse_timeout_ms}
                        onChange={(e) => handleGpioChange('pulse_timeout_ms', parseInt(e.target.value))}
                        className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                      <p className="mt-1 text-sm text-gray-500">Time to wait after last pulse (50-5000ms)</p>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Pulse Value (PHP)
                      </label>
                      <input
                        type="number"
                        min="0.1"
                        max="100"
                        step="0.1"
                        value={gpioConfig.pulse_value}
                        onChange={(e) => handleGpioChange('pulse_value', parseFloat(e.target.value))}
                        className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                      />
                      <p className="mt-1 text-sm text-gray-500">Amount per pulse in pesos</p>
                    </div>
                  </div>

                  <div className="flex items-center">
                    <input
                      type="checkbox"
                      id="gpioEnabled"
                      checked={gpioConfig.enabled}
                      onChange={(e) => handleGpioChange('enabled', e.target.checked)}
                      className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                    />
                    <label htmlFor="gpioEnabled" className="ml-2 block text-sm text-gray-700">
                      Enable Coin Acceptor
                    </label>
                  </div>

                  <div className="flex flex-wrap gap-3 pt-4 border-t border-gray-200">
                    <button
                      type="button"
                      onClick={handleSaveGpio}
                      disabled={savingGpio}
                      className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                    >
                      {savingGpio ? 'Saving...' : 'Save GPIO Settings'}
                    </button>
                    <button
                      type="button"
                      onClick={handleRestartGpioMonitor}
                      className="px-6 py-2 bg-orange-600 text-white rounded-lg hover:bg-orange-700 transition-colors"
                    >
                      Restart GPIO Monitor
                    </button>
                  </div>

                  <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                    <p className="text-sm text-blue-800">
                      <strong>Note:</strong> After saving GPIO settings, restart the GPIO monitor service for changes to take effect. For advanced calibration and pulse testing, visit the <a href="/admin/calibration" className="underline font-medium">Calibration page</a>.
                    </p>
                  </div>
                </div>
              </div>

              {/* System Actions */}
              <div className="bg-white rounded-lg shadow-md p-6">
                <h2 className="text-xl font-bold text-gray-900 mb-4">System Actions</h2>
                <p className="text-gray-600 mb-4">Restart services or reboot the device</p>

                <div className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="p-4 border border-gray-200 rounded-lg">
                      <h3 className="font-medium text-gray-900 mb-2">Restart Backend</h3>
                      <p className="text-sm text-gray-500 mb-3">Restart the Piso WiFi backend service</p>
                      <button
                        type="button"
                        onClick={handleRestartBackend}
                        disabled={restartingBackend}
                        className="w-full px-4 py-2 bg-yellow-600 text-white rounded-lg hover:bg-yellow-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                      >
                        {restartingBackend ? 'Restarting...' : 'Restart Backend'}
                      </button>
                    </div>

                    <div className="p-4 border border-gray-200 rounded-lg">
                      <h3 className="font-medium text-gray-900 mb-2">Restart GPIO Monitor</h3>
                      <p className="text-sm text-gray-500 mb-3">Apply new coin slot settings</p>
                      <button
                        type="button"
                        onClick={handleRestartGpioMonitor}
                        className="w-full px-4 py-2 bg-orange-600 text-white rounded-lg hover:bg-orange-700 transition-colors"
                      >
                        Restart GPIO
                      </button>
                    </div>

                    <div className="p-4 border border-red-200 rounded-lg bg-red-50">
                      <h3 className="font-medium text-red-900 mb-2">Reboot Device</h3>
                      <p className="text-sm text-red-700 mb-3">Full system reboot (disconnects users)</p>
                      <button
                        type="button"
                        onClick={handleRestartSystem}
                        disabled={restarting}
                        className="w-full px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                      >
                        {restarting ? 'Rebooting...' : 'Reboot System'}
                      </button>
                    </div>
                  </div>

                  <div className="p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
                    <p className="text-sm text-yellow-800">
                      <strong>Warning:</strong> Restarting services or rebooting the device will temporarily interrupt active sessions. Use with caution during peak hours.
                    </p>
                  </div>
                </div>
              </div>

              {/* Action Buttons */}
              <div className="flex justify-end space-x-4">
                <button
                  type="button"
                  onClick={loadConfig}
                  className="px-6 py-2 border border-gray-300 rounded-lg text-gray-700 hover:bg-gray-50 transition-colors"
                  disabled={saving}
                >
                  Reset
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                >
                  {saving ? 'Saving...' : 'Save Settings'}
                </button>
              </div>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};

export default SettingsPage;
