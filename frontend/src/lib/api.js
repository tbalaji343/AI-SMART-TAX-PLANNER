const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');
const TOKEN_KEY = 'smarttax_access_token';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || '';
}

export function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request(path, { method = 'GET', body, auth = true } = {}) {
  const headers = {};
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }
  if (auth) {
    const token = getToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (response.status === 401 && auth) {
    window.dispatchEvent(new CustomEvent('smarttax:unauthorized'));
  }

  const contentType = response.headers.get('content-type') || '';
  const data = contentType.includes('application/json') ? await response.json() : await response.text();

  if (!response.ok) {
    let msg = 'Request failed. Please try again.';
    if (data && typeof data === 'object') {
      if (typeof data.detail === 'string') {
        msg = data.detail;
      } else if (Array.isArray(data.detail) && data.detail[0]?.msg) {
        msg = data.detail[0].msg;
      }
    }
    const err = new Error(msg);
    err.status = response.status;
    throw err;
  }

  return data;
}

export const api = {
  // Public
  health: () => request('/api/health', { auth: false }),
  getRules: () => request('/api/tax/rules', { auth: false }),
  calculatePublic: (payload) =>
    request('/api/tax/calculate-public', { method: 'POST', body: payload, auth: false }),

  // Auth
  register: (payload) => request('/api/auth/register', { method: 'POST', body: payload, auth: false }),
  login: (payload) => request('/api/auth/login', { method: 'POST', body: payload, auth: false }),
  me: () => request('/api/auth/me'),

  // Profile
  getProfile: () => request('/api/profile'),
  updateProfile: (payload) => request('/api/profile', { method: 'PUT', body: payload }),

  // Tax data & calculator
  getTaxData: (fy) => request(`/api/tax/data${fy ? `?financial_year=${encodeURIComponent(fy)}` : ''}`),
  saveTaxData: (payload) => request('/api/tax/data', { method: 'PUT', body: payload }),
  calculate: (payload) => request('/api/tax/calculate', { method: 'POST', body: payload }),
  listCalculations: () => request('/api/tax/calculations'),
  deleteCalculation: (id) => request(`/api/tax/calculations/${id}`, { method: 'DELETE' }),

  // Dashboard & Optimization
  getDashboard: (fy) => request(`/api/dashboard${fy ? `?financial_year=${encodeURIComponent(fy)}` : ''}`),
  getOptimization: (fy) =>
    request(`/api/optimization${fy ? `?financial_year=${encodeURIComponent(fy)}` : ''}`),

  // Reports
  listReports: () => request('/api/reports'),
  generateReport: (payload) => request('/api/reports/generate', { method: 'POST', body: payload }),
  deleteReport: (id) => request(`/api/reports/${id}`, { method: 'DELETE' }),
  downloadReportBlob: async (id) => {
    const token = getToken();
    const res = await fetch(`${API_BASE}/api/reports/${id}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error('Unable to download PDF report.');
    return res.blob();
  },

  // AI Assistant
  assistantStatus: () => request('/api/assistant/status'),
  chatHistory: () => request('/api/assistant/history'),
  sendChat: (payload) => request('/api/assistant/chat', { method: 'POST', body: payload }),
  clearChat: () => request('/api/assistant/history', { method: 'DELETE' }),
};
