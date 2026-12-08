/**
 * Centralized API Service for Clinical Documentation & Medical Coding Assistant
 * Communicates with Flask backend via /api reverse proxy.
 */

const API_BASE = import.meta.env.VITE_API_URL || '/api';

function getAuthHeaders() {
  const token = localStorage.getItem('clinical_auth_token');
  const headers = {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

async function handleResponse(response) {
  if (response.status === 401) {
    // If unauthorized, clear invalid token
    if (window.location.pathname !== '/login') {
      localStorage.removeItem('clinical_auth_token');
      localStorage.removeItem('clinical_auth_user');
      window.location.href = '/login';
    }
  }

  const contentType = response.headers.get('content-type');
  const isJson = contentType && contentType.includes('application/json');
  const data = isJson ? await response.json() : await response.text();

  if (!response.ok) {
    const errorMsg = (data && data.error) || data.message || `API error ${response.status}: ${response.statusText}`;
    throw new Error(errorMsg);
  }

  return data;
}

export const api = {
  // System Health
  checkHealth: async () => {
    const res = await fetch(`${API_BASE}/health`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  // Authentication
  login: async (email, password) => {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    return handleResponse(res);
  },

  register: async (payload) => {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return handleResponse(res);
  },

  reviewRegistration: async (userId, action, role = 'clinician') => {
    const res = await fetch(`${API_BASE}/users/${userId}/registration`, {
      method: 'PATCH',
      headers: getAuthHeaders(),
      body: JSON.stringify({ action, role }),
    });
    return handleResponse(res);
  },

  changePassword: async (currentPassword, newPassword) => {
    const res = await fetch(`${API_BASE}/auth/password`, {
      method: 'PUT',
      headers: getAuthHeaders(),
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    });
    return handleResponse(res);
  },

  logout: async () => {
    try {
      await fetch(`${API_BASE}/auth/logout`, {
        method: 'POST',
        headers: getAuthHeaders(),
      });
    } finally {
      localStorage.removeItem('clinical_auth_token');
      localStorage.removeItem('clinical_auth_user');
    }
  },

  getMe: async () => {
    const res = await fetch(`${API_BASE}/auth/me`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  // Patients
  getPatients: async (search = '') => {
    const query = search ? `?search=${encodeURIComponent(search)}` : '';
    const res = await fetch(`${API_BASE}/patients${query}`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  getPatient: async (id) => {
    const res = await fetch(`${API_BASE}/patients/${id}`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  createPatient: async (patientData) => {
    const res = await fetch(`${API_BASE}/patients`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(patientData),
    });
    return handleResponse(res);
  },

  // Clinical Notes
  getNotes: async (filters = {}) => {
    const params = new URLSearchParams();
    if (filters.search) params.append('search', filters.search);
    if (filters.department) params.append('department', filters.department);
    if (filters.ai_status) params.append('ai_status', filters.ai_status);
    if (filters.review_status) params.append('review_status', filters.review_status);

    const queryStr = params.toString() ? `?${params.toString()}` : '';
    const res = await fetch(`${API_BASE}/notes${queryStr}`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  getNote: async (id) => {
    const res = await fetch(`${API_BASE}/notes/${id}`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  createNote: async (noteData) => {
    const res = await fetch(`${API_BASE}/notes`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(noteData),
    });
    return handleResponse(res);
  },

  updateNote: async (id, noteData) => {
    const res = await fetch(`${API_BASE}/notes/${id}`, {
      method: 'PUT',
      headers: getAuthHeaders(),
      body: JSON.stringify(noteData),
    });
    return handleResponse(res);
  },

  deleteNote: async (id) => {
    const res = await fetch(`${API_BASE}/notes/${id}`, {
      method: 'DELETE',
      headers: getAuthHeaders(),
    });
    return handleResponse(res);
  },

  // AI Pipeline Execution
  processNote: async (payload) => {
    const res = await fetch(`${API_BASE}/process-note`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(payload),
    });
    return handleResponse(res);
  },

  getNoteAnalysis: async (noteId) => {
    const res = await fetch(`${API_BASE}/notes/${noteId}/analysis`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  // Medical Coding & Review
  reviewCodingSuggestion: async (reviewData) => {
    const res = await fetch(`${API_BASE}/coding/review`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(reviewData),
    });
    return handleResponse(res);
  },

  getNoteCodes: async (noteId) => {
    const res = await fetch(`${API_BASE}/notes/${noteId}/codes`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  searchICD10: async (search = '', department = '') => {
    const params = new URLSearchParams();
    if (search) params.append('search', search);
    if (department) params.append('department', department);
    const queryStr = params.toString() ? `?${params.toString()}` : '';

    const res = await fetch(`${API_BASE}/icd10${queryStr}`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  // Clinician Feedback
  submitFeedback: async (feedbackData) => {
    const res = await fetch(`${API_BASE}/feedback`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(feedbackData),
    });
    return handleResponse(res);
  },

  getFeedbackList: async () => {
    const res = await fetch(`${API_BASE}/feedback`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  // Analytics & Reports
  getDashboardAnalytics: async () => {
    const res = await fetch(`${API_BASE}/analytics/dashboard`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  getDepartmentAnalytics: async () => {
    const res = await fetch(`${API_BASE}/analytics/departments`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  getPerformanceAnalytics: async () => {
    const res = await fetch(`${API_BASE}/analytics/performance`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  // Audit Logs
  getAuditLogs: async (params = {}) => {
    const query = new URLSearchParams(params).toString();
    const res = await fetch(`${API_BASE}/audit-logs${query ? `?${query}` : ''}`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  // Users (Admin)
  getUsers: async () => {
    const res = await fetch(`${API_BASE}/users`, { headers: getAuthHeaders() });
    return handleResponse(res);
  },

  createUser: async (userData) => {
    const res = await fetch(`${API_BASE}/users`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: JSON.stringify(userData),
    });
    return handleResponse(res);
  },

  toggleUserStatus: async (userId) => {
    const res = await fetch(`${API_BASE}/users/${userId}/status`, {
      method: 'PATCH',
      headers: getAuthHeaders(),
    });
    return handleResponse(res);
  },
};
