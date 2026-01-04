import { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell } from 'recharts';
import Sidebar from '../components/Sidebar';
import StatsCard from '../components/StatsCard';
import { dashboardAPI, systemAPI } from '../services/api';

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'];

const DashboardPage = () => {
  const [dashboardStats, setDashboardStats] = useState(null);
  const [systemInfo, setSystemInfo] = useState(null);
  const [connectedUsers, setConnectedUsers] = useState(null);
  const [revenueChart, setRevenueChart] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Load all dashboard data
  const loadDashboardData = async () => {
    try {
      setLoading(true);
      setError('');

      // Fetch all data in parallel
      const [statsRes, systemRes, usersRes, chartRes] = await Promise.all([
        dashboardAPI.getStats(),
        systemAPI.getInfo(),
        systemAPI.getConnectedUsers(),
        dashboardAPI.getRevenueChart(7)
      ]);

      setDashboardStats(statsRes.data.data);
      setSystemInfo(systemRes.data.data);
      setConnectedUsers(usersRes.data.data);
      setRevenueChart(chartRes.data.data);
    } catch (err) {
      setError('Failed to load dashboard data');
      console.error('Dashboard error:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboardData();

    // Refresh data every 30 seconds for real-time updates (reduced from 5s to lower server load)
    const interval = setInterval(loadDashboardData, 30000);

    return () => clearInterval(interval);
  }, []);

  // Format bytes to human readable
  const formatBytes = (bytes) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
  };

  // Format uptime to human readable
  const formatUptime = (seconds) => {
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    return `${days}d ${hours}h ${minutes}m`;
  };

  if (loading && !dashboardStats) {
    return (
      <div className="flex h-screen">
        <Sidebar />
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-4 text-gray-600">Loading dashboard...</p>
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
            <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
            <p className="text-gray-600 mt-1">Real-time system monitoring and statistics</p>
          </div>

          {error && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-600">{error}</p>
            </div>
          )}

          {/* System Status Cards */}
          <div className="mb-8">
            <h2 className="text-xl font-bold text-gray-900 mb-4">System Status</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              <StatsCard
                title="CPU Usage"
                value={`${systemInfo?.system?.cpuUsage?.toFixed(1) || 0}%`}
                icon="🖥️"
                color="blue"
              />
              <StatsCard
                title="RAM Usage"
                value={`${systemInfo?.system?.memoryPercent?.toFixed(1) || 0}%`}
                icon="💾"
                color="purple"
                subtitle={`${formatBytes(systemInfo?.system?.usedMemory || 0)} / ${formatBytes(systemInfo?.system?.totalMemory || 0)}`}
              />
              <StatsCard
                title="Storage"
                value={`${systemInfo?.system?.storage?.percent || 0}%`}
                icon="💿"
                color="yellow"
                subtitle={`${systemInfo?.system?.storage?.used || 0}G / ${systemInfo?.system?.storage?.total || 0}G`}
              />
              <StatsCard
                title="Uptime"
                value={formatUptime(systemInfo?.system?.uptime || 0)}
                icon="⏱️"
                color="green"
              />
            </div>
          </div>

          {/* Network Statistics */}
          <div className="mb-8">
            <div className="bg-white rounded-lg shadow-md p-6">
              <h2 className="text-xl font-bold text-gray-900 mb-4">Network Statistics</h2>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="text-center">
                  <p className="text-sm text-gray-600">RX Bytes</p>
                  <p className="text-2xl font-bold text-blue-600">
                    {formatBytes(systemInfo?.system?.network?.rx_bytes || 0)}
                  </p>
                </div>
                <div className="text-center">
                  <p className="text-sm text-gray-600">TX Bytes</p>
                  <p className="text-2xl font-bold text-green-600">
                    {formatBytes(systemInfo?.system?.network?.tx_bytes || 0)}
                  </p>
                </div>
                <div className="text-center">
                  <p className="text-sm text-gray-600">RX Packets</p>
                  <p className="text-2xl font-bold text-blue-500">
                    {(systemInfo?.system?.network?.rx_packets || 0).toLocaleString()}
                  </p>
                </div>
                <div className="text-center">
                  <p className="text-sm text-gray-600">TX Packets</p>
                  <p className="text-2xl font-bold text-green-500">
                    {(systemInfo?.system?.network?.tx_packets || 0).toLocaleString()}
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Sales Stats Cards */}
          <div className="mb-8">
            <h2 className="text-xl font-bold text-gray-900 mb-4">Sales Overview</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              <StatsCard
                title="Today's Revenue"
                value={`₱${dashboardStats?.todayRevenue?.toFixed(2) || '0.00'}`}
                icon="💰"
                color="green"
              />
              <StatsCard
                title="Total Revenue"
                value={`₱${dashboardStats?.totalRevenue?.toFixed(2) || '0.00'}`}
                icon="💵"
                color="emerald"
              />
              <StatsCard
                title="Active Sessions"
                value={dashboardStats?.activeSessions || 0}
                icon="🔌"
                color="blue"
              />
              <StatsCard
                title="Today's Sessions"
                value={dashboardStats?.todaySessions || 0}
                icon="📊"
                color="purple"
              />
            </div>
          </div>

          {/* Connected Users */}
          <div className="mb-8">
            <div className="bg-white rounded-lg shadow-md p-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl font-bold text-gray-900">
                  Connected Users ({connectedUsers?.connected_count || 0})
                </h2>
                <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-green-100 text-green-800">
                  Live
                </span>
              </div>
              {connectedUsers?.devices && connectedUsers.devices.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="min-w-full">
                    <thead>
                      <tr className="border-b border-gray-200">
                        <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">MAC Address</th>
                        <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">IP Address</th>
                        <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Rate Plan</th>
                        <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {connectedUsers.devices.map((device, index) => (
                        <tr key={index} className="border-b border-gray-100 hover:bg-gray-50">
                          <td className="py-3 px-4 text-sm font-mono text-gray-900">{device.mac_address}</td>
                          <td className="py-3 px-4 text-sm text-gray-600">{device.ip_address}</td>
                          <td className="py-3 px-4 text-sm text-gray-600">
                            {device.session?.rate_plan_name || 'No active session'}
                          </td>
                          <td className="py-3 px-4">
                            <span className={`inline-flex px-2 py-1 text-xs font-medium rounded-full ${
                              device.session
                                ? 'bg-green-100 text-green-800'
                                : 'bg-gray-100 text-gray-800'
                            }`}>
                              {device.session ? 'Active' : 'Connected'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="text-center py-8 text-gray-500">
                  <p>No devices currently connected</p>
                </div>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
            {/* Revenue Chart */}
            <div className="bg-white rounded-lg shadow-md p-6">
              <h2 className="text-xl font-bold text-gray-900 mb-4">Revenue (Last 7 Days)</h2>
              {revenueChart && revenueChart.length > 0 ? (
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={revenueChart}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="date" />
                    <YAxis />
                    <Tooltip />
                    <Line type="monotone" dataKey="revenue" stroke="#3b82f6" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <div className="h-64 flex items-center justify-center text-gray-500">
                  No revenue data available
                </div>
              )}
            </div>

            {/* Revenue by Payment Method */}
            <div className="bg-white rounded-lg shadow-md p-6">
              <h2 className="text-xl font-bold text-gray-900 mb-4">Today's Revenue by Payment Method</h2>
              {dashboardStats?.revenueByPaymentMethod && dashboardStats.revenueByPaymentMethod.length > 0 ? (
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={dashboardStats.revenueByPaymentMethod}
                      dataKey="revenue"
                      nameKey="payment_method"
                      cx="50%"
                      cy="50%"
                      outerRadius={100}
                      label={(entry) => `${entry.payment_method}: ₱${entry.revenue.toFixed(2)}`}
                    >
                      {dashboardStats.revenueByPaymentMethod.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              ) : (
                <div className="h-64 flex items-center justify-center text-gray-500">
                  No payment data for today
                </div>
              )}
            </div>
          </div>

          {/* Revenue by Rate Plan */}
          <div className="bg-white rounded-lg shadow-md p-6 mb-8">
            <h2 className="text-xl font-bold text-gray-900 mb-4">Today's Revenue by Rate Plan</h2>
            {dashboardStats?.revenueByRatePlan && dashboardStats.revenueByRatePlan.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={dashboardStats.revenueByRatePlan}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="rate_plan_name" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="revenue" fill="#3b82f6" />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-64 flex items-center justify-center text-gray-500">
                No rate plan data for today
              </div>
            )}
          </div>

          {/* Recent Sessions */}
          <div className="bg-white rounded-lg shadow-md p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-bold text-gray-900">Recent Sessions</h2>
              <a href="/sessions" className="text-sm text-blue-600 hover:text-blue-700 font-medium">
                View All →
              </a>
            </div>
            {dashboardStats?.recentSessions && dashboardStats.recentSessions.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="min-w-full">
                  <thead>
                    <tr className="border-b border-gray-200">
                      <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Device MAC</th>
                      <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Rate Plan</th>
                      <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Status</th>
                      <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Started</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dashboardStats.recentSessions.map((session) => (
                      <tr key={session.id} className="border-b border-gray-100 hover:bg-gray-50">
                        <td className="py-3 px-4 text-sm font-mono text-gray-900">{session.device_mac}</td>
                        <td className="py-3 px-4 text-sm text-gray-600">{session.rate_plan_name}</td>
                        <td className="py-3 px-4">
                          <span
                            className={`inline-flex px-2 py-1 text-xs font-medium rounded-full ${
                              session.status === 'active'
                                ? 'bg-green-100 text-green-800'
                                : session.status === 'expired'
                                ? 'bg-gray-100 text-gray-800'
                                : 'bg-yellow-100 text-yellow-800'
                            }`}
                          >
                            {session.status}
                          </span>
                        </td>
                        <td className="py-3 px-4 text-sm text-gray-600">
                          {session.start_time ? new Date(session.start_time).toLocaleString() : 'N/A'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-center py-8 text-gray-500">
                <p>No recent sessions</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;
