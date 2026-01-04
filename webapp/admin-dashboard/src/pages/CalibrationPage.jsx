import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import Sidebar from '../components/Sidebar';

const API_URL = import.meta.env.VITE_API_BASE_URL || 'http://10.0.0.1:3000/api/v1';

export default function CalibrationPage() {
  const [calibration, setCalibration] = useState({
    coin_pin: 2,
    inhibit_pin: 20,
    pulse_timeout_ms: 200,
    debounce_ms: 50,
    pulse_value: 1,
    enabled: true
  });

  const [monitorStatus, setMonitorStatus] = useState({
    active: false,
    enabled: false,
    state: 'unknown'
  });

  const [pulseEvents, setPulseEvents] = useState([]);
  const [isMonitoring, setIsMonitoring] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [message, setMessage] = useState(null);
  const eventSourceRef = useRef(null);

  // Load calibration settings
  const loadCalibration = async () => {
    try {
      const response = await axios.get(`${API_URL}/calibration`);
      if (response.data.success) {
        setCalibration(response.data.calibration);
      }
    } catch (error) {
      console.error('Error loading calibration:', error);
      showMessage('Failed to load calibration settings', 'error');
    }
  };

  // Load monitor status
  const loadMonitorStatus = async () => {
    try {
      const response = await axios.get(`${API_URL}/calibration/monitor-status`);
      if (response.data.success) {
        setMonitorStatus(response.data.status);
      }
    } catch (error) {
      console.error('Error loading monitor status:', error);
    }
  };

  useEffect(() => {
    loadCalibration();
    loadMonitorStatus();

    // Refresh monitor status every 5 seconds
    const interval = setInterval(loadMonitorStatus, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleChange = (field, value) => {
    setCalibration(prev => ({ ...prev, [field]: value }));
  };

  const showMessage = (text, type = 'success') => {
    setMessage({ text, type });
    setTimeout(() => setMessage(null), 5000);
  };

  const handleSave = async () => {
    setIsSaving(true);
    try {
      const response = await axios.post(`${API_URL}/calibration`, calibration);
      if (response.data.success) {
        showMessage('Calibration settings saved! Restart GPIO monitor to apply changes.', 'success');
        loadCalibration();
      }
    } catch (error) {
      console.error('Error saving calibration:', error);
      showMessage(error.response?.data?.error || 'Failed to save calibration', 'error');
    } finally {
      setIsSaving(false);
    }
  };

  const handleReset = async () => {
    if (!confirm('Reset calibration to default settings?')) return;

    try {
      const response = await axios.post(`${API_URL}/calibration/reset`);
      if (response.data.success) {
        showMessage('Calibration reset to defaults', 'success');
        loadCalibration();
      }
    } catch (error) {
      console.error('Error resetting calibration:', error);
      showMessage('Failed to reset calibration', 'error');
    }
  };

  const handleRestartMonitor = async () => {
    try {
      const response = await axios.post(`${API_URL}/calibration/restart-monitor`);
      if (response.data.success) {
        showMessage('GPIO monitor restarted successfully', 'success');
        setTimeout(loadMonitorStatus, 2000);
      }
    } catch (error) {
      console.error('Error restarting monitor:', error);
      showMessage('Failed to restart GPIO monitor', 'error');
    }
  };

  const startPulseMonitoring = () => {
    if (eventSourceRef.current) return;

    setIsMonitoring(true);
    setPulseEvents([]);

    const eventSource = new EventSource(`${API_URL}/calibration/pulse-test`);
    eventSourceRef.current = eventSource;

    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'pulse') {
          setPulseEvents(prev => [{
            ...data,
            id: Date.now()
          }, ...prev].slice(0, 50)); // Keep last 50 events
        }
      } catch (error) {
        console.error('Error parsing pulse event:', error);
      }
    };

    eventSource.onerror = (error) => {
      console.error('EventSource error:', error);
      stopPulseMonitoring();
    };
  };

  const stopPulseMonitoring = () => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    setIsMonitoring(false);
  };

  const clearPulseEvents = async () => {
    setPulseEvents([]);
    try {
      await axios.post(`${API_URL}/calibration/pulse-clear`);
    } catch (error) {
      console.error('Error clearing pulse events:', error);
    }
  };

  const testCoin = async (amount) => {
    try {
      const response = await axios.post(`${API_URL}/coin-acceptor/mock`, { amount });
      if (response.data.success) {
        showMessage(`Test coin of ₱${amount} inserted`, 'success');
      }
    } catch (error) {
      console.error('Error testing coin:', error);
      showMessage('Failed to test coin', 'error');
    }
  };

  return (
    <div className="flex h-screen bg-gray-50">
      <Sidebar />
      <div className="flex-1 overflow-auto">
        <div className="p-6 max-w-7xl mx-auto">
          <div className="mb-6">
            <h1 className="text-3xl font-bold text-gray-900">Coin Slot Calibration</h1>
            <p className="mt-2 text-gray-600">Configure and test coin acceptor settings</p>
          </div>

      {/* Message Alert */}
      {message && (
        <div className={`mb-6 p-4 rounded-lg ${
          message.type === 'error' ? 'bg-red-50 text-red-800 border border-red-200' : 'bg-green-50 text-green-800 border border-green-200'
        }`}>
          {message.text}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Calibration Settings */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <span className="text-2xl">⚙️</span>
            Calibration Settings
          </h2>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Coin Pin (GPIO)
              </label>
              <input
                type="number"
                min="0"
                max="27"
                value={calibration.coin_pin}
                onChange={(e) => handleChange('coin_pin', parseInt(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <p className="mt-1 text-xs text-gray-500">GPIO pin for coin pulse detection (0-27)</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Inhibit Pin (GPIO)
              </label>
              <input
                type="number"
                min="0"
                max="27"
                value={calibration.inhibit_pin}
                onChange={(e) => handleChange('inhibit_pin', parseInt(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <p className="mt-1 text-xs text-gray-500">GPIO pin for enable/disable control (0-27)</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Pulse Timeout (ms)
              </label>
              <input
                type="number"
                min="50"
                max="5000"
                step="10"
                value={calibration.pulse_timeout_ms}
                onChange={(e) => handleChange('pulse_timeout_ms', parseInt(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <p className="mt-1 text-xs text-gray-500">Time to wait after last pulse before counting (50-5000ms)</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Debounce Time (ms)
              </label>
              <input
                type="number"
                min="10"
                max="500"
                step="5"
                value={calibration.debounce_ms}
                onChange={(e) => handleChange('debounce_ms', parseInt(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <p className="mt-1 text-xs text-gray-500">Ignore pulses within this time (10-500ms)</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Pulse Value (₱)
              </label>
              <input
                type="number"
                min="0.1"
                max="100"
                step="0.1"
                value={calibration.pulse_value}
                onChange={(e) => handleChange('pulse_value', parseFloat(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <p className="mt-1 text-xs text-gray-500">Amount per pulse in pesos</p>
            </div>

            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                id="enabled"
                checked={calibration.enabled}
                onChange={(e) => handleChange('enabled', e.target.checked)}
                className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
              />
              <label htmlFor="enabled" className="text-sm font-medium text-gray-700">
                Enable Coin Acceptor
              </label>
            </div>

            <div className="flex gap-3 pt-4">
              <button
                onClick={handleSave}
                disabled={isSaving}
                className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
              >
                {isSaving ? 'Saving...' : 'Save Settings'}
              </button>
              <button
                onClick={handleReset}
                className="px-4 py-2 border border-gray-300 rounded-md hover:bg-gray-50"
              >
                Reset
              </button>
            </div>
          </div>
        </div>

        {/* Monitor Status & Test */}
        <div className="space-y-6">
          {/* GPIO Monitor Status */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
              <span className="text-2xl">📊</span>
              GPIO Monitor Status
            </h2>

            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-gray-700">Service Status:</span>
                <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                  monitorStatus.state === 'running' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                }`}>
                  {monitorStatus.state}
                </span>
              </div>

              <div className="flex justify-between items-center">
                <span className="text-gray-700">Auto-start:</span>
                <span className={`px-3 py-1 rounded-full text-sm font-medium ${
                  monitorStatus.enabled ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'
                }`}>
                  {monitorStatus.enabled ? 'Enabled' : 'Disabled'}
                </span>
              </div>

              <button
                onClick={handleRestartMonitor}
                className="w-full bg-orange-600 text-white px-4 py-2 rounded-md hover:bg-orange-700 mt-4"
              >
                Restart GPIO Monitor
              </button>
              <p className="text-xs text-gray-500 text-center">
                Restart to apply new calibration settings
              </p>
            </div>
          </div>

          {/* Test Coins */}
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
              <span className="text-2xl">🪙</span>
              Test Coin Insert
            </h2>

            <div className="grid grid-cols-2 gap-3">
              <button
                onClick={() => testCoin(1)}
                className="bg-yellow-500 text-white px-4 py-3 rounded-md hover:bg-yellow-600 font-medium"
              >
                ₱1
              </button>
              <button
                onClick={() => testCoin(5)}
                className="bg-yellow-600 text-white px-4 py-3 rounded-md hover:bg-yellow-700 font-medium"
              >
                ₱5
              </button>
              <button
                onClick={() => testCoin(10)}
                className="bg-yellow-700 text-white px-4 py-3 rounded-md hover:bg-yellow-800 font-medium"
              >
                ₱10
              </button>
              <button
                onClick={() => testCoin(20)}
                className="bg-yellow-800 text-white px-4 py-3 rounded-md hover:bg-yellow-900 font-medium"
              >
                ₱20
              </button>
            </div>
            <p className="mt-4 text-sm text-gray-600">
              Simulate coin insertion for testing (software only)
            </p>
          </div>
        </div>
      </div>

      {/* Pulse Monitoring */}
      <div className="mt-6 bg-white rounded-lg shadow p-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-semibold flex items-center gap-2">
            <span className="text-2xl">📡</span>
            Real-Time Pulse Monitor
          </h2>
          <div className="flex gap-2">
            <button
              onClick={clearPulseEvents}
              className="px-4 py-2 border border-gray-300 rounded-md hover:bg-gray-50"
            >
              Clear
            </button>
            {isMonitoring ? (
              <button
                onClick={stopPulseMonitoring}
                className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700"
              >
                Stop Monitoring
              </button>
            ) : (
              <button
                onClick={startPulseMonitoring}
                className="px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700"
              >
                Start Monitoring
              </button>
            )}
          </div>
        </div>

        {isMonitoring && (
          <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-md flex items-center gap-2">
            <div className="w-3 h-3 bg-green-500 rounded-full animate-pulse"></div>
            <span className="text-green-800 font-medium">Monitoring active - Insert coins to see pulses</span>
          </div>
        )}

        <div className="space-y-2 max-h-96 overflow-y-auto">
          {pulseEvents.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <p>No pulse events detected</p>
              <p className="text-sm mt-2">
                {isMonitoring ? 'Insert coins or click test buttons above' : 'Start monitoring to detect pulses'}
              </p>
            </div>
          ) : (
            pulseEvents.map((event, index) => (
              <div
                key={event.id || index}
                className="p-3 bg-gray-50 rounded-md border border-gray-200 flex justify-between items-center"
              >
                <div>
                  <span className="font-mono text-lg font-bold text-green-600">₱{event.amount}</span>
                  <span className="text-gray-600 ml-3">
                    {event.pulses} {event.pulses === 1 ? 'pulse' : 'pulses'}
                  </span>
                  <span className="text-xs text-gray-500 ml-3">
                    {event.source}
                  </span>
                </div>
                <span className="text-xs text-gray-500">
                  {new Date(event.timestamp).toLocaleTimeString()}
                </span>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Help Section */}
      <div className="mt-6 bg-blue-50 border border-blue-200 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-blue-900 mb-3">💡 Calibration Guide</h3>
        <div className="text-sm text-blue-800 space-y-2">
          <p><strong>1. Pin Configuration:</strong> Set the correct GPIO pins for your coin acceptor hardware.</p>
          <p><strong>2. Timing Adjustments:</strong> Adjust timeout and debounce based on your coin acceptor's pulse characteristics.</p>
          <p><strong>3. Pulse Value:</strong> Set how much each pulse represents (typically 1 peso per pulse for Philippine coin acceptors).</p>
          <p><strong>4. Testing:</strong> Use the real-time monitor to observe pulse behavior and fine-tune settings.</p>
          <p><strong>5. Apply Changes:</strong> After saving settings, restart the GPIO monitor for changes to take effect.</p>
        </div>
      </div>
    </div>
      </div>
    </div>
  );
}
