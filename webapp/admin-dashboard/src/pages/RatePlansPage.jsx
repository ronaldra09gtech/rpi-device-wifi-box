import { useState, useEffect } from 'react';
import Sidebar from '../components/Sidebar';
import api from '../services/api';

const RatePlansPage = () => {
  const [ratePlans, setRatePlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [lastSynced, setLastSynced] = useState(null);

  useEffect(() => {
    loadRatePlans();
  }, []);

  const loadRatePlans = async () => {
    try {
      setLoading(true);
      setError('');
      const result = await api.get('/admin/rates');
      if (result.data.success) {
        setRatePlans(result.data.data || []);
      }
      // Get last sync time
      try {
        const syncResult = await api.get('/admin/system/info');
        if (syncResult.data.success && syncResult.data.data.sync) {
          setLastSynced(syncResult.data.data.sync.lastSync);
        }
      } catch (e) {
        console.log('Could not get sync status');
      }
    } catch (err) {
      setError('Failed to load rate plans: ' + (err.message || 'Unknown error'));
      console.error('Rate plans error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSyncFromCloud = async () => {
    try {
      setSyncing(true);
      setError('');
      setSuccess('');
      const result = await api.post('/admin/sync/rate-plans');
      if (result.data.success) {
        setSuccess('Rate plans synced from fleet management!');
        loadRatePlans();
        setTimeout(() => setSuccess(''), 3000);
      }
    } catch (err) {
      setError('Failed to sync rate plans: ' + (err.response?.data?.error || err.message || 'Unknown error'));
    } finally {
      setSyncing(false);
    }
  };

  const formatDuration = (seconds) => {
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    if (hours > 0) {
      return `${hours} hour${hours > 1 ? 's' : ''}`;
    }
    return `${minutes} min${minutes > 1 ? 's' : ''}`;
  };

  return (
    <div className="flex h-screen bg-gray-50">
      <Sidebar />
      <div className="flex-1 overflow-auto">
        <div className="p-8">
          {/* Header */}
          <div className="flex items-center justify-between mb-8">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Rate Plans</h1>
              <p className="text-gray-600 mt-1">Synced from Fleet Management (read-only)</p>
              {lastSynced && (
                <p className="text-sm text-gray-500 mt-1">
                  Last synced: {new Date(lastSynced).toLocaleString()}
                </p>
              )}
            </div>
            <button
              onClick={handleSyncFromCloud}
              disabled={syncing}
              className="px-6 py-3 bg-green-600 hover:bg-green-700 disabled:bg-gray-400 text-white font-semibold rounded-lg transition-colors flex items-center gap-2"
            >
              <svg className={`w-5 h-5 ${syncing ? 'animate-spin' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              {syncing ? 'Syncing...' : 'Sync from Cloud'}
            </button>
          </div>

          {/* Fleet Management Info */}
          <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
            <div className="flex items-start gap-3">
              <span className="text-2xl">☁️</span>
              <div>
                <h3 className="font-semibold text-blue-900">Fleet Management</h3>
                <p className="text-sm text-blue-800">
                  Rate plans are managed centrally via Firebase and synced to this device every 12 hours.
                  To add or modify rate plans, use the Fleet Management dashboard.
                </p>
              </div>
            </div>
          </div>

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

          {/* Rate Plans Grid */}
          {loading ? (
            <div className="text-center py-12">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
              <p className="mt-4 text-gray-600">Loading rate plans...</p>
            </div>
          ) : ratePlans.length === 0 ? (
            <div className="bg-white rounded-lg shadow-md p-12 text-center">
              <div className="text-6xl mb-4">💰</div>
              <h3 className="text-xl font-semibold text-gray-900 mb-2">No Rate Plans Synced</h3>
              <p className="text-gray-600 mb-4">Rate plans will be synced from Fleet Management</p>
              <button
                onClick={handleSyncFromCloud}
                disabled={syncing}
                className="px-6 py-2 bg-green-600 hover:bg-green-700 text-white font-medium rounded-lg transition-colors"
              >
                {syncing ? 'Syncing...' : 'Sync Now'}
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {ratePlans.map((plan) => (
                <div
                  key={plan.id}
                  className={`bg-white rounded-lg shadow-md overflow-hidden border-2 ${
                    plan.isActive ? 'border-green-200' : 'border-gray-200'
                  }`}
                >
                  <div className="p-6">
                    <div className="flex items-start justify-between mb-4">
                      <div className="flex-1">
                        <h3 className="text-xl font-bold text-gray-900 mb-1">{plan.name}</h3>
                        <div className="flex items-center gap-2">
                          <span
                            className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                              plan.isActive
                                ? 'bg-green-100 text-green-800'
                                : 'bg-gray-100 text-gray-800'
                            }`}
                          >
                            {plan.isActive ? 'Active' : 'Inactive'}
                          </span>
                          <span className="inline-flex px-2 py-1 text-xs font-semibold rounded-full bg-blue-100 text-blue-800">
                            {plan.billingMode === 'time' ? 'Time-based' : 'Volume-based'}
                          </span>
                        </div>
                      </div>
                      <span className="text-xs text-gray-400 bg-gray-100 px-2 py-1 rounded">
                        Synced
                      </span>
                    </div>

                    <div className="mb-4">
                      <p className="text-4xl font-bold text-blue-600">₱{plan.price.toFixed(2)}</p>
                    </div>

                    <div className="space-y-2 mb-6">
                      <div className="flex items-center text-sm text-gray-600">
                        <svg className="w-4 h-4 mr-2" fill="currentColor" viewBox="0 0 20 20">
                          <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clipRule="evenodd" />
                        </svg>
                        <span>{formatDuration(plan.duration)}</span>
                      </div>
                      {plan.dataLimitMb && (
                        <div className="flex items-center text-sm text-gray-600">
                          <svg className="w-4 h-4 mr-2" fill="currentColor" viewBox="0 0 20 20">
                            <path d="M3 12v3c0 1.657 3.134 3 7 3s7-1.343 7-3v-3c0 1.657-3.134 3-7 3s-7-1.343-7-3z" />
                            <path d="M3 7v3c0 1.657 3.134 3 7 3s7-1.343 7-3V7c0 1.657-3.134 3-7 3S3 8.657 3 7z" />
                            <path d="M17 5c0 1.657-3.134 3-7 3S3 6.657 3 5s3.134-3 7-3 7 1.343 7 3z" />
                          </svg>
                          <span>{plan.dataLimitMb} MB data limit</span>
                        </div>
                      )}
                      {plan.pricePerMb && (
                        <div className="flex items-center text-sm text-gray-600">
                          <svg className="w-4 h-4 mr-2" fill="currentColor" viewBox="0 0 20 20">
                            <path d="M8.433 7.418c.155-.103.346-.196.567-.267v1.698a2.305 2.305 0 01-.567-.267C8.07 8.34 8 8.114 8 8c0-.114.07-.34.433-.582zM11 12.849v-1.698c.22.071.412.164.567.267.364.243.433.468.433.582 0 .114-.07.34-.433.582a2.305 2.305 0 01-.567.267z" />
                            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-13a1 1 0 10-2 0v.092a4.535 4.535 0 00-1.676.662C6.602 6.234 6 7.009 6 8c0 .99.602 1.765 1.324 2.246.48.32 1.054.545 1.676.662v1.941c-.391-.127-.68-.317-.843-.504a1 1 0 10-1.51 1.31c.562.649 1.413 1.076 2.353 1.253V15a1 1 0 102 0v-.092a4.535 4.535 0 001.676-.662C13.398 13.766 14 12.991 14 12c0-.99-.602-1.765-1.324-2.246A4.535 4.535 0 0011 9.092V7.151c.391.127.68.317.843.504a1 1 0 101.511-1.31c-.563-.649-1.413-1.076-2.354-1.253V5z" clipRule="evenodd" />
                          </svg>
                          <span>₱{plan.pricePerMb.toFixed(2)} per MB</span>
                        </div>
                      )}
                    </div>

                    {plan.description && (
                      <p className="text-sm text-gray-600 mb-4 line-clamp-2">{plan.description}</p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default RatePlansPage;
