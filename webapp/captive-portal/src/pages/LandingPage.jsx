import { useState, useEffect } from 'react';
import { getRatePlans, enableCoinAcceptor, createSession } from '../services/localApi';
import { useBranding } from '../context/BrandingContext';

function LandingPage({ onSessionCreated }) {
  const { branding, loading: brandingLoading } = useBranding();
  const [ratePlans, setRatePlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [starting, setStarting] = useState(false);

  useEffect(() => {
    loadRatePlans();
  }, []);

  const loadRatePlans = async () => {
    try {
      setLoading(true);
      const data = await getRatePlans();
      const sorted = data.sort((a, b) => a.price - b.price);
      setRatePlans(sorted);
    } catch (err) {
      setError('Failed to connect to server');
      console.error('Error loading rate plans:', err);
    } finally {
      setLoading(false);
    }
  };

  const formatDuration = (minutes) => {
    if (minutes < 60) return `${minutes} minutes`;
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    if (mins === 0) return `${hours} ${hours === 1 ? 'hour' : 'hours'}`;
    return `${hours} ${hours === 1 ? 'hour' : 'hours'} ${mins} minutes`;
  };

  const handleStartSession = async () => {
    if (starting || ratePlans.length === 0) return;

    setStarting(true);
    setError(null);

    try {
      console.log('🎰 START button clicked - Creating session with status pending...');

      // Use first rate plan as default (will be recalculated based on coins inserted)
      const ratePlan = ratePlans[0];

      // Create session - backend will auto-detect MAC and IP
      const sessionData = await createSession(ratePlan.id);

      if (sessionData.success && sessionData.session) {
        console.log('✅ Session created with ID:', sessionData.session.id);

        // Enable coin acceptor (GPIO2 = LOW)
        await enableCoinAcceptor();
        console.log('✅ Coin slot enabled successfully');

        // Navigate to payment page with session ID
        onSessionCreated({
          sessionId: sessionData.session.id,
          status: 'waiting_for_payment'
        });
      } else {
        setError('Failed to create session. Please try again.');
        setStarting(false);
      }
    } catch (err) {
      setError('Failed to start session. Please try again.');
      console.error('Error starting session:', err);
      setStarting(false);
    }
  };

  if (loading || brandingLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-primary-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-purple-600 text-white py-12 px-4">
        <div className="container mx-auto max-w-4xl text-center">
          {branding.logoUrl && (
            <div className="flex justify-center mb-6">
              <img
                src={branding.logoUrl}
                alt={branding.businessName}
                className="h-24 w-24 object-contain bg-white rounded-full p-2"
                onError={(e) => {
                  e.target.style.display = 'none';
                }}
              />
            </div>
          )}

          <h1 className="text-4xl md:text-5xl font-bold mb-4">
            {branding.businessName}
          </h1>
          <p className="text-xl md:text-2xl opacity-90">
            {branding.tagline || 'Fast & Affordable WiFi'}
          </p>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 container mx-auto px-4 py-12 max-w-5xl">
        {/* START Button - Main Call to Action */}
        <div className="text-center mb-10">
          <button
            onClick={handleStartSession}
            disabled={starting || ratePlans.length === 0}
            className="group relative inline-flex items-center justify-center px-12 py-6 text-2xl font-bold text-white transition-all duration-200 rounded-2xl shadow-2xl hover:shadow-3xl transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
            style={{
              backgroundColor: branding.primaryColor,
              minWidth: '320px'
            }}
          >
            {starting ? (
              <>
                <svg className="animate-spin -ml-1 mr-3 h-7 w-7 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                Starting...
              </>
            ) : (
              <>
                <svg className="w-8 h-8 mr-3" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M8.433 7.418c.155-.103.346-.196.567-.267v1.698a2.305 2.305 0 01-.567-.267C8.07 8.34 8 8.114 8 8c0-.114.07-.34.433-.582zM11 12.849v-1.698c.22.071.412.164.567.267.364.243.433.468.433.582 0 .114-.07.34-.433.582a2.305 2.305 0 01-.567.267z" />
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-13a1 1 0 10-2 0v.092a4.535 4.535 0 00-1.676.662C6.602 6.234 6 7.009 6 8c0 .99.602 1.765 1.324 2.246.48.32 1.054.545 1.676.662v1.941c-.391-.127-.68-.317-.843-.504a1 1 0 10-1.51 1.31c.562.649 1.413 1.076 2.353 1.253V15a1 1 0 102 0v-.092a4.535 4.535 0 001.676-.662C13.398 13.766 14 12.991 14 12c0-.99-.602-1.765-1.324-2.246A4.535 4.535 0 0011 9.092V7.151c.391.127.68.317.843.504a1 1 0 101.511-1.31c-.563-.649-1.413-1.076-2.354-1.253V5z" clipRule="evenodd" />
                </svg>
                START - Insert Coins
                <svg className="w-6 h-6 ml-3 transform group-hover:translate-x-1 transition-transform" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M10.293 3.293a1 1 0 011.414 0l6 6a1 1 0 010 1.414l-6 6a1 1 0 01-1.414-1.414L14.586 11H3a1 1 0 110-2h11.586l-4.293-4.293a1 1 0 010-1.414z" clipRule="evenodd" />
                </svg>
              </>
            )}
          </button>
          <p className="mt-4 text-gray-600 text-lg font-semibold">
            👆 Click to start your WiFi session
          </p>
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6 max-w-2xl mx-auto">
            {error}
          </div>
        )}

        {/* Instructions */}
        <div className="bg-blue-50 border-l-4 border-blue-500 p-6 mb-8 rounded-r-lg">
          <h2 className="text-2xl font-bold text-gray-800 mb-3">
            📶 How to Get WiFi Access
          </h2>
          <ol className="space-y-2 text-gray-700">
            <li className="flex items-start">
              <span className="bg-blue-500 text-white rounded-full w-7 h-7 flex items-center justify-center mr-3 flex-shrink-0 font-bold">
                1
              </span>
              <span><strong>Click the "START" button above</strong> to register your device</span>
            </li>
            <li className="flex items-start">
              <span className="bg-blue-500 text-white rounded-full w-7 h-7 flex items-center justify-center mr-3 flex-shrink-0 font-bold">
                2
              </span>
              <span>Insert coins into the coin acceptor (any amount from the rates below)</span>
            </li>
            <li className="flex items-start">
              <span className="bg-blue-500 text-white rounded-full w-7 h-7 flex items-center justify-center mr-3 flex-shrink-0 font-bold">
                3
              </span>
              <span>System detects payment and calculates your WiFi duration</span>
            </li>
            <li className="flex items-start">
              <span className="bg-blue-500 text-white rounded-full w-7 h-7 flex items-center justify-center mr-3 flex-shrink-0 font-bold">
                4
              </span>
              <span>Internet access activates automatically on YOUR device!</span>
            </li>
          </ol>
        </div>

        {/* Rate Plans Summary */}
        <div className="mb-8">
          <h2 className="text-3xl font-bold text-gray-800 mb-6 text-center">
            💰 WiFi Rates
          </h2>

          {/* Desktop Table */}
          <div className="hidden md:block bg-white rounded-xl shadow-lg overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="bg-gradient-to-r from-blue-600 to-purple-600 text-white">
                  <th className="px-6 py-4 text-left text-lg font-semibold">Duration</th>
                  <th className="px-6 py-4 text-left text-lg font-semibold">Price</th>
                  <th className="px-6 py-4 text-left text-lg font-semibold">Description</th>
                </tr>
              </thead>
              <tbody>
                {ratePlans.map((plan, index) => (
                  <tr
                    key={plan.id}
                    className={`${
                      index % 2 === 0 ? 'bg-gray-50' : 'bg-white'
                    } hover:bg-blue-50 transition-colors`}
                  >
                    <td className="px-6 py-5 font-semibold text-gray-800 text-lg">
                      <div className="flex items-center">
                        <svg className="w-6 h-6 mr-2 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
                          <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clipRule="evenodd" />
                        </svg>
                        {formatDuration(plan.duration_minutes)}
                      </div>
                    </td>
                    <td className="px-6 py-5">
                      <div className="text-3xl font-bold" style={{ color: branding.primaryColor }}>
                        ₱{plan.price.toFixed(0)}
                      </div>
                    </td>
                    <td className="px-6 py-5 text-gray-600">
                      {plan.description || 'Internet access'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Mobile Cards */}
          <div className="md:hidden space-y-4">
            {ratePlans.map((plan) => (
              <div
                key={plan.id}
                className="bg-white rounded-xl shadow-lg p-6 border-l-4"
                style={{ borderColor: branding.primaryColor }}
              >
                <div className="flex justify-between items-start mb-3">
                  <div>
                    <div className="flex items-center text-gray-800 font-semibold text-lg mb-1">
                      <svg className="w-5 h-5 mr-2 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clipRule="evenodd" />
                      </svg>
                      {formatDuration(plan.duration_minutes)}
                    </div>
                    <p className="text-gray-600 text-sm">{plan.description}</p>
                  </div>
                  <div className="text-3xl font-bold" style={{ color: branding.primaryColor }}>
                    ₱{plan.price.toFixed(0)}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Features */}
        <div className="grid md:grid-cols-3 gap-6 mb-8">
          <div className="bg-white rounded-xl shadow-md p-6 text-center">
            <div className="bg-green-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
              <svg className="w-8 h-8 text-green-600" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M6.267 3.455a3.066 3.066 0 001.745-.723 3.066 3.066 0 013.976 0 3.066 3.066 0 001.745.723 3.066 3.066 0 012.812 2.812c.051.643.304 1.254.723 1.745a3.066 3.066 0 010 3.976 3.066 3.066 0 00-.723 1.745 3.066 3.066 0 01-2.812 2.812 3.066 3.066 0 00-1.745.723 3.066 3.066 0 01-3.976 0 3.066 3.066 0 00-1.745-.723 3.066 3.066 0 01-2.812-2.812 3.066 3.066 0 00-.723-1.745 3.066 3.066 0 010-3.976 3.066 3.066 0 00.723-1.745 3.066 3.066 0 012.812-2.812zm7.44 5.252a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
              </svg>
            </div>
            <h3 className="font-bold text-gray-800 mb-2">One Click Start</h3>
            <p className="text-gray-600 text-sm">Just click start and insert coins</p>
          </div>

          <div className="bg-white rounded-xl shadow-md p-6 text-center">
            <div className="bg-blue-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
              <svg className="w-8 h-8 text-blue-600" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M5.05 3.636a1 1 0 010 1.414 7 7 0 000 9.9 1 1 0 11-1.414 1.414 9 9 0 010-12.728 1 1 0 011.414 0zm9.9 0a1 1 0 011.414 0 9 9 0 010 12.728 1 1 0 11-1.414-1.414 7 7 0 000-9.9 1 1 0 010-1.414zM7.879 6.464a1 1 0 010 1.414 3 3 0 000 4.243 1 1 0 11-1.415 1.414 5 5 0 010-7.07 1 1 0 011.415 0zm4.242 0a1 1 0 011.415 0 5 5 0 010 7.072 1 1 0 01-1.415-1.415 3 3 0 000-4.242 1 1 0 010-1.415zM10 9a1 1 0 011 1v.01a1 1 0 11-2 0V10a1 1 0 011-1z" clipRule="evenodd" />
              </svg>
            </div>
            <h3 className="font-bold text-gray-800 mb-2">Fast Connection</h3>
            <p className="text-gray-600 text-sm">High-speed internet access</p>
          </div>

          <div className="bg-white rounded-xl shadow-md p-6 text-center">
            <div className="bg-purple-100 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
              <svg className="w-8 h-8 text-purple-600" fill="currentColor" viewBox="0 0 20 20">
                <path d="M8.433 7.418c.155-.103.346-.196.567-.267v1.698a2.305 2.305 0 01-.567-.267C8.07 8.34 8 8.114 8 8c0-.114.07-.34.433-.582zM11 12.849v-1.698c.22.071.412.164.567.267.364.243.433.468.433.582 0 .114-.07.34-.433.582a2.305 2.305 0 01-.567.267z" />
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-13a1 1 0 10-2 0v.092a4.535 4.535 0 00-1.676.662C6.602 6.234 6 7.009 6 8c0 .99.602 1.765 1.324 2.246.48.32 1.054.545 1.676.662v1.941c-.391-.127-.68-.317-.843-.504a1 1 0 10-1.51 1.31c.562.649 1.413 1.076 2.353 1.253V15a1 1 0 102 0v-.092a4.535 4.535 0 001.676-.662C13.398 13.766 14 12.991 14 12c0-.99-.602-1.765-1.324-2.246A4.535 4.535 0 0011 9.092V7.151c.391.127.68.317.843.504a1 1 0 101.511-1.31c-.563-.649-1.413-1.076-2.354-1.253V5z" clipRule="evenodd" />
              </svg>
            </div>
            <h3 className="font-bold text-gray-800 mb-2">Affordable</h3>
            <p className="text-gray-600 text-sm">Pay only for what you use</p>
          </div>
        </div>
      </div>

      {/* Footer */}
      <div className="bg-gray-800 text-white py-8 px-4">
        <div className="container mx-auto max-w-4xl text-center">
          {(branding.contactEmail || branding.contactPhone) && (
            <div className="mb-4 space-y-2">
              {branding.contactPhone && (
                <div className="flex items-center justify-center gap-2 text-sm">
                  <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                    <path d="M2 3a1 1 0 011-1h2.153a1 1 0 01.986.836l.74 4.435a1 1 0 01-.54 1.06l-1.548.773a11.037 11.037 0 006.105 6.105l.774-1.548a1 1 0 011.059-.54l4.435.74a1 1 0 01.836.986V17a1 1 0 01-1 1h-2C7.82 18 2 12.18 2 5V3z" />
                  </svg>
                  <span>{branding.contactPhone}</span>
                </div>
              )}
              {branding.contactEmail && (
                <div className="flex items-center justify-center gap-2 text-sm">
                  <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                    <path d="M2.003 5.884L10 9.882l7.997-3.998A2 2 0 0016 4H4a2 2 0 00-1.997 1.884z" />
                    <path d="M18 8.118l-8 4-8-4V14a2 2 0 002 2h12a2 2 0 002-2V8.118z" />
                  </svg>
                  <span>{branding.contactEmail}</span>
                </div>
              )}
            </div>
          )}
          <p className="text-gray-400 text-sm">
            {branding.footerText || `© ${new Date().getFullYear()} ${branding.businessName}. All rights reserved.`}
          </p>
        </div>
      </div>
    </div>
  );
}

export default LandingPage;
