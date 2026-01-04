import { useState, useEffect } from 'react';
import socketService from '../services/socket';
import { pauseSession, resumeSession, getSessionStatus } from '../services/localApi';
import { useBranding } from '../context/BrandingContext';

function ActiveSessionPage({ sessionId, onSessionExpired }) {
  const { branding } = useBranding();
  const [remainingTime, setRemainingTime] = useState(0);
  const [sessionData, setSessionData] = useState(null);
  const [dataUsed, setDataUsed] = useState(0);
  const [dataLimit, setDataLimit] = useState(null);
  const [connected, setConnected] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [pauseLoading, setPauseLoading] = useState(false);

  useEffect(() => {
    // Connect to socket and join session room
    const socket = socketService.connect();
    socketService.joinSession(sessionId);
    setConnected(true);

    // Listen for session updates
    socketService.onSessionUpdate((data) => {
      console.log('Session update:', data);
      if (data.session_id === sessionId) {
        updateSessionData(data);
      }
    });

    // Listen for session expired
    socketService.onSessionExpired((data) => {
      console.log('Session expired:', data);
      if (data.session_id === sessionId) {
        onSessionExpired();
      }
    });

    // Fetch initial session data
    fetchSessionData();

    // Poll session status every 10 seconds to keep data fresh
    const pollInterval = setInterval(() => {
      fetchSessionData();
    }, 10000);

    // Cleanup
    return () => {
      socketService.leaveSession(sessionId);
      socketService.offSessionUpdate();
      socketService.offSessionExpired();
      clearInterval(pollInterval);
    };
  }, [sessionId]);

  // Local countdown timer (only when not paused)
  useEffect(() => {
    if (remainingTime <= 0) {
      onSessionExpired();
      return;
    }

    // Don't count down if paused
    if (isPaused) {
      return;
    }

    const timer = setInterval(() => {
      setRemainingTime((prev) => {
        if (prev <= 1) {
          clearInterval(timer);
          onSessionExpired();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [remainingTime, isPaused]);

  const fetchSessionData = async () => {
    try {
      const response = await getSessionStatus(sessionId);
      if (response.success && response.session) {
        const session = response.session;

        // Update session data
        setSessionData(session);

        // Calculate and set remaining time
        if (session.remaining_seconds !== undefined) {
          setRemainingTime(session.remaining_seconds);
        } else if (session.end_time) {
          const now = Date.now();
          const endTime = new Date(session.end_time).getTime();
          const remaining = Math.max(0, Math.floor((endTime - now) / 1000));
          setRemainingTime(remaining);
        }

        // Update pause status
        setIsPaused(session.status === 'paused');
      }
    } catch (error) {
      console.error('Error fetching session data:', error);
      // Keep existing data on error
    }
  };

  const updateSessionData = (data) => {
    if (data.remaining_time_seconds !== undefined) {
      setRemainingTime(data.remaining_time_seconds);
    }
    if (data.data_used_bytes !== undefined) {
      setDataUsed(data.data_used_bytes);
    }
    setSessionData(data);
  };

  const formatTime = (seconds) => {
    if (seconds <= 0) return '00:00:00';

    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;

    if (hours > 0) {
      return `${hours}:${minutes.toString().padStart(2, '0')}:${secs
        .toString()
        .padStart(2, '0')}`;
    }
    return `${minutes}:${secs.toString().padStart(2, '0')}`;
  };

  const formatBytes = (bytes) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return `${(bytes / Math.pow(k, i)).toFixed(2)} ${sizes[i]}`;
  };

  const getTimePercentage = () => {
    if (!sessionData || !remainingTime) return 100;
    const total = sessionData.duration_seconds || 1800;
    return (remainingTime / total) * 100;
  };

  const getTimeColor = () => {
    const percentage = getTimePercentage();
    if (percentage > 50) return 'text-green-600';
    if (percentage > 20) return 'text-yellow-600';
    return 'text-red-600';
  };

  const getTimeBarColor = () => {
    const percentage = getTimePercentage();
    if (percentage > 50) return 'bg-green-500';
    if (percentage > 20) return 'bg-yellow-500';
    return 'bg-red-500';
  };

  const handlePauseResume = async () => {
    setPauseLoading(true);
    try {
      if (isPaused) {
        await resumeSession(sessionId);
        setIsPaused(false);
      } else {
        await pauseSession(sessionId);
        setIsPaused(true);
      }
    } catch (error) {
      console.error('Pause/Resume error:', error);
      alert('Failed to ' + (isPaused ? 'resume' : 'pause') + ' session. Please try again.');
    } finally {
      setPauseLoading(false);
    }
  };

  return (
    <div className="flex items-center justify-center min-h-screen px-4 py-8">
      <div className="card max-w-2xl w-full">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center bg-green-100 rounded-full p-3 mb-4">
            <svg
              className="w-12 h-12 text-green-600"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
          </div>
          <h2 className="text-3xl font-bold text-gray-800 mb-2">
            You're Connected!
          </h2>
          <p className="text-gray-600">
            Enjoy your WiFi session
          </p>
        </div>

        {/* Connection Status */}
        <div className="flex items-center justify-center mb-6">
          <div className={`flex items-center ${connected ? 'text-green-600' : 'text-gray-400'}`}>
            <div className={`w-3 h-3 rounded-full mr-2 ${connected ? 'bg-green-500 animate-pulse' : 'bg-gray-400'}`}></div>
            <span className="text-sm font-medium">
              {connected ? 'Live Connection' : 'Connecting...'}
            </span>
          </div>
        </div>

        {/* Timer - Large Display */}
        <div className="bg-gradient-to-br from-primary-50 to-primary-100 rounded-xl p-8 mb-6">
          <p className="text-center text-sm text-gray-600 mb-2">Time Remaining</p>
          <div className={`text-center text-6xl font-bold ${getTimeColor()} mb-4`}>
            {formatTime(remainingTime)}
          </div>

          {/* Progress Bar */}
          <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
            <div
              className={`h-full ${getTimeBarColor()} transition-all duration-1000 ease-linear`}
              style={{ width: `${getTimePercentage()}%` }}
            ></div>
          </div>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 gap-4 mb-6">
          {/* Data Used */}
          <div className="bg-gray-50 rounded-lg p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm text-gray-600">Data Used</span>
              <svg className="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16V4m0 0L3 8m4-4l4 4m6 0v12m0 0l4-4m-4 4l-4-4" />
              </svg>
            </div>
            <p className="text-2xl font-bold text-gray-800">
              {formatBytes(dataUsed)}
            </p>
            {dataLimit && (
              <p className="text-xs text-gray-500 mt-1">
                of {formatBytes(dataLimit * 1024 * 1024)}
              </p>
            )}
          </div>

          {/* Speed */}
          <div className="bg-gray-50 rounded-lg p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm text-gray-600">Speed</span>
              <svg className="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
              </svg>
            </div>
            <p className="text-2xl font-bold text-gray-800">
              {sessionData?.download_speed || '5'} Mbps
            </p>
            <p className="text-xs text-gray-500 mt-1">Download</p>
          </div>
        </div>

        {/* Session Info */}
        <div className="bg-gray-50 rounded-lg p-4 mb-6">
          <h3 className="font-semibold text-gray-700 mb-3 text-sm">Session Information</h3>
          <div className="space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-600">Plan:</span>
              <span className="font-medium text-gray-800">
                {sessionData?.rate_plan?.name || 'Standard Plan'}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Session ID:</span>
              <span className="font-mono text-xs text-gray-700">
                {sessionId.substring(0, 8)}...
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Status:</span>
              <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                isPaused
                  ? 'bg-yellow-100 text-yellow-800'
                  : 'bg-green-100 text-green-800'
              }`}>
                {isPaused ? 'Paused' : 'Active'}
              </span>
            </div>
          </div>
        </div>

        {/* Pause/Resume Button */}
        <div className="mb-6">
          <button
            onClick={handlePauseResume}
            disabled={pauseLoading}
            className={`w-full px-6 py-3 rounded-lg font-semibold text-white transition-colors ${
              isPaused
                ? 'bg-green-600 hover:bg-green-700'
                : 'bg-yellow-600 hover:bg-yellow-700'
            } ${pauseLoading ? 'opacity-50 cursor-not-allowed' : ''}`}
          >
            {pauseLoading ? (
              <span className="flex items-center justify-center">
                <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                Processing...
              </span>
            ) : isPaused ? (
              <span>▶ Resume Session</span>
            ) : (
              <span>⏸ Pause Session</span>
            )}
          </button>
          {isPaused && (
            <p className="text-center text-sm text-gray-600 mt-2">
              ⚠️ Session paused. Timer stopped. Network access disabled.
            </p>
          )}
        </div>

        {/* Warning */}
        {remainingTime < 300 && remainingTime > 0 && (
          <div className="bg-yellow-50 border border-yellow-200 text-yellow-800 px-4 py-3 rounded-lg mb-4">
            <div className="flex items-center">
              <svg className="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
              <span className="text-sm font-medium">
                Less than 5 minutes remaining!
              </span>
            </div>
          </div>
        )}

        {/* Footer */}
        <div className="text-center text-sm text-gray-500">
          <p>Thank you for using Piso WiFi</p>
          <p className="mt-1">Your session will end automatically when time expires</p>
        </div>
      </div>
    </div>
  );
}

export default ActiveSessionPage;
