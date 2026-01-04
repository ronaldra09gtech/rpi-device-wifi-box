import { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { CircularProgressbar, buildStyles } from 'react-circular-progressbar';
import 'react-circular-progressbar/dist/styles.css';

function SessionTimer({ session, onPause }) {
  const { t } = useTranslation();
  const [timeRemaining, setTimeRemaining] = useState(session.remaining_seconds || 0);
  const [showWarning, setShowWarning] = useState(false);

  useEffect(() => {
    setTimeRemaining(session.remaining_seconds || 0);
  }, [session.remaining_seconds]);

  useEffect(() => {
    if (session.status !== 'active') return;

    const interval = setInterval(() => {
      setTimeRemaining((prev) => {
        const newTime = Math.max(0, prev - 1);

        // Show warning at 5 minutes
        if (newTime === 300 && !showWarning) {
          setShowWarning(true);
          setTimeout(() => setShowWarning(false), 5000);
        }

        return newTime;
      });
    }, 1000);

    return () => clearInterval(interval);
  }, [session.status, showWarning]);

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return {
      minutes: mins,
      seconds: secs,
      display: `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
    };
  };

  const time = formatTime(timeRemaining);
  const totalSeconds = session.total_duration_minutes * 60;
  const percentage = totalSeconds > 0 ? (timeRemaining / totalSeconds) * 100 : 0;

  // Determine color based on time remaining
  const getColor = () => {
    if (timeRemaining < 300) return '#ef4444'; // Red for < 5 min
    if (timeRemaining < 600) return '#f59e0b'; // Orange for < 10 min
    return '#10b981'; // Green
  };

  return (
    <div className="py-6">
      {/* Warning Message */}
      {showWarning && (
        <div className="mb-4 p-4 bg-yellow-100 border-l-4 border-yellow-500 text-yellow-700 animate-pulse">
          <p className="font-semibold">
            {t('messages.sessionExpiring', { minutes: 5 })}
          </p>
        </div>
      )}

      {/* Status Badge */}
      <div className="text-center mb-4">
        <span className="inline-flex items-center px-4 py-2 rounded-full text-sm font-medium bg-green-100 text-green-800">
          <span className="w-2 h-2 mr-2 bg-green-500 rounded-full animate-pulse"></span>
          {t('sessionActive')}
        </span>
      </div>

      {/* Circular Timer */}
      <div className="flex justify-center mb-6">
        <div style={{ width: 220, height: 220 }}>
          <CircularProgressbar
            value={percentage}
            text={time.display}
            styles={buildStyles({
              textSize: '20px',
              pathColor: getColor(),
              textColor: '#1f2937',
              trailColor: '#e5e7eb',
              pathTransitionDuration: 0.5,
            })}
          />
        </div>
      </div>

      {/* Time Display */}
      <div className="text-center mb-6">
        <p className="text-sm text-gray-600 mb-1">{t('timeRemaining')}</p>
        <div className="flex justify-center gap-4">
          <div className="bg-gray-100 rounded-lg px-4 py-2">
            <div className="text-3xl font-bold text-gray-800">{time.minutes}</div>
            <div className="text-xs text-gray-600">{t('minutes')}</div>
          </div>
          <div className="text-3xl font-bold text-gray-400">:</div>
          <div className="bg-gray-100 rounded-lg px-4 py-2">
            <div className="text-3xl font-bold text-gray-800">{time.seconds}</div>
            <div className="text-xs text-gray-600">{t('seconds')}</div>
          </div>
        </div>
      </div>

      {/* Session Info */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="bg-blue-50 rounded-lg p-3 text-center">
          <div className="text-sm text-gray-600">{t('price')}</div>
          <div className="text-xl font-bold text-primary">
            ₱{session.total_paid || 0}
          </div>
        </div>
        <div className="bg-purple-50 rounded-lg p-3 text-center">
          <div className="text-sm text-gray-600">Total Time</div>
          <div className="text-xl font-bold text-purple-600">
            {session.total_duration_minutes || 0} min
          </div>
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex gap-3">
        <button
          onClick={onPause}
          className="flex-1 bg-yellow-500 hover:bg-yellow-600 text-white font-semibold py-3 px-4 rounded-lg transition-colors"
        >
          ⏸️ {t('pause')}
        </button>
        <button
          className="flex-1 bg-primary hover:bg-primary-dark text-white font-semibold py-3 px-4 rounded-lg transition-colors"
        >
          ➕ {t('addMoreTime')}
        </button>
      </div>

      {/* Expired Message */}
      {timeRemaining === 0 && (
        <div className="mt-4 p-4 bg-red-100 border-l-4 border-red-500 text-red-700">
          <p className="font-semibold">
            {t('messages.sessionExpired')}
          </p>
        </div>
      )}
    </div>
  );
}

export default SessionTimer;
