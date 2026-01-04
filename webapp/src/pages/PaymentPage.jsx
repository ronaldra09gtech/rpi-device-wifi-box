import { useState, useEffect } from 'react';
import { processSessionPayment, validateVoucher, redeemVoucher } from '../services/api';

function PaymentPage({ sessionId, onSessionActivated, onCancel }) {
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState(null);
  const [countdown, setCountdown] = useState(300); // 5 minutes timeout
  const [showVoucherInput, setShowVoucherInput] = useState(false);
  const [voucherCode, setVoucherCode] = useState('');
  const [voucherError, setVoucherError] = useState('');
  const [validatingVoucher, setValidatingVoucher] = useState(false);

  useEffect(() => {
    // Countdown timer
    const timer = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          setError('Payment timeout. Please try again.');
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  const handleDevPayment = async () => {
    if (processing) return;

    setProcessing(true);
    setError(null);

    try {
      const data = await processSessionPayment(sessionId);

      if (data.success) {
        // Payment successful, activate session
        onSessionActivated();
      } else {
        setError(data.error || 'Payment failed. Please try again.');
        setProcessing(false);
      }
    } catch (err) {
      setError('Failed to process payment. Please try again.');
      console.error('Payment error:', err);
      setProcessing(false);
    }
  };

  const handleVoucherRedeem = async (e) => {
    e.preventDefault();
    if (!voucherCode.trim()) {
      setVoucherError('Please enter a voucher code');
      return;
    }

    try {
      setValidatingVoucher(true);
      setVoucherError('');
      setError(null);

      // Redeem voucher
      const result = await redeemVoucher(voucherCode.toUpperCase(), sessionId);

      if (result.success) {
        // Voucher redeemed successfully
        alert('Voucher redeemed successfully!');
        onSessionActivated();
      } else {
        setVoucherError(result.message || 'Failed to redeem voucher');
      }
    } catch (err) {
      setVoucherError(err.response?.data?.message || 'Invalid voucher code');
    } finally {
      setValidatingVoucher(false);
    }
  };

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="flex items-center justify-center min-h-screen px-4">
      <div className="card max-w-lg w-full text-center">
        {/* Coin Icon Animation */}
        <div className="mb-8">
          <div className="inline-block p-6 bg-primary-100 rounded-full">
            <svg
              className="w-20 h-20 text-primary-600 animate-bounce"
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
          Insert Coins
        </h2>

        {/* Instructions */}
        <p className="text-gray-600 mb-6 text-lg">
          Please insert coins into the coin acceptor to activate your WiFi session
        </p>

        {/* Session ID */}
        <div className="bg-gray-50 rounded-lg p-4 mb-6">
          <p className="text-sm text-gray-500 mb-1">Session ID</p>
          <p className="text-xs font-mono text-gray-700 break-all">{sessionId}</p>
        </div>

        {/* Countdown Timer */}
        <div className="mb-6">
          <div className="inline-flex items-center justify-center bg-yellow-50 text-yellow-800 px-6 py-3 rounded-lg">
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
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg mb-6">
            {error}
          </div>
        )}

        {/* Voucher Code Section */}
        <div className="mb-6">
          <button
            onClick={() => setShowVoucherInput(!showVoucherInput)}
            className="text-primary-600 hover:text-primary-700 text-sm font-medium mb-3"
          >
            {showVoucherInput ? '✕ Cancel Voucher' : '🎟️ Have a voucher code?'}
          </button>

          {showVoucherInput && (
            <form onSubmit={handleVoucherRedeem} className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Enter Voucher Code
              </label>
              <div className="flex gap-2 mb-2">
                <input
                  type="text"
                  value={voucherCode}
                  onChange={(e) => setVoucherCode(e.target.value.toUpperCase())}
                  placeholder="ABCD1234"
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent uppercase font-mono"
                  disabled={validatingVoucher || processing}
                  maxLength={20}
                />
                <button
                  type="submit"
                  disabled={validatingVoucher || processing || !voucherCode.trim()}
                  className="btn-primary px-6"
                >
                  {validatingVoucher ? 'Validating...' : 'Redeem'}
                </button>
              </div>
              {voucherError && (
                <p className="text-sm text-red-600">{voucherError}</p>
              )}
              <p className="text-xs text-gray-600 mt-2">
                Vouchers can provide time credits or discounts
              </p>
            </form>
          )}
        </div>

        {/* Development Mode Button */}
        {import.meta.env.DEV && (
          <div className="mb-6">
            <button
              onClick={handleDevPayment}
              disabled={processing || countdown === 0}
              className="btn-primary w-full"
            >
              {processing ? 'Processing...' : '🔧 Dev: Auto-Pay & Activate'}
            </button>
            <p className="text-xs text-gray-500 mt-2">
              Development mode - Simulates coin insertion
            </p>
          </div>
        )}

        {/* Loading Indicator */}
        {processing && (
          <div className="mb-6">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto"></div>
            <p className="text-sm text-gray-600 mt-2">Processing payment...</p>
          </div>
        )}

        {/* Cancel Button */}
        <button
          onClick={onCancel}
          disabled={processing}
          className="btn-secondary w-full"
        >
          Cancel
        </button>

        {/* Instructions Footer */}
        <div className="mt-8 pt-6 border-t border-gray-200">
          <h3 className="font-semibold text-gray-700 mb-3">How to pay:</h3>
          <ol className="text-sm text-gray-600 text-left space-y-2">
            <li className="flex items-start">
              <span className="bg-primary-600 text-white rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0 text-xs">
                1
              </span>
              <span>Insert coins into the coin acceptor slot</span>
            </li>
            <li className="flex items-start">
              <span className="bg-primary-600 text-white rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0 text-xs">
                2
              </span>
              <span>Wait for coin acceptance confirmation</span>
            </li>
            <li className="flex items-start">
              <span className="bg-primary-600 text-white rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0 text-xs">
                3
              </span>
              <span>Your session will activate automatically</span>
            </li>
          </ol>
        </div>
      </div>
    </div>
  );
}

export default PaymentPage;
