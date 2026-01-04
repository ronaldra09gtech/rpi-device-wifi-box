import axios from 'axios';

// Use local backend API
const API_BASE_URL = import.meta.env.VITE_LOCAL_API_URL || 'http://10.0.0.1:3000/api/v1';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json'
  }
});

// Rate Plans API
export const getRatePlans = async () => {
  try {
    const response = await apiClient.get('/rate-plans');
    return response.data.rate_plans || [];
  } catch (error) {
    console.error('Error fetching rate plans:', error);
    throw error;
  }
};

// Sessions API
export const createSession = async (ratePlanId) => {
  try {
    const response = await apiClient.post('/sessions', {
      rate_plan_id: ratePlanId
      // Backend will auto-detect device_mac and device_ip from request
    });
    return response.data;
  } catch (error) {
    console.error('Error creating session:', error);
    throw error;
  }
};

export const getSessionStatus = async (sessionId) => {
  try {
    const response = await apiClient.get(`/sessions/${sessionId}`);
    return response.data;
  } catch (error) {
    console.error('Error fetching session status:', error);
    throw error;
  }
};

export const activateSession = async (sessionId) => {
  try {
    const response = await apiClient.post(`/sessions/${sessionId}/activate`);
    return response.data;
  } catch (error) {
    console.error('Error activating session:', error);
    throw error;
  }
};

export const pauseSession = async (sessionId) => {
  try {
    const response = await apiClient.post(`/sessions/${sessionId}/pause`);
    return response.data;
  } catch (error) {
    console.error('Error pausing session:', error);
    throw error;
  }
};

export const resumeSession = async (sessionId) => {
  try {
    const response = await apiClient.post(`/sessions/${sessionId}/resume`);
    return response.data;
  } catch (error) {
    console.error('Error resuming session:', error);
    throw error;
  }
};

export const terminateSession = async (sessionId) => {
  try {
    const response = await apiClient.post(`/sessions/${sessionId}/terminate`);
    return response.data;
  } catch (error) {
    console.error('Error terminating session:', error);
    throw error;
  }
};

export const deleteSession = async (sessionId) => {
  try {
    const response = await apiClient.delete(`/sessions/${sessionId}`);
    return response.data;
  } catch (error) {
    console.error('Error deleting session:', error);
    throw error;
  }
};

export const updateSessionAmount = async (sessionId, amount) => {
  try {
    const response = await apiClient.patch(`/sessions/${sessionId}/amount`, { amount });
    return response.data;
  } catch (error) {
    console.error('Error updating session amount:', error);
    throw error;
  }
};

// Payment API
export const processSessionPayment = async (sessionId, amount, paymentMethod = 'coin', coinDenominations = null) => {
  try {
    const response = await apiClient.post(`/sessions/${sessionId}/payment`, {
      amount,
      payment_method: paymentMethod,
      coin_denominations: coinDenominations
    });
    return response.data;
  } catch (error) {
    console.error('Error processing payment:', error);
    throw error;
  }
};

export const getCoinAcceptorStatus = async () => {
  try {
    const response = await apiClient.get('/coin-acceptor/status');
    return response.data;
  } catch (error) {
    console.error('Error fetching coin acceptor status:', error);
    throw error;
  }
};

export const insertMockCoin = async (amount) => {
  try {
    const response = await apiClient.post('/coin-acceptor/mock', { amount });
    return response.data;
  } catch (error) {
    console.error('Error inserting mock coin:', error);
    throw error;
  }
};

export const enableCoinAcceptor = async () => {
  try {
    const response = await apiClient.post('/coin-acceptor/enable');
    return response.data;
  } catch (error) {
    console.error('Error enabling coin acceptor:', error);
    throw error;
  }
};

export const disableCoinAcceptor = async () => {
  try {
    const response = await apiClient.post('/coin-acceptor/disable');
    return response.data;
  } catch (error) {
    console.error('Error disabling coin acceptor:', error);
    throw error;
  }
};

// Vouchers API (placeholder - implement when needed)
export const validateVoucher = async (code) => {
  console.warn('validateVoucher not yet implemented for local backend');
  return { valid: false, message: 'Not implemented' };
};

export const redeemVoucher = async (code, sessionId) => {
  console.warn('redeemVoucher not yet implemented for local backend');
  return { success: false, message: 'Not implemented' };
};

// Health Check
export const checkHealth = async () => {
  try {
    const response = await apiClient.get('/health');
    return response.data;
  } catch (error) {
    console.error('Error checking backend health:', error);
    throw error;
  }
};

export default apiClient;
