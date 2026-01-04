/**
 * Offline Indicator Component for Captive Portal
 *
 * Shows a simple overlay when the device is offline.
 */

import React from 'react';
import { useTranslation } from 'react-i18next';
import useNetworkStatus from '../hooks/useNetworkStatus';

const OfflineIndicator = ({ children }) => {
  const { t } = useTranslation();
  const { isOffline, showReconnected } = useNetworkStatus();

  return (
    <>
      {/* Offline Overlay */}
      {isOffline && (
        <div className="fixed inset-0 z-50 bg-gray-900/80 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-sm w-full text-center">
            {/* Offline Icon */}
            <div className="w-20 h-20 mx-auto mb-6 bg-red-100 rounded-full flex items-center justify-center">
              <svg
                className="w-12 h-12 text-red-600"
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
            </div>

            <h2 className="text-2xl font-bold text-gray-800 mb-2">
              No Connection
            </h2>

            <p className="text-gray-600 mb-6">
              Please check your WiFi connection and try again.
            </p>

            {/* Animated dots */}
            <div className="flex justify-center space-x-2">
              <div className="w-3 h-3 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
              <div className="w-3 h-3 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
              <div className="w-3 h-3 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>

            <p className="text-sm text-gray-500 mt-4">
              Waiting for connection...
            </p>
          </div>
        </div>
      )}

      {/* Reconnected Toast */}
      {showReconnected && (
        <div
          className="fixed top-4 left-1/2 transform -translate-x-1/2 z-50
                     bg-green-500 text-white py-3 px-6 rounded-full shadow-lg
                     flex items-center space-x-2"
        >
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
              d="M5 13l4 4L19 7"
            />
          </svg>
          <span className="font-medium">Connected!</span>
        </div>
      )}

      {children}
    </>
  );
};

export default OfflineIndicator;
