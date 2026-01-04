import { useState, useEffect } from 'react';
import { getRatePlans, createSession } from '../services/api';

function LandingPage({ onSessionCreated }) {
  const [ratePlans, setRatePlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [creating, setCreating] = useState(false);
  const [selectedPlan, setSelectedPlan] = useState(null);

  useEffect(() => {
    loadRatePlans();
  }, []);

  const loadRatePlans = async () => {
    try {
      setLoading(true);
      const data = await getRatePlans();
      if (data.success) {
        // Sort by sort_order
        const sorted = data.rate_plans.sort((a, b) => a.sort_order - b.sort_order);
        setRatePlans(sorted);
      } else {
        setError('Failed to load rate plans');
      }
    } catch (err) {
      setError('Failed to connect to server');
      console.error('Error loading rate plans:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSelectPlan = async (plan) => {
    if (creating) return;

    setSelectedPlan(plan);
    setCreating(true);
    setError(null);

    try {
      // Get device MAC address (in real scenario, this would come from network)
      const deviceMac = generateMockMac();
      const deviceIp = '192.168.1.' + Math.floor(Math.random() * 200 + 10);

      const data = await createSession(deviceMac, plan.id, deviceIp);

      if (data.success) {
        onSessionCreated(data.session.id);
      } else {
        setError(data.error || 'Failed to create session');
        setCreating(false);
        setSelectedPlan(null);
      }
    } catch (err) {
      setError('Failed to create session. Please try again.');
      console.error('Error creating session:', err);
      setCreating(false);
      setSelectedPlan(null);
    }
  };

  const generateMockMac = () => {
    const hex = '0123456789ABCDEF';
    let mac = '';
    for (let i = 0; i < 6; i++) {
      if (i > 0) mac += ':';
      mac += hex[Math.floor(Math.random() * 16)];
      mac += hex[Math.floor(Math.random() * 16)];
    }
    return mac;
  };

  const formatDuration = (minutes) => {
    if (minutes < 60) return `${minutes}min`;
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    if (mins === 0) return `${hours}hr`;
    return `${hours}hr ${mins}min`;
  };

  const formatDataLimit = (mb) => {
    if (!mb) return 'Unlimited';
    if (mb < 1024) return `${mb}MB`;
    return `${(mb / 1024).toFixed(1)}GB`;
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-primary-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading rate plans...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-6xl">
      {/* Header */}
      <div className="text-center mb-12">
        <h1 className="text-4xl md:text-5xl font-bold text-primary-700 mb-4">
          Welcome to Piso WiFi
        </h1>
        <p className="text-xl text-gray-600">
          Select a plan to get connected
        </p>
      </div>

      {/* Error Message */}
      {error && (
        <div className="max-w-2xl mx-auto mb-6 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg">
          {error}
        </div>
      )}

      {/* Rate Plans Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {ratePlans.map((plan) => (
          <div
            key={plan.id}
            className={`rate-card ${plan.is_featured ? 'rate-card-featured' : ''} ${
              selectedPlan?.id === plan.id ? 'opacity-75' : ''
            }`}
            onClick={() => !creating && handleSelectPlan(plan)}
          >
            {/* Featured Badge */}
            {plan.is_featured && (
              <div className="absolute top-0 right-0 bg-primary-600 text-white text-xs font-bold px-3 py-1 rounded-bl-lg rounded-tr-lg">
                POPULAR
              </div>
            )}

            {/* Plan Name */}
            <h3 className="text-2xl font-bold text-gray-800 mb-2">
              {plan.name}
            </h3>

            {/* Description */}
            <p className="text-gray-600 text-sm mb-4 min-h-[40px]">
              {plan.description}
            </p>

            {/* Price */}
            <div className="text-center mb-6">
              <div className="text-4xl font-bold text-primary-600">
                ₱{plan.price.toFixed(0)}
              </div>
              <div className="text-gray-500 text-sm">
                {formatDuration(plan.duration_minutes)}
              </div>
            </div>

            {/* Features */}
            <div className="space-y-3 mb-6">
              <div className="flex items-center text-gray-700">
                <svg className="w-5 h-5 mr-2 text-green-500" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                </svg>
                <span className="text-sm">
                  {formatDuration(plan.duration_minutes)} of WiFi
                </span>
              </div>

              <div className="flex items-center text-gray-700">
                <svg className="w-5 h-5 mr-2 text-green-500" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                </svg>
                <span className="text-sm">
                  {formatDataLimit(plan.data_limit_mb)} data
                </span>
              </div>

              <div className="flex items-center text-gray-700">
                <svg className="w-5 h-5 mr-2 text-green-500" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                </svg>
                <span className="text-sm">
                  Up to {plan.download_speed_mbps}Mbps
                </span>
              </div>
            </div>

            {/* Select Button */}
            <button
              disabled={creating}
              className={`w-full py-3 rounded-lg font-semibold transition-colors ${
                selectedPlan?.id === plan.id
                  ? 'bg-gray-400 text-white cursor-not-allowed'
                  : 'bg-primary-600 text-white hover:bg-primary-700'
              }`}
            >
              {selectedPlan?.id === plan.id ? 'Creating...' : 'Select Plan'}
            </button>
          </div>
        ))}
      </div>

      {/* Footer */}
      <div className="text-center mt-12 text-gray-600 text-sm">
        <p>Fast, reliable, and affordable WiFi</p>
        <p className="mt-2">Insert coins to get started</p>
      </div>
    </div>
  );
}

export default LandingPage;
