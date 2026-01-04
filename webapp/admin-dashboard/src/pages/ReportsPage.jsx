import { useState } from 'react';
import Sidebar from '../components/Sidebar';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { reportsAPI } from '../services/api';
import { format, subDays } from 'date-fns';

const ReportsPage = () => {
  const [dateRange, setDateRange] = useState({
    start: format(subDays(new Date(), 7), 'yyyy-MM-dd'),
    end: format(new Date(), 'yyyy-MM-dd'),
  });
  const [revenueData, setRevenueData] = useState(null);
  const [sessionData, setSessionData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleDateChange = (e) => {
    setDateRange({
      ...dateRange,
      [e.target.name]: e.target.value,
    });
  };

  const handleGenerateReport = async () => {
    try {
      setLoading(true);
      setError('');

      const [revenueResult, sessionsResult] = await Promise.all([
        reportsAPI.getRevenueReport({
          startDate: dateRange.start,
          endDate: dateRange.end
        }),
        reportsAPI.getSessionReport({
          startDate: dateRange.start,
          endDate: dateRange.end
        })
      ]);

      if (revenueResult.data.success) {
        setRevenueData(revenueResult.data);
      }
      if (sessionsResult.data.success) {
        setSessionData(sessionsResult.data);
      }
    } catch (err) {
      setError('Failed to generate reports: ' + (err.message || 'Unknown error'));
      console.error('Report error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async (reportType, format) => {
    // TODO: Implement export functionality with Firebase Cloud Functions
    alert('Export functionality coming soon!');
    console.log('Export requested:', reportType, format, dateRange);
  };

  const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'];

  return (
    <div className="flex h-screen bg-gray-50">
      <Sidebar />
      <div className="flex-1 overflow-auto">
        <div className="p-8">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900">Reports & Analytics</h1>
            <p className="text-gray-600 mt-1">Generate and export business reports</p>
          </div>

          {/* Date Range Selector */}
          <div className="bg-white rounded-lg shadow-md p-6 mb-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Report Parameters</h2>
            <div className="flex flex-col md:flex-row gap-4 items-end">
              <div className="flex-1">
                <label className="block text-sm font-medium text-gray-700 mb-1">Start Date</label>
                <input
                  type="date"
                  name="start"
                  value={dateRange.start}
                  onChange={handleDateChange}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
              <div className="flex-1">
                <label className="block text-sm font-medium text-gray-700 mb-1">End Date</label>
                <input
                  type="date"
                  name="end"
                  value={dateRange.end}
                  onChange={handleDateChange}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
              <button
                onClick={handleGenerateReport}
                disabled={loading}
                className="px-6 py-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-lg transition-colors disabled:opacity-50"
              >
                {loading ? 'Generating...' : 'Generate Report'}
              </button>
            </div>
          </div>

          {error && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-600">{error}</p>
            </div>
          )}

          {/* Revenue Summary */}
          {revenueData && (
            <div className="mb-6">
              <div className="bg-white rounded-lg shadow-md p-6">
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-xl font-bold text-gray-900">Revenue Summary</h2>
                  <button
                    onClick={() => handleExport('revenue', 'csv')}
                    className="px-4 py-2 bg-green-50 hover:bg-green-100 text-green-600 font-medium rounded-lg transition-colors"
                  >
                    Export CSV
                  </button>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
                  <div className="bg-blue-50 rounded-lg p-4">
                    <p className="text-sm text-blue-600 font-medium">Total Revenue</p>
                    <p className="text-2xl font-bold text-blue-900">
                      ₱{revenueData.total_revenue?.toFixed(2) || '0.00'}
                    </p>
                  </div>
                  <div className="bg-green-50 rounded-lg p-4">
                    <p className="text-sm text-green-600 font-medium">Total Sessions</p>
                    <p className="text-2xl font-bold text-green-900">{revenueData.total_sessions || 0}</p>
                  </div>
                  <div className="bg-purple-50 rounded-lg p-4">
                    <p className="text-sm text-purple-600 font-medium">Avg per Session</p>
                    <p className="text-2xl font-bold text-purple-900">
                      ₱{revenueData.avg_per_session?.toFixed(2) || '0.00'}
                    </p>
                  </div>
                  <div className="bg-yellow-50 rounded-lg p-4">
                    <p className="text-sm text-yellow-600 font-medium">Active Days</p>
                    <p className="text-2xl font-bold text-yellow-900">{revenueData.active_days || 0}</p>
                  </div>
                </div>

                {/* Revenue Chart */}
                {revenueData.daily_revenue && revenueData.daily_revenue.length > 0 && (
                  <div style={{ width: '100%', height: '320px', minHeight: '320px' }}>
                    <ResponsiveContainer width="100%" height={320}>
                      <BarChart data={revenueData.daily_revenue}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="date" />
                        <YAxis />
                        <Tooltip />
                        <Bar dataKey="revenue" fill="#3b82f6" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Session Analytics */}
          {sessionData && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Session Status */}
              <div className="bg-white rounded-lg shadow-md p-6">
                <div className="flex items-center justify-between mb-6">
                  <h2 className="text-xl font-bold text-gray-900">Session Status</h2>
                  <button
                    onClick={() => handleExport('sessions', 'csv')}
                    className="px-4 py-2 bg-green-50 hover:bg-green-100 text-green-600 font-medium rounded-lg transition-colors"
                  >
                    Export CSV
                  </button>
                </div>

                {sessionData.by_status && (
                  <div style={{ width: '100%', height: '320px', minHeight: '320px' }}>
                    <ResponsiveContainer width="100%" height={320}>
                      <PieChart>
                        <Pie
                          data={sessionData.by_status}
                          cx="50%"
                          cy="50%"
                          labelLine={false}
                          label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                          outerRadius={80}
                          fill="#8884d8"
                          dataKey="value"
                        >
                          {sessionData.by_status.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>

              {/* Rate Plan Performance */}
              <div className="bg-white rounded-lg shadow-md p-6">
                <h2 className="text-xl font-bold text-gray-900 mb-6">Top Rate Plans</h2>

                {sessionData.by_rate_plan && sessionData.by_rate_plan.length > 0 ? (
                  <div className="space-y-4">
                    {sessionData.by_rate_plan.slice(0, 5).map((plan, index) => (
                      <div key={index} className="border-b border-gray-100 pb-4 last:border-0">
                        <div className="flex items-center justify-between mb-2">
                          <span className="font-medium text-gray-900">{plan.name}</span>
                          <span className="text-sm font-semibold text-blue-600">
                            ₱{plan.revenue?.toFixed(2) || '0.00'}
                          </span>
                        </div>
                        <div className="flex items-center gap-4 text-sm text-gray-600">
                          <span>{plan.sessions} sessions</span>
                          <span>•</span>
                          <span>₱{plan.price?.toFixed(2) || '0.00'} each</span>
                        </div>
                        <div className="mt-2 w-full bg-gray-200 rounded-full h-2">
                          <div
                            className="bg-blue-600 h-2 rounded-full"
                            style={{
                              width: `${((plan.sessions / sessionData.total_sessions) * 100).toFixed(0)}%`,
                            }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-center text-gray-500 py-8">No data available</p>
                )}
              </div>
            </div>
          )}

          {/* No Data Message */}
          {!loading && !revenueData && !sessionData && (
            <div className="bg-white rounded-lg shadow-md p-12 text-center">
              <div className="text-6xl mb-4">📊</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">No Reports Generated</h3>
              <p className="text-gray-600">Select a date range and click "Generate Report" to view analytics</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ReportsPage;
