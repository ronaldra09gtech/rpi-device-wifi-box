import { useState, useEffect } from 'react';
import Sidebar from '../components/Sidebar';
import { sessionsAPI } from '../services/api';
import { format } from 'date-fns';

const SessionsPage = () => {
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [filter, setFilter] = useState('all'); // all, active, expired, pending
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    loadSessions();
  }, [filter]);

  const loadSessions = async () => {
    try {
      setLoading(true);
      setError('');

      const params = filter !== 'all' ? { status: filter } : {};
      const result = await sessionsAPI.getAll(params);

      if (result.data.success) {
        setSessions(result.data.data.sessions || []);
      } else {
        setError('Failed to load sessions');
      }
    } catch (err) {
      setError('Failed to load sessions: ' + (err.message || 'Unknown error'));
      console.error('Sessions error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleTerminate = async (sessionId) => {
    if (!confirm('Are you sure you want to terminate this session?')) return;

    try {
      const result = await sessionsAPI.terminate(sessionId);

      if (result.data.success) {
        loadSessions();
      } else {
        alert('Failed to terminate session');
      }
    } catch (err) {
      alert('Failed to terminate session: ' + (err.message || 'Unknown error'));
      console.error('Terminate error:', err);
    }
  };

  const filteredSessions = sessions.filter((session) =>
    session.device_mac.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="flex h-screen bg-gray-50">
      <Sidebar />
      <div className="flex-1 overflow-auto">
        <div className="p-8">
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-bold text-gray-900">Sessions Management</h1>
            <p className="text-gray-600 mt-1">View and manage all WiFi sessions</p>
          </div>

          {/* Filters and Search */}
          <div className="bg-white rounded-lg shadow-md p-6 mb-6">
            <div className="flex flex-col md:flex-row gap-4">
              {/* Status Filter */}
              <div className="flex-1">
                <label className="block text-sm font-medium text-gray-700 mb-2">Filter by Status</label>
                <div className="flex gap-2">
                  {['all', 'active', 'pending', 'expired'].map((status) => (
                    <button
                      key={status}
                      onClick={() => setFilter(status)}
                      className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                        filter === status
                          ? 'bg-blue-600 text-white'
                          : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                      }`}
                    >
                      {status.charAt(0).toUpperCase() + status.slice(1)}
                    </button>
                  ))}
                </div>
              </div>

              {/* Search */}
              <div className="flex-1">
                <label className="block text-sm font-medium text-gray-700 mb-2">Search Device</label>
                <input
                  type="text"
                  placeholder="Search by MAC address..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
            </div>
          </div>

          {error && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-600">{error}</p>
            </div>
          )}

          {/* Sessions Table */}
          <div className="bg-white rounded-lg shadow-md overflow-hidden">
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Device MAC</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Rate Plan</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Status</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Start Time</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">End Time</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Revenue</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-gray-700">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {loading ? (
                    <tr>
                      <td colSpan="7" className="py-8 text-center text-gray-500">
                        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
                        <p className="mt-2">Loading sessions...</p>
                      </td>
                    </tr>
                  ) : filteredSessions.length === 0 ? (
                    <tr>
                      <td colSpan="7" className="py-8 text-center text-gray-500">
                        No sessions found
                      </td>
                    </tr>
                  ) : (
                    filteredSessions.map((session) => (
                      <tr key={session.id} className="border-b border-gray-100 hover:bg-gray-50">
                        <td className="py-3 px-4 text-sm text-gray-900 font-mono">{session.device_mac}</td>
                        <td className="py-3 px-4 text-sm text-gray-600">{session.rate_plan?.name || 'N/A'}</td>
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
                          {session.start_time ? format(new Date(session.start_time), 'MMM dd, HH:mm') : '-'}
                        </td>
                        <td className="py-3 px-4 text-sm text-gray-600">
                          {session.end_time ? format(new Date(session.end_time), 'MMM dd, HH:mm') : '-'}
                        </td>
                        <td className="py-3 px-4 text-sm font-medium text-gray-900">
                          ₱{session.rate_plan?.price?.toFixed(2) || '0.00'}
                        </td>
                        <td className="py-3 px-4">
                          {session.status === 'active' && (
                            <button
                              onClick={() => handleTerminate(session.id)}
                              className="text-sm text-red-600 hover:text-red-700 font-medium"
                            >
                              Terminate
                            </button>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Summary Stats */}
          <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-white rounded-lg shadow-md p-4">
              <p className="text-sm text-gray-600">Total Sessions</p>
              <p className="text-2xl font-bold text-gray-900">{sessions.length}</p>
            </div>
            <div className="bg-white rounded-lg shadow-md p-4">
              <p className="text-sm text-gray-600">Active Sessions</p>
              <p className="text-2xl font-bold text-green-600">
                {sessions.filter((s) => s.status === 'active').length}
              </p>
            </div>
            <div className="bg-white rounded-lg shadow-md p-4">
              <p className="text-sm text-gray-600">Total Revenue</p>
              <p className="text-2xl font-bold text-blue-600">
                ₱
                {sessions
                  .reduce((sum, s) => sum + (s.rate_plan?.price || 0), 0)
                  .toFixed(2)}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SessionsPage;
