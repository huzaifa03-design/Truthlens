import axios from 'axios';

const API_BASE_URL =
  typeof window !== 'undefined' && window.location.port === '8000'
    ? '/api'
    : import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

function getOrCreateGuestSession(): string {
  const key = 'safenet_guest_session';
  let val = localStorage.getItem(key);
  if (!val) {
    val = `guest-${Math.random().toString(36).slice(2)}-${Date.now()}`;
    localStorage.setItem(key, val);
  }
  return val;
}

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 45000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('safenet_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  config.headers['X-Guest-Session'] = getOrCreateGuestSession();
  return config;
});

export default api;
