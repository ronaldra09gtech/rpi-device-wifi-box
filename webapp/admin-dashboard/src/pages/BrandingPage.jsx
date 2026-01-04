import { useState, useEffect } from 'react';
import Sidebar from '../components/Sidebar';
import api, { brandingAPI } from '../services/api';

const BrandingPage = () => {
  const [branding, setBranding] = useState({
    businessName: '',
    tagline: '',
    primaryColor: '#3b82f6',
    secondaryColor: '#10b981',
    logoUrl: '',
    contactEmail: '',
    contactPhone: '',
    footerText: ''
  });

  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [lastSynced, setLastSynced] = useState(null);

  useEffect(() => {
    loadBranding();
  }, []);

  const loadBranding = async () => {
    try {
      setLoading(true);
      const result = await brandingAPI.getBranding();
      if (result.data.success) {
        setBranding(result.data.branding);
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
      setError('Failed to load branding: ' + (err.message || 'Unknown error'));
      console.error('Load branding error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSyncFromCloud = async () => {
    try {
      setSyncing(true);
      setError('');
      setSuccess('');
      const result = await api.post('/admin/sync/branding');
      if (result.data.success) {
        setSuccess('Branding synced from fleet management!');
        loadBranding();
        setTimeout(() => setSuccess(''), 3000);
      }
    } catch (err) {
      setError('Failed to sync branding: ' + (err.response?.data?.error || err.message || 'Unknown error'));
    } finally {
      setSyncing(false);
    }
  };

  if (loading) {
    return (
      <div className="flex h-screen">
        <Sidebar />
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-4 text-gray-600">Loading branding settings...</p>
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
          <div className="flex items-center justify-between mb-8">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Branding & Customization</h1>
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
                  Branding settings are managed centrally via Firebase and synced to this device every 12 hours.
                  To modify branding, use the Fleet Management dashboard.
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

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* Settings Display (Read-only) */}
            <div className="lg:col-span-2">
              <div className="space-y-6">
                {/* Business Information */}
                <div className="bg-white rounded-lg shadow-md p-6">
                  <div className="flex items-center justify-between mb-6">
                    <h2 className="text-xl font-bold text-gray-900">Business Information</h2>
                    <span className="text-xs text-gray-400 bg-gray-100 px-2 py-1 rounded">Synced</span>
                  </div>

                  <div className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-500 mb-1">
                        Business Name
                      </label>
                      <div className="px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg text-gray-900">
                        {branding.businessName || '-'}
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-500 mb-1">
                        Tagline
                      </label>
                      <div className="px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg text-gray-900">
                        {branding.tagline || '-'}
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-500 mb-1">
                        Logo URL
                      </label>
                      <div className="px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg text-gray-900 truncate">
                        {branding.logoUrl || '-'}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Color Scheme */}
                <div className="bg-white rounded-lg shadow-md p-6">
                  <div className="flex items-center justify-between mb-6">
                    <h2 className="text-xl font-bold text-gray-900">Color Scheme</h2>
                    <span className="text-xs text-gray-400 bg-gray-100 px-2 py-1 rounded">Synced</span>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-500 mb-1">
                        Primary Color
                      </label>
                      <div className="flex items-center gap-3">
                        <div
                          className="h-10 w-10 rounded-lg border border-gray-200"
                          style={{ backgroundColor: branding.primaryColor }}
                        ></div>
                        <span className="text-gray-900 font-mono">{branding.primaryColor}</span>
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-500 mb-1">
                        Secondary Color
                      </label>
                      <div className="flex items-center gap-3">
                        <div
                          className="h-10 w-10 rounded-lg border border-gray-200"
                          style={{ backgroundColor: branding.secondaryColor }}
                        ></div>
                        <span className="text-gray-900 font-mono">{branding.secondaryColor}</span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Contact Information */}
                <div className="bg-white rounded-lg shadow-md p-6">
                  <div className="flex items-center justify-between mb-6">
                    <h2 className="text-xl font-bold text-gray-900">Contact Information</h2>
                    <span className="text-xs text-gray-400 bg-gray-100 px-2 py-1 rounded">Synced</span>
                  </div>

                  <div className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-500 mb-1">
                        Contact Email
                      </label>
                      <div className="px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg text-gray-900">
                        {branding.contactEmail || '-'}
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-500 mb-1">
                        Contact Phone
                      </label>
                      <div className="px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg text-gray-900">
                        {branding.contactPhone || '-'}
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-gray-500 mb-1">
                        Footer Text
                      </label>
                      <div className="px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg text-gray-900">
                        {branding.footerText || '-'}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Live Preview */}
            <div className="lg:col-span-1">
              <div className="sticky top-8">
                <div className="bg-white rounded-lg shadow-md p-6">
                  <h2 className="text-xl font-bold text-gray-900 mb-4">Live Preview</h2>
                  <p className="text-sm text-gray-600 mb-6">
                    Current branding on the captive portal
                  </p>

                  {/* Preview Card */}
                  <div
                    className="border-2 border-gray-200 rounded-lg overflow-hidden"
                    style={{
                      background: `linear-gradient(to bottom right, ${branding.primaryColor}15, ${branding.secondaryColor}15)`
                    }}
                  >
                    {/* Header */}
                    <div
                      className="p-6 text-white"
                      style={{ backgroundColor: branding.primaryColor }}
                    >
                      {branding.logoUrl ? (
                        <div className="flex justify-center mb-3">
                          <img
                            src={branding.logoUrl}
                            alt="Logo"
                            className="h-16 w-16 object-contain bg-white rounded-lg p-2"
                            onError={(e) => {
                              e.target.style.display = 'none';
                            }}
                          />
                        </div>
                      ) : (
                        <div className="flex justify-center mb-3">
                          <div className="h-16 w-16 bg-white bg-opacity-20 rounded-lg flex items-center justify-center">
                            <svg className="w-8 h-8 text-white" fill="currentColor" viewBox="0 0 20 20">
                              <path d="M10 2a8 8 0 018 8c0 3.314-2.019 6.158-4.892 7.386l-1.532-1.532A6 6 0 0016 10a6 6 0 10-6 6c.343 0 .677-.029 1-.084v2.024A8.003 8.003 0 0110 18a8 8 0 010-16z" />
                            </svg>
                          </div>
                        </div>
                      )}
                      <h3 className="text-2xl font-bold text-center">
                        {branding.businessName || 'Business Name'}
                      </h3>
                      {branding.tagline && (
                        <p className="text-center text-sm mt-1 opacity-90">
                          {branding.tagline}
                        </p>
                      )}
                    </div>

                    {/* Content */}
                    <div className="p-6">
                      <div className="bg-white rounded-lg p-4 mb-4">
                        <p className="text-sm text-gray-600 mb-3">Select a plan to get started:</p>
                        <div className="space-y-2">
                          <div className="flex items-center justify-between p-3 border border-gray-200 rounded-lg">
                            <span className="text-sm font-medium">30 Minutes</span>
                            <span className="font-bold" style={{ color: branding.primaryColor }}>
                              ₱5.00
                            </span>
                          </div>
                          <div className="flex items-center justify-between p-3 border border-gray-200 rounded-lg">
                            <span className="text-sm font-medium">1 Hour</span>
                            <span className="font-bold" style={{ color: branding.primaryColor }}>
                              ₱10.00
                            </span>
                          </div>
                        </div>
                      </div>

                      <button
                        type="button"
                        className="w-full py-3 rounded-lg font-semibold text-white transition-colors"
                        style={{
                          backgroundColor: branding.primaryColor,
                          opacity: 0.9
                        }}
                      >
                        Insert Coin to Start
                      </button>
                    </div>

                    {/* Footer */}
                    <div className="px-6 pb-6">
                      {(branding.contactEmail || branding.contactPhone) && (
                        <div className="bg-white rounded-lg p-3 mb-3 text-xs text-gray-600">
                          {branding.contactEmail && (
                            <div className="flex items-center gap-2 mb-1">
                              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                                <path d="M2.003 5.884L10 9.882l7.997-3.998A2 2 0 0016 4H4a2 2 0 00-1.997 1.884z" />
                                <path d="M18 8.118l-8 4-8-4V14a2 2 0 002 2h12a2 2 0 002-2V8.118z" />
                              </svg>
                              <span>{branding.contactEmail}</span>
                            </div>
                          )}
                          {branding.contactPhone && (
                            <div className="flex items-center gap-2">
                              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                                <path d="M2 3a1 1 0 011-1h2.153a1 1 0 01.986.836l.74 4.435a1 1 0 01-.54 1.06l-1.548.773a11.037 11.037 0 006.105 6.105l.774-1.548a1 1 0 011.059-.54l4.435.74a1 1 0 01.836.986V17a1 1 0 01-1 1h-2C7.82 18 2 12.18 2 5V3z" />
                              </svg>
                              <span>{branding.contactPhone}</span>
                            </div>
                          )}
                        </div>
                      )}

                      <p className="text-xs text-center text-gray-500">
                        {branding.footerText || '© 2025 All rights reserved.'}
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default BrandingPage;
