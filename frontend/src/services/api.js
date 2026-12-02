import axios from 'axios';

export const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';
const api = axios.create({ baseURL: API_URL });
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('hane_access');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
api.interceptors.response.use(r => r, error => {
  if (error.response?.status === 401) window.dispatchEvent(new Event('hane:logout'));
  return Promise.reject(error);
});
const errorMessages = value => {
  if (typeof value === 'string') return /<\/?[a-z][\s\S]*>/i.test(value) ? [] : [value.trim()].filter(Boolean);
  if (Array.isArray(value)) return value.flatMap(errorMessages);
  if (value && typeof value === 'object') return Object.values(value).flatMap(errorMessages);
  return [];
};
export const endpointError = error => {
  const data = error?.response?.data;
  const preferred = data && typeof data === 'object'
    ? [data.detail, data.message, data.error, data]
    : [data];
  const message = preferred.flatMap(errorMessages)[0];
  if (message) return message;
  if (error?.code === 'ECONNABORTED' || error?.code === 'ETIMEDOUT') return 'The request timed out. Please try again.';
  if (error?.response?.status) return `The server returned HTTP ${error.response.status}. Please try again.`;
  return 'Could not connect to the server. Check your connection and try again.';
};
export async function getAll(path) {
  const items = [];
  let next = path;
  while (next) {
    const { data } = await api.get(next);
    if (Array.isArray(data)) return items.concat(data);
    items.push(...(data.results || []));
    next = data.next ? new URL(data.next).pathname.replace(/^\/api/, '') + new URL(data.next).search : null;
  }
  return items;
}
export default api;
