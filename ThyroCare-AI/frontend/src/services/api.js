import axios from 'axios';

let inMemoryCsrfToken = null;

export function setCsrfToken(token) {
  inMemoryCsrfToken = token || null;
}

export function getCsrfToken() {
  return inMemoryCsrfToken;
}

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const method = (config.method || 'get').toUpperCase();
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method) && inMemoryCsrfToken) {
    config.headers['X-CSRF-Token'] = inMemoryCsrfToken;
  }
  return config;
});

api.interceptors.response.use(
  (response) => {
    const csrf = response?.data?.user?.csrf_token || response?.data?.csrf_token;
    if (csrf) {
      setCsrfToken(csrf);
    }
    return response;
  },
  (error) => Promise.reject(error)
);

export function extractErrorMessage(err, fallback = 'An unexpected error occurred.') {
  const data = err?.response?.data;
  if (data?.error) {
    if (data.fields && typeof data.fields === 'object') {
      const firstField = Object.values(data.fields)[0];
      if (firstField) return `${data.error} ${firstField}`;
    }
    return data.error;
  }
  return err?.message || fallback;
}

export default api;
