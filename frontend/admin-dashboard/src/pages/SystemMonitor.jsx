import { useState, useEffect } from 'react';
import axios from 'axios';
import { format } from 'date-fns';
import {
  Cpu,
  HardDrive,
  Activity,
  Wifi,
  Users,
  AlertCircle,
  CheckCircle,
  XCircle,
} from 'lucide-react';
import toast from 'react-hot-toast';

function SystemMonitor() {
  const [systemStatus, setSystemStatus] = useState({
    cpu_usage: 0,
    memory_usage: 0,
    disk_usage: 0,
    temperature: 0,
    uptime: 0,
  });
  const [services, setServices] = useState([]);
  const [activeSessions, setActiveSessions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchSystemData();
    const interval = setInterval(fetchSystemData, 5000); // Refresh every 5s
    return () => clearInterval(interval);
  }, []);

  const fetchSystemData = async () => {
    try {
      const [statusRes, servicesRes, sessionsRes] = await Promise.all([
        axios.get('/api/system/status'),
        axios.get('/api/system/services'),
        axios.get('/api/sessions/active'),
      ]);

      setSystemStatus(statusRes.data);
      setServices(servicesRes.data);
      setActiveSessions(sessionsRes.data);
    } catch (error) {
      toast.error('Failed to load system data');
      console.error('System monitor error:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleRestartService = async (serviceName) => {
    try {
      await axios.post(`/api/system/services/${serviceName}/restart`);
      toast.success(`${serviceName} restarted successfully`);
      fetchSystemData();
    } catch (error) {
      toast.error(`Failed to restart ${serviceName}`);
      console.error('Restart error:', error);
    }
  };

  const formatUptime = (seconds) => {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    return `${days}d ${hours}h ${mins}m`;
  };

  const MetricCard = ({ title, value, icon: Icon, color, suffix = '' }) => (
    <div className="bg-white rounded-xl shadow-md p-6">
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <p className="text-sm font-medium text-gray-600">{title}</p>
          <p className="text-3xl font-bold text-gray-900 mt-2">
            {value}{suffix}
          </p>
        </div>
        <div className={`p-4 rounded-full ${color}`}>
          <Icon className="w-8 h-8 text-white" />
        </div>
      </div>
    </div>
  );

  const ServiceStatus = ({ service }) => {
    const isRunning = service.status === 'running';
    return (
      <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
        <div className="flex items-center gap-3">
          {isRunning ? (
            <CheckCircle className="w-5 h-5 text-green-500" />
          ) : (
            <XCircle className="w-5 h-5 text-red-500" />
          )}
          <div>
            <p className="font-medium text-gray-900">{service.name}</p>
            <p className="text-sm text-gray-500">{service.description}</p>
          </div>
        </div>
        <button
          onClick={() => handleRestartService(service.name)}
          className="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white text-sm font-medium rounded-lg transition-colors"
        >
          Restart
        </button>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">System Monitor</h1>
        <p className="text-gray-600 mt-1">Real-time system health and performance</p>
      </div>

      {/* System Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <MetricCard
          title="CPU Usage"
          value={systemStatus.cpu_usage}
          icon={Cpu}
          color="bg-blue-500"
          suffix="%"
        />
        <MetricCard
          title="Memory Usage"
          value={systemStatus.memory_usage}
          icon={HardDrive}
          color="bg-purple-500"
          suffix="%"
        />
        <MetricCard
          title="Disk Usage"
          value={systemStatus.disk_usage}
          icon={HardDrive}
          color="bg-orange-500"
          suffix="%"
        />
        <MetricCard
          title="Temperature"
          value={systemStatus.temperature}
          icon={Activity}
          color="bg-red-500"
          suffix="°C"
        />
      </div>

      {/* Uptime */}
      <div className="bg-white rounded-xl shadow-md p-6 mb-6">
        <div className="flex items-center gap-3">
          <div className="p-3 bg-green-100 rounded-lg">
            <CheckCircle className="w-6 h-6 text-green-600" />
          </div>
          <div>
            <p className="text-sm text-gray-600">System Uptime</p>
            <p className="text-2xl font-bold text-gray-900">
              {formatUptime(systemStatus.uptime)}
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Services Status */}
        <div className="bg-white rounded-xl shadow-md p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            Services Status
          </h3>
          <div className="space-y-3">
            {services.map((service) => (
              <ServiceStatus key={service.name} service={service} />
            ))}
          </div>
        </div>

        {/* Active Sessions */}
        <div className="bg-white rounded-xl shadow-md p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Users className="w-5 h-5" />
            Active Sessions ({activeSessions.length})
          </h3>
          <div className="space-y-3 max-h-96 overflow-y-auto">
            {activeSessions.map((session) => (
              <div key={session.id} className="p-3 bg-gray-50 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <code className="text-xs font-mono text-gray-700">
                    {session.mac_address}
                  </code>
                  <span className="px-2 py-1 bg-green-100 text-green-800 text-xs font-semibold rounded-full">
                    Active
                  </span>
                </div>
                <div className="flex items-center justify-between text-sm text-gray-600">
                  <span>₱{session.total_paid}</span>
                  <span>{session.remaining_seconds / 60} min left</span>
                </div>
              </div>
            ))}
            {activeSessions.length === 0 && (
              <div className="text-center py-8 text-gray-500">
                <AlertCircle className="w-12 h-12 mx-auto mb-2 text-gray-400" />
                <p>No active sessions</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default SystemMonitor;
