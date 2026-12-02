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
export const endpointError = (error) => error.response?.data?.detail || Object.values(error.response?.data || {})[0]?.[0] || 'Something went wrong. Please try again.';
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
