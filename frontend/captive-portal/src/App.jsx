import { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import axios from 'axios';
import SessionTimer from './components/SessionTimer';
import VoucherRedeem from './components/VoucherRedeem';
import LanguageSwitcher from './components/LanguageSwitcher';
import OfflineIndicator from './components/OfflineIndicator';

function App() {
  const { t } = useTranslation();
  const [branding, setBranding] = useState(null);
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [macAddress, setMacAddress] = useState(null);

  // Get MAC address (simplified - would use actual detection)
  useEffect(() => {
    // In production, this would detect the actual MAC address
    // For now, use a placeholder
    setMacAddress('00:00:00:00:00:01');
  }, []);

  // Load branding configuration
  useEffect(() => {
    const loadBranding = async () => {
      try {
        const response = await axios.get('/api/v1/branding');
        setBranding(response.data);

        // Apply branding colors
        document.documentElement.style.setProperty('--primary-color', response.data.primary_color);
        document.documentElement.style.setProperty('--secondary-color', response.data.secondary_color);
      } catch (error) {
        console.error('Failed to load branding:', error);
      }
    };

    loadBranding();
  }, []);

  // Initialize or check session
  useEffect(() => {
    if (!macAddress) return;

    const initSession = async () => {
      try {
        // First, check if there's an active session
        const activeSessions = await axios.get('/api/v1/sessions');
        const existingSession = activeSessions.data.sessions?.find(
          s => s.device_mac === macAddress && (s.status === 'active' || s.status === 'pending')
        );

        if (existingSession) {
          setSession(existingSession);
        } else {
          // Create a new session with default rate plan (ID 1)
          const response = await axios.post('/api/v1/sessions', {
            rate_plan_id: 1 // Default rate plan
          });
          setSession(response.data.session);
        }
      } catch (error) {
        console.error('Failed to initialize session:', error);
      } finally {
        setLoading(false);
      }
    };

    initSession();
  }, [macAddress]);

  // Poll session status
  useEffect(() => {
    if (!session?.id) return;

    const checkStatus = async () => {
      try {
        const response = await axios.get(`/api/v1/sessions/${session.id}`);
        setSession(response.data.session);
      } catch (error) {
        console.error('Failed to check status:', error);
      }
    };

    const interval = setInterval(checkStatus, 5000); // Check every 5 seconds
    return () => clearInterval(interval);
  }, [session?.id]);

  const handlePause = async () => {
    if (!session?.id) return;
    try {
      const response = await axios.post(`/api/v1/sessions/${session.id}/pause`);
      setSession(response.data.session);
    } catch (error) {
      console.error('Failed to pause session:', error);
    }
  };

  const handleResume = async () => {
    if (!session?.id) return;
    try {
      const response = await axios.post(`/api/v1/sessions/${session.id}/resume`);
      setSession(response.data.session);
    } catch (error) {
      console.error('Failed to resume session:', error);
    }
  };

  const handleVoucherRedeemed = (updatedSession) => {
    setSession(updatedSession);
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-500 to-purple-600">
        <div className="text-white text-2xl">{t('status.connecting')}</div>
      </div>
    );
  }

  return (
    <OfflineIndicator>
      <div className="min-h-screen bg-gradient-to-br from-blue-500 to-purple-600 p-4">
        <div className="max-w-md mx-auto">
          {/* Header */}
          <div className="bg-white rounded-t-2xl shadow-2xl p-6 text-center">
          {branding?.logo_url && (
            <img
              src={branding.logo_url}
              alt="Logo"
              className="w-32 h-32 mx-auto mb-4 object-contain"
            />
          )}
          <h1 className="text-3xl font-bold text-gray-800 mb-2">
            {branding?.welcome_message || t('welcome')}
          </h1>
          <LanguageSwitcher />
        </div>

        {/* Main Content */}
        <div className="bg-white shadow-2xl p-6">
          {/* Price Info */}
          {branding && (
            <div className="mb-6 p-4 bg-blue-50 rounded-lg">
              <div className="flex justify-between items-center">
                <div>
                  <span className="text-lg font-semibold text-gray-700">
                    {t('price')}:
                  </span>
                  <span className="text-2xl font-bold text-primary ml-2">
                    ₱{branding.price_per_hour}
                  </span>
                  <span className="text-gray-600 ml-1">
                    / {t('perHour')}
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Session Timer */}
          {session && session.status === 'active' ? (
            <SessionTimer
              session={session}
              onPause={handlePause}
            />
          ) : session && session.status === 'paused' ? (
            <div className="text-center py-8">
              <div className="text-6xl mb-4">⏸️</div>
              <h2 className="text-2xl font-bold text-gray-700 mb-4">
                {t('status.paused')}
              </h2>
              <button
                onClick={handleResume}
                className="bg-primary hover:bg-primary-dark text-white font-bold py-3 px-8 rounded-full transition-all transform hover:scale-105"
              >
                {t('resume')}
              </button>
            </div>
          ) : (
            <div className="text-center py-8">
              <div className="text-6xl mb-4">💰</div>
              <h2 className="text-2xl font-bold text-gray-700 mb-2">
                {t('insertCoin')}
              </h2>
              <p className="text-gray-500">
                {t('noSession')}
              </p>
            </div>
          )}

          {/* Voucher Redemption */}
          <VoucherRedeem
            macAddress={macAddress}
            onRedeemed={handleVoucherRedeemed}
          />
          </div>

          {/* Footer */}
          <div className="bg-white rounded-b-2xl shadow-2xl p-4 text-center text-sm text-gray-600">
            {branding?.footer_text && (
              <p className="mb-2">{branding.footer_text}</p>
            )}
            <p>{t('footer.poweredBy')}</p>
          </div>
        </div>
      </div>
    </OfflineIndicator>
  );
}

export default App;
