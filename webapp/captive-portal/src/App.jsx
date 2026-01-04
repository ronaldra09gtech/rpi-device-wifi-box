import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import { BrandingProvider, useBranding } from './context/BrandingContext';
import LandingPage from './pages/LandingPage';
import PaymentPage from './pages/PaymentPage';
import ActiveSessionPage from './pages/ActiveSessionPage';
import ExpiredPage from './pages/ExpiredPage';

function AppContent() {
  const { branding } = useBranding();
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

  const handleSessionCreated = (data) => {
    // Support both string (legacy) and object (new) format
    if (typeof data === 'string') {
      setSessionId(data);
      setSessionStatus('pending');
    } else if (data && data.sessionId) {
      setSessionId(data.sessionId);
      setSessionStatus('pending');
    }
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
      <div
        className="min-h-screen"
        style={{
          background: `linear-gradient(135deg, ${branding.primaryColor}15 0%, ${branding.secondaryColor}15 100%)`
        }}
      >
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

function App() {
  return (
    <BrandingProvider>
      <AppContent />
    </BrandingProvider>
  );
}

export default App;
