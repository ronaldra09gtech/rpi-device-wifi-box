/**
 * Offline Indicator Component
 *
 * Shows a banner when the device is offline.
 * Provides retry button and shows reconnection status.
 */

import React from 'react';
import useNetworkStatus from '../hooks/useNetworkStatus';

const OfflineIndicator = ({ children }) => {
  const {
    isOnline,
    isOffline,
    isReconnecting,
    lastOnlineAt,
    attemptReconnect,
  } = useNetworkStatus({
    onOffline: () => {
      console.warn('Network connection lost');
    },
    onOnline: () => {
      console.log('Network connection restored');
    },
  });

  const formatLastOnline = () => {
    if (!lastOnlineAt) return 'Unknown';

    const now = new Date();
    const diff = now - lastOnlineAt;
    const minutes = Math.floor(diff / 60000);

    if (minutes < 1) return 'Just now';
    if (minutes < 60) return `${minutes} minute${minutes > 1 ? 's' : ''} ago`;

    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours} hour${hours > 1 ? 's' : ''} ago`;

    const days = Math.floor(hours / 24);
    return `${days} day${days > 1 ? 's' : ''} ago`;
  };

  return (
    <>
      {/* Offline Banner */}
      {isOffline && (
        <div className="fixed top-0 left-0 right-0 z-50 bg-red-600 text-white py-3 px-4 shadow-lg">
          <div className="max-w-7xl mx-auto flex items-center justify-between">
            <div className="flex items-center space-x-3">
              {/* Offline Icon */}
              <svg
                className="w-6 h-6 animate-pulse"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M18.364 5.636a9 9 0 010 12.728m-3.536-3.536a5 5 0 010-7.072M13 12a1 1 0 11-2 0 1 1 0 012 0z"
                />
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M3 3l18 18"
                />
              </svg>

              <div>
                <p className="font-semibold">You are offline</p>
                <p className="text-sm text-red-200">
                  Last online: {formatLastOnline()}
                </p>
              </div>
            </div>

            <button
              onClick={attemptReconnect}
              disabled={isReconnecting}
              className={`
                px-4 py-2 rounded-lg font-medium transition-colors
                ${isReconnecting
                  ? 'bg-red-700 cursor-not-allowed'
                  : 'bg-white text-red-600 hover:bg-red-50'
                }
              `}
            >
              {isReconnecting ? (
                <span className="flex items-center space-x-2">
                  <svg
                    className="w-4 h-4 animate-spin"
                    fill="none"
                    viewBox="0 0 24 24"
                  >
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                    />
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                    />
                  </svg>
                  <span>Reconnecting...</span>
                </span>
              ) : (
                'Retry'
              )}
            </button>
          </div>
        </div>
      )}

      {/* Online Restored Toast */}
      {isOnline && lastOnlineAt && (
        <div
          className="fixed bottom-4 right-4 z-50 bg-green-600 text-white py-2 px-4 rounded-lg shadow-lg
                     animate-fade-in opacity-0"
          style={{
            animation: 'fadeInOut 3s ease-in-out forwards',
          }}
        >
          <div className="flex items-center space-x-2">
            <svg
              className="w-5 h-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M8.111 16.404a5.5 5.5 0 017.778 0M12 20h.01m-7.08-7.071c3.904-3.905 10.236-3.905 14.14 0M1.394 9.393c5.857-5.857 15.355-5.857 21.213 0"
              />
            </svg>
            <span>Connection restored</span>
          </div>
        </div>
      )}

      {/* Add padding when offline banner is shown */}
      <div className={isOffline ? 'pt-16' : ''}>
        {children}
      </div>

      {/* CSS Animation */}
      <style>{`
        @keyframes fadeInOut {
          0% { opacity: 0; transform: translateY(10px); }
          15% { opacity: 1; transform: translateY(0); }
          85% { opacity: 1; transform: translateY(0); }
          100% { opacity: 0; transform: translateY(-10px); }
        }
      `}</style>
    </>
  );
};

export default OfflineIndicator;
