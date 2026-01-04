import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://10.0.0.1:3000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    // Priority 1: Check for local auth token (primary for RPI local access)
    const localToken = localStorage.getItem('local_admin_token');
    if (localToken) {
      config.headers.Authorization = `Bearer ${localToken}`;
      return config;
    }

    // Priority 2: Fallback to admin_token localStorage
    const token = localStorage.getItem('admin_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Clear all auth tokens
      localStorage.removeItem('local_admin_token');
      localStorage.removeItem('local_admin_user');
      localStorage.removeItem('admin_token');
      localStorage.removeItem('admin_user');
      // Redirect to admin login page
      window.location.href = '/admin/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  // Local authentication (for RPI device)
  localLogin: (credentials) => api.post('/auth/local/login', credentials),
  localLogout: () => {
    localStorage.removeItem('local_admin_token');
    localStorage.removeItem('local_admin_user');
    return Promise.resolve({ success: true });
  },
  getLocalUser: () => api.get('/auth/local/me'),

  // Firebase authentication (for cloud dashboard)
  login: (credentials) => api.post('/admin/login', credentials),
  logout: () => api.post('/admin/logout'),
  getCurrentUser: () => api.get('/admin/me'),
};

// Dashboard API
export const dashboardAPI = {
  getStats: () => api.get('/admin/dashboard/stats'),
  getRevenueChart: (days = 7) => api.get(`/admin/dashboard/revenue-chart?days=${days}`),
  getRecentSessions: () => api.get('/admin/sessions/recent'),
};

// System API
export const systemAPI = {
  getInfo: () => api.get('/admin/system/info'),
  getConnectedUsers: () => api.get('/admin/system/connected-users'),
};

// Sessions API
export const sessionsAPI = {
  getAll: (params) => api.get('/admin/sessions', { params }),
  getById: (id) => api.get(`/admin/sessions/${id}`),
  terminate: (id) => api.post(`/admin/sessions/${id}/terminate`),
};

// Rate Plans API (matches backend /admin/rates routes)
export const ratePlansAPI = {
  getAll: () => api.get('/admin/rates'),
  getById: (id) => api.get(`/admin/rates/${id}`),
  create: (data) => api.post('/admin/rates', data),
  update: (id, data) => api.put(`/admin/rates/${id}`, data),
  delete: (id) => api.delete(`/admin/rates/${id}`),
};

// Vouchers API
export const vouchersAPI = {
  getAll: (params) => api.get('/admin/vouchers', { params }),
  getById: (id) => api.get(`/admin/vouchers/${id}`),
  generate: (data) => api.post('/admin/vouchers/generate', data),
  delete: (id) => api.delete(`/admin/vouchers/${id}`),
};

// Reports API (matches backend routes)
export const reportsAPI = {
  getRevenueReport: (params) => api.get('/admin/reports/revenue', { params }),
  getSessionReport: (params) => api.get('/admin/reports/sessions', { params }),
};

// Settings API
export const settingsAPI = {
  getSystemConfig: () => api.get('/admin/config'),
  updateSystemConfig: (data) => api.put('/admin/config', data),
};

// Branding API
export const brandingAPI = {
  get: () => api.get('/branding'),
  getBranding: () => api.get('/branding'),
  update: (data) => api.put('/admin/branding', data),
  updateBranding: (data) => api.put('/admin/branding', data),
  uploadLogo: (file) => {
    const formData = new FormData();
    formData.append('logo', file);
    return api.post('/admin/branding/logo', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },
};

// Calibration API
export const calibrationAPI = {
  getStatus: () => api.get('/admin/calibration/status'),
  startCalibration: () => api.post('/admin/calibration/start'),
  stopCalibration: () => api.post('/admin/calibration/stop'),
  savePulseValue: (data) => api.post('/admin/calibration/save', data),
  testCoin: () => api.post('/admin/calibration/test'),
};

export default api;
