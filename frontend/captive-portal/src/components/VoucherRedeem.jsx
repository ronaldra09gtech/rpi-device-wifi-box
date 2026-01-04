import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import axios from 'axios';
import { validateVoucherCode } from '../utils/validation';

function VoucherRedeem({ macAddress, onRedeemed }) {
  const { t } = useTranslation();
  const [voucherCode, setVoucherCode] = useState('');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [fieldError, setFieldError] = useState(null);

  const handleCodeChange = (e) => {
    const value = e.target.value;
    setVoucherCode(value);
    // Clear error when user starts typing
    if (fieldError) {
      setFieldError(null);
    }
  };

  const handleRedeem = async (e) => {
    e.preventDefault();

    // Validate voucher code
    const validation = validateVoucherCode(voucherCode);
    if (!validation.valid) {
      setFieldError(validation.error);
      setMessage({ type: 'error', text: validation.error });
      return;
    }

    setLoading(true);
    setMessage(null);
    setFieldError(null);

    try {
      const response = await axios.post('/api/voucher/redeem', {
        mac_address: macAddress,
        code: voucherCode.trim().toUpperCase()
      });

      setMessage({ type: 'success', text: t('messages.voucherRedeemed') });
      setVoucherCode('');
      setShowForm(false);

      // Notify parent component
      if (onRedeemed && response.data.session) {
        onRedeemed(response.data.session);
      }

      // Hide message after 5 seconds
      setTimeout(() => setMessage(null), 5000);

    } catch (error) {
      const errorMessage = error.response?.data?.error || t('messages.invalidVoucher');
      setMessage({ type: 'error', text: errorMessage });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mt-6 pt-6 border-t border-gray-200">
      {!showForm ? (
        <button
          onClick={() => setShowForm(true)}
          className="w-full bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600 text-white font-semibold py-3 px-4 rounded-lg transition-all transform hover:scale-105"
        >
          🎫 {t('redeemVoucher')}
        </button>
      ) : (
        <div>
          <form onSubmit={handleRedeem} className="space-y-4">
            <div>
              <label
                htmlFor="voucher"
                className="block text-sm font-medium text-gray-700 mb-2"
              >
                {t('voucherCode')}
              </label>
              <input
                type="text"
                id="voucher"
                value={voucherCode}
                onChange={handleCodeChange}
                placeholder="WIFI-XXXX-XXXX"
                className={`w-full px-4 py-3 border rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent uppercase ${
                  fieldError ? 'border-red-500 bg-red-50' : 'border-gray-300'
                }`}
                disabled={loading}
                maxLength={20}
                aria-invalid={fieldError ? 'true' : 'false'}
                aria-describedby={fieldError ? 'voucher-error' : undefined}
              />
              {fieldError && (
                <p id="voucher-error" className="mt-1 text-sm text-red-600">
                  {fieldError}
                </p>
              )}
            </div>

            <div className="flex gap-3">
              <button
                type="button"
                onClick={() => {
                  setShowForm(false);
                  setVoucherCode('');
                  setMessage(null);
                }}
                className="flex-1 bg-gray-300 hover:bg-gray-400 text-gray-700 font-semibold py-3 px-4 rounded-lg transition-colors"
                disabled={loading}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="flex-1 bg-purple-600 hover:bg-purple-700 text-white font-semibold py-3 px-4 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                disabled={loading}
              >
                {loading ? 'Redeeming...' : t('redeem')}
              </button>
            </div>
          </form>

          {message && (
            <div
              className={`mt-4 p-4 rounded-lg ${
                message.type === 'success'
                  ? 'bg-green-100 text-green-700 border-l-4 border-green-500'
                  : 'bg-red-100 text-red-700 border-l-4 border-red-500'
              }`}
            >
              <p className="font-semibold">{message.text}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default VoucherRedeem;
