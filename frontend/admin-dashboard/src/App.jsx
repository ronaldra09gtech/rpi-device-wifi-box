import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Configuration from './pages/Configuration';
import Vouchers from './pages/Vouchers';
import SystemMonitor from './pages/SystemMonitor';
import OfflineIndicator from './components/OfflineIndicator';

function App() {
  return (
    <OfflineIndicator>
      <Layout>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/config" element={<Configuration />} />
          <Route path="/vouchers" element={<Vouchers />} />
          <Route path="/system" element={<SystemMonitor />} />
        </Routes>
      </Layout>
    </OfflineIndicator>
  );
}

export default App;
