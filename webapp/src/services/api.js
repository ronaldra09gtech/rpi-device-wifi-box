import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Rate Plans API
export const getRatePlans = async () => {
  const response = await api.get('/rates');
  return response.data;
};

// Sessions API
export const createSession = async (deviceMac, ratePlanId, deviceIp = null) => {
  const response = await api.post('/sessions', {
    device_mac: deviceMac,
    rate_plan_id: ratePlanId,
    device_ip: deviceIp,
  });
  return response.data;
};

export const getSessionStatus = async (sessionId) => {
  const response = await api.get(`/sessions/${sessionId}/status`);
  return response.data;
};

export const pauseSession = async (sessionId) => {
  const response = await api.post(`/sessions/${sessionId}/pause`);
  return response.data;
};

export const resumeSession = async (sessionId) => {
  const response = await api.post(`/sessions/${sessionId}/resume`);
  return response.data;
};

// Payment API (dev mode)
export const processSessionPayment = async (sessionId) => {
  const response = await api.post(`/payments/dev/process-session/${sessionId}`);
  return response.data;
};

export const insertMockCoin = async (value) => {
  const response = await api.post('/payments/dev/insert-coin', { value });
  return response.data;
};

export const getCoinAcceptorStatus = async () => {
  const response = await api.get('/payments/status');
  return response.data;
};

// Vouchers API
export const validateVoucher = async (code) => {
  const response = await api.get(`/vouchers/validate/${code}`);
  return response.data;
};

export const redeemVoucher = async (code, sessionId) => {
  const response = await api.post('/vouchers/redeem', { code, session_id: sessionId });
  return response.data;
};

export default api;
