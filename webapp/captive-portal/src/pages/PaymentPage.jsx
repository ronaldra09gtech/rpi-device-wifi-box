import { useState, useEffect } from 'react';
import { getRatePlans, deleteSession, updateSessionAmount, activateSession, disableCoinAcceptor, insertMockCoin } from '../services/localApi';
import coinMonitor from '../services/coinMonitor';
import { useBranding } from '../context/BrandingContext';

function PaymentPage({ sessionId, onSessionActivated, onCancel }) {
  const { branding } = useBranding();
  const [ratePlans, setRatePlans] = useState([]);
  const [amountInserted, setAmountInserted] = useState(0);
  const [countdown, setCountdown] = useState(60); // 1 minute timeout
  const [connecting, setConnecting] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    // Load rate plans
    loadRatePlans();

    // Start countdown timer (1 minute)
    const timer = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          handleTimeout();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    // Start coin monitoring
    coinMonitor.startMonitoring(handleCoinInserted);

    return () => {
      clearInterval(timer);
      coinMonitor.stopMonitoring();
    };
  }, []);

  const loadRatePlans = async () => {
    try {
      const data = await getRatePlans();
      const sorted = data.sort((a, b) => a.price - b.price);
      setRatePlans(sorted);
    } catch (error) {
      console.error('Error loading rate plans:', error);
    }
  };

  const handleTimeout = async () => {
    console.log('⏱️ Payment countdown ended!');

    if (amountInserted === 0) {
      // No coins inserted, disable coin slot and delete session
      try {
        await disableCoinAcceptor();
        console.log('🔴 Coin slot disabled due to timeout');

        // Delete the session from database
        await deleteSession(sessionId);
        console.log('🗑️ Session deleted - no payment received');
      } catch (error) {
        console.error('Error during timeout cleanup:', error);
      }

      setError('No payment received. Returning to start...');

      setTimeout(() => {
        onCancel(); // Return to landing page
      }, 2000);
    } else {
      // Coins were inserted, update session amount, activate it
      console.log('💰 Coins detected! Updating session and activating...');
      await handleConnect();
    }
  };

  const handleCoinInserted = (coinData) => {
    console.log('💰 Coin inserted:', coinData);
    const amount = coinData.amount;

    setAmountInserted(prev => {
      const newTotal = prev + amount;
      console.log(`Total inserted: ₱${newTotal}`);
      return newTotal;
    });
  };

  const calculateDuration = (amount) => {
    // Calculate duration based on rate plans
    if (ratePlans.length === 0 || amount === 0) return 0;

    // Find the best matching rate plan or calculate proportionally
    const baseRatePlan = ratePlans[0]; // Use first plan as base rate
    const pricePerMinute = baseRatePlan.price / baseRatePlan.duration_minutes;
    const durationMinutes = Math.floor(amount / pricePerMinute);

    return durationMinutes;
  };

  const formatDuration = (minutes) => {
    if (minutes < 60) return `${minutes} minutes`;
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    if (mins === 0) return `${hours} ${hours === 1 ? 'hour' : 'hours'}`;
    return `${hours} ${hours === 1 ? 'hour' : 'hours'} ${mins} minutes`;
  };

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const handleConnect = async () => {
    if (connecting || amountInserted === 0) return;

    setConnecting(true);
    setError(null);

    try {
      console.log('🔌 Activating session...');
      console.log(`💵 Amount paid: ₱${amountInserted}`);

      // Update session with the amount inserted
      const updateData = await updateSessionAmount(sessionId, amountInserted);

      if (updateData.success && updateData.session) {
        console.log('✅ Session amount updated:', updateData.session);

        // Activate the session (changes status to 'active')
        const activateData = await activateSession(sessionId);

        if (activateData.success && activateData.session) {
          console.log('✅ Session activated:', activateData.session.id);

          // Disable coin slot (GPIO2 = HIGH)
          await disableCoinAcceptor();
          console.log('🔴 Coin slot disabled');

          // Session is now active, navigate back to landing page
          // The user's device is whitelisted and has internet access
          setTimeout(() => {
            onSessionActivated(); // This should navigate to landing page or active session page
          }, 1500);
        } else {
          setError('Failed to activate session. Please try again.');
          setConnecting(false);
        }
      } else {
        setError('Failed to update session. Please try again.');
        setConnecting(false);
      }
    } catch (err) {
      setError('Connection failed. Please try again.');
      console.error('Connection error:', err);
      setConnecting(false);
    }
  };

  const handleTestCoin = async (amount) => {
    try {
      await insertMockCoin(amount);
      console.log(`🪙 Test coin inserted: ₱${amount}`);
    } catch (error) {
      console.error('Error inserting test coin:', error);
      setError('Failed to insert test coin');
    }
  };

  const duration = calculateDuration(amountInserted);
  const canConnect = amountInserted > 0 && !connecting;

  return (
    <div className="flex items-center justify-center min-h-screen px-4 bg-gradient-to-br from-blue-50 to-purple-50">
      <div className="card max-w-lg w-full text-center">
        {/* Coin Icon Animation */}
        <div className="mb-8">
          <div
            className="inline-block p-6 rounded-full"
            style={{ backgroundColor: `${branding.primaryColor}20` }}
          >
            <svg
              className={`w-20 h-20 ${connecting ? 'animate-spin' : amountInserted > 0 ? '' : 'animate-bounce'}`}
              style={{ color: branding.primaryColor }}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
          </div>
        </div>

        {/* Title */}
        <h2 className="text-3xl font-bold text-gray-800 mb-4">
          {connecting ? 'Connecting...' : amountInserted > 0 ? 'Payment Received!' : 'Insert Coins to Start'}
        </h2>

        {/* Auto-connect info */}
        {amountInserted > 0 && !connecting && countdown > 0 && (
          <p className="text-sm text-gray-600 mb-4">
            ⏰ WiFi will connect automatically when timer ends, or click below to connect now
          </p>
        )}

        {/* Payment Summary */}
        <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-xl p-6 mb-6 border-2 border-blue-200">
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div className="bg-white rounded-lg p-4 shadow-sm">
              <p className="text-xs text-gray-500 mb-1 font-semibold">Amount Inserted</p>
              <p className="text-3xl font-bold" style={{ color: branding.primaryColor }}>
                ₱{amountInserted}
              </p>
            </div>
            <div className="bg-white rounded-lg p-4 shadow-sm">
              <p className="text-xs text-gray-500 mb-1 font-semibold">Duration</p>
              <p className="text-2xl font-bold text-gray-800">
                {duration > 0 ? formatDuration(duration) : '--'}
              </p>
            </div>
          </div>

          {amountInserted === 0 && (
            <div className="bg-yellow-100 rounded-lg p-3 border border-yellow-300">
              <p className="text-sm font-semibold text-yellow-800">
                💰 Waiting for coins...
              </p>
            </div>
          )}

          {amountInserted > 0 && !connecting && (
            <div className="bg-green-100 rounded-lg p-3 border border-green-300">
              <p className="text-sm font-semibold text-green-800">
                ✓ Payment received! {countdown > 0 ? 'Connecting automatically when timer ends...' : 'Connecting now...'}
              </p>
            </div>
          )}
        </div>

        {/* Countdown Timer */}
        <div className="mb-6">
          <div className={`inline-flex items-center justify-center px-6 py-3 rounded-lg ${
            countdown <= 10 ? 'bg-red-100 text-red-800' : 'bg-yellow-50 text-yellow-800'
          }`}>
            <svg
              className="w-5 h-5 mr-2"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            <span className="font-semibold">
              Time remaining: {formatTime(countdown)}
            </span>
          </div>
          {countdown <= 10 && amountInserted === 0 && (
            <p className="text-sm text-red-600 mt-2">
              Insert coins quickly or you'll be redirected!
            </p>
          )}
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">
            {error}
          </div>
        )}

        {/* Connect Button - Optional Early Connect */}
        {amountInserted > 0 && countdown > 0 && !connecting && (
          <button
            onClick={handleConnect}
            disabled={!canConnect}
            className="w-full mb-4 py-4 text-xl font-bold text-white rounded-xl shadow-lg hover:shadow-xl transform hover:scale-105 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
            style={{ backgroundColor: branding.primaryColor }}
          >
            <div className="flex items-center justify-center">
              <svg className="w-6 h-6 mr-2" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M5.05 3.636a1 1 0 010 1.414 7 7 0 000 9.9 1 1 0 11-1.414 1.414 9 9 0 010-12.728 1 1 0 011.414 0zm9.9 0a1 1 0 011.414 0 9 9 0 010 12.728 1 1 0 11-1.414-1.414 7 7 0 000-9.9 1 1 0 010-1.414zM7.879 6.464a1 1 0 010 1.414 3 3 0 000 4.243 1 1 0 11-1.415 1.414 5 5 0 010-7.07 1 1 0 011.415 0zm4.242 0a1 1 0 011.415 0 5 5 0 010 7.072 1 1 0 01-1.415-1.415 3 3 0 000-4.242 1 1 0 010-1.415zM10 9a1 1 0 011 1v.01a1 1 0 11-2 0V10a1 1 0 011-1z" clipRule="evenodd" />
              </svg>
              CONNECT NOW (Don't Wait)
            </div>
          </button>
        )}

        {/* Connecting Status */}
        {connecting && (
          <div className="w-full mb-4 py-4 text-xl font-bold text-white rounded-xl bg-blue-500 flex items-center justify-center">
            <svg className="animate-spin -ml-1 mr-3 h-6 w-6 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            Connecting to WiFi...
          </div>
        )}

        {/* Test Coin Buttons */}
        {!connecting && countdown > 0 && (
          <div className="mb-6 bg-gray-50 rounded-lg p-4">
            <p className="text-sm text-gray-600 mb-3 font-semibold">Test Coin Insertion:</p>
            <div className="flex gap-2 justify-center flex-wrap">
              <button
                onClick={() => handleTestCoin(1)}
                className="px-4 py-2 bg-yellow-100 hover:bg-yellow-200 text-yellow-800 rounded-lg font-semibold text-sm transition-colors"
              >
                ₱1
              </button>
              <button
                onClick={() => handleTestCoin(5)}
                className="px-4 py-2 bg-yellow-200 hover:bg-yellow-300 text-yellow-900 rounded-lg font-semibold text-sm transition-colors"
              >
                ₱5
              </button>
              <button
                onClick={() => handleTestCoin(10)}
                className="px-4 py-2 bg-yellow-300 hover:bg-yellow-400 text-yellow-900 rounded-lg font-semibold text-sm transition-colors"
              >
                ₱10
              </button>
              <button
                onClick={() => handleTestCoin(20)}
                className="px-4 py-2 bg-yellow-400 hover:bg-yellow-500 text-yellow-900 rounded-lg font-semibold text-sm transition-colors"
              >
                ₱20
              </button>
            </div>
            <p className="text-xs text-gray-500 mt-2">
              Click to simulate coin insertion
            </p>
          </div>
        )}

        {/* Loading Indicator */}
        {connecting && (
          <div className="mb-6">
            <p className="text-sm text-gray-600 mt-2">
              Please wait while we connect your device...
            </p>
          </div>
        )}

        {/* Cancel Button */}
        <button
          onClick={onCancel}
          disabled={connecting}
          className="btn-secondary w-full"
        >
          Cancel
        </button>

        {/* Instructions Footer */}
        <div className="mt-8 pt-6 border-t border-gray-200">
          <h3 className="font-semibold text-gray-700 mb-3">📋 How It Works:</h3>
          <ol className="text-sm text-gray-600 text-left space-y-2">
            <li className="flex items-start">
              <span className="bg-blue-500 text-white rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0 text-xs font-bold">
                1
              </span>
              <span>Insert coins (or use test buttons above)</span>
            </li>
            <li className="flex items-start">
              <span className="bg-blue-500 text-white rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0 text-xs font-bold">
                2
              </span>
              <span>Watch your amount and duration increase</span>
            </li>
            <li className="flex items-start">
              <span className="bg-blue-500 text-white rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0 text-xs font-bold">
                3
              </span>
              <span>WiFi connects <strong>automatically</strong> when countdown ends (or click to connect early)</span>
            </li>
            <li className="flex items-start">
              <span className="bg-blue-500 text-white rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0 text-xs font-bold">
                4
              </span>
              <span>Enjoy your internet access!</span>
            </li>
          </ol>
        </div>
      </div>
    </div>
  );
}

export default PaymentPage;
