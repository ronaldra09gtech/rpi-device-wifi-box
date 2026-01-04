/**
 * Network Status Detection Hook
 *
 * Monitors navigator.onLine and shows offline UI when disconnected.
 * Simplified version for captive portal.
 */

import { useState, useEffect, useCallback } from 'react';

const useNetworkStatus = (options = {}) => {
  const { onOnline, onOffline } = options;

  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [showReconnected, setShowReconnected] = useState(false);

  // Handle online event
  const handleOnline = useCallback(() => {
    setIsOnline(true);
    setShowReconnected(true);

    // Hide reconnected message after 3 seconds
    setTimeout(() => setShowReconnected(false), 3000);

    if (onOnline) {
      onOnline();
    }
  }, [onOnline]);

  // Handle offline event
  const handleOffline = useCallback(() => {
    setIsOnline(false);
    setShowReconnected(false);

    if (onOffline) {
      onOffline();
    }
  }, [onOffline]);

  // Setup event listeners
  useEffect(() => {
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    // Initial check
    setIsOnline(navigator.onLine);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, [handleOnline, handleOffline]);

  return {
    isOnline,
    isOffline: !isOnline,
    showReconnected,
  };
};

export default useNetworkStatus;
