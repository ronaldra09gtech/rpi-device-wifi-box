import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import LandingPage from './pages/LandingPage';
import PaymentPage from './pages/PaymentPage';
import ActiveSessionPage from './pages/ActiveSessionPage';
import ExpiredPage from './pages/ExpiredPage';

function App() {
  const [sessionId, setSessionId] = useState(() => {
    return localStorage.getItem('sessionId') || null;
  });

  const [sessionStatus, setSessionStatus] = useState(() => {
    return localStorage.getItem('sessionStatus') || 'none';
  });

  useEffect(() => {
    if (sessionId) {
      localStorage.setItem('sessionId', sessionId);
    } else {
      localStorage.removeItem('sessionId');
    }
  }, [sessionId]);

  useEffect(() => {
    localStorage.setItem('sessionStatus', sessionStatus);
  }, [sessionStatus]);

  const handleSessionCreated = (id) => {
    setSessionId(id);
    setSessionStatus('pending');
  };

  const handleSessionActivated = () => {
    setSessionStatus('active');
  };

  const handleSessionExpired = () => {
    setSessionStatus('expired');
  };

  const handleReset = () => {
    setSessionId(null);
    setSessionStatus('none');
    localStorage.clear();
  };

  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gradient-to-br from-primary-50 to-primary-100">
        <Routes>
          <Route
            path="/"
            element={
              sessionStatus === 'none' ? (
                <LandingPage onSessionCreated={handleSessionCreated} />
              ) : sessionStatus === 'pending' ? (
                <Navigate to="/payment" replace />
              ) : sessionStatus === 'active' ? (
                <Navigate to="/session" replace />
              ) : (
                <Navigate to="/expired" replace />
              )
            }
          />
          <Route
            path="/payment"
            element={
              sessionId && sessionStatus === 'pending' ? (
                <PaymentPage
                  sessionId={sessionId}
                  onSessionActivated={handleSessionActivated}
                  onCancel={handleReset}
                />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />
          <Route
            path="/session"
            element={
              sessionId && sessionStatus === 'active' ? (
                <ActiveSessionPage
                  sessionId={sessionId}
                  onSessionExpired={handleSessionExpired}
                />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />
          <Route
            path="/expired"
            element={
              sessionStatus === 'expired' ? (
                <ExpiredPage onReset={handleReset} />
              ) : (
                <Navigate to="/" replace />
              )
            }
          />
        </Routes>
      </div>
    </BrowserRouter>
  );
}

export default App;
