/**
 * Network Status Detection Hook
 *
 * Monitors navigator.onLine and shows offline UI when disconnected.
 * Provides real-time network status with automatic reconnection detection.
 */

import { useState, useEffect, useCallback } from 'react';

const useNetworkStatus = (options = {}) => {
  const {
    onOnline,
    onOffline,
    pollingInterval = 30000, // Check every 30 seconds
    pingUrl = null, // Optional URL to ping for connectivity check
  } = options;

  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [isReconnecting, setIsReconnecting] = useState(false);
  const [lastOnlineAt, setLastOnlineAt] = useState(
    navigator.onLine ? new Date() : null
  );
  const [connectionQuality, setConnectionQuality] = useState('unknown');

  // Handle online event
  const handleOnline = useCallback(() => {
    setIsOnline(true);
    setIsReconnecting(false);
    setLastOnlineAt(new Date());

    if (onOnline) {
      onOnline();
    }
  }, [onOnline]);

  // Handle offline event
  const handleOffline = useCallback(() => {
    setIsOnline(false);
    setIsReconnecting(false);

    if (onOffline) {
      onOffline();
    }
  }, [onOffline]);

  // Check actual connectivity by pinging a URL
  const checkConnectivity = useCallback(async () => {
    if (!pingUrl) return navigator.onLine;

    try {
      const startTime = Date.now();
      const response = await fetch(pingUrl, {
        method: 'HEAD',
        cache: 'no-cache',
        mode: 'no-cors',
      });

      const latency = Date.now() - startTime;

      // Determine connection quality based on latency
      if (latency < 100) {
        setConnectionQuality('excellent');
      } else if (latency < 300) {
        setConnectionQuality('good');
      } else if (latency < 1000) {
        setConnectionQuality('fair');
      } else {
        setConnectionQuality('poor');
      }

      return true;
    } catch {
      setConnectionQuality('offline');
      return false;
    }
  }, [pingUrl]);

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

  // Polling for connectivity check
  useEffect(() => {
    if (!pingUrl) return;

    const interval = setInterval(async () => {
      const connected = await checkConnectivity();
      if (connected !== isOnline) {
        if (connected) {
          handleOnline();
        } else {
          handleOffline();
        }
      }
    }, pollingInterval);

    return () => clearInterval(interval);
  }, [pingUrl, pollingInterval, isOnline, checkConnectivity, handleOnline, handleOffline]);

  // Reconnection attempt
  const attemptReconnect = useCallback(async () => {
    if (isOnline) return true;

    setIsReconnecting(true);

    try {
      const connected = await checkConnectivity();
      if (connected) {
        handleOnline();
        return true;
      }
      return false;
    } finally {
      setIsReconnecting(false);
    }
  }, [isOnline, checkConnectivity, handleOnline]);

  return {
    isOnline,
    isOffline: !isOnline,
    isReconnecting,
    lastOnlineAt,
    connectionQuality,
    attemptReconnect,
    checkConnectivity,
  };
};

export default useNetworkStatus;
