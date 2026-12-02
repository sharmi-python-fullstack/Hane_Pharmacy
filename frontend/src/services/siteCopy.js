import { useEffect, useState } from 'react';
import api from './api';

let cachedCopy = null;
let copyRequest = null;
let copyVersion = 0;

export function updateSiteCopy(copy) {
  copyVersion += 1;
  cachedCopy = copy || {};
  copyRequest = null;
  window.dispatchEvent(new CustomEvent('hane:site-copy-updated', { detail: cachedCopy }));
}

export function useSiteCopy() {
  const [copy, setCopy] = useState(cachedCopy || {});
  useEffect(() => {
    let active = true;
    const handleUpdate = event => setCopy(event.detail || {});
    window.addEventListener('hane:site-copy-updated', handleUpdate);
    if (cachedCopy) {
      setCopy(cachedCopy);
    } else {
      const requestVersion = copyVersion;
      copyRequest ||= api.get('/content/site-copy/').then(response => {
        const value = response.data?.data || {};
        if (requestVersion === copyVersion) cachedCopy = value;
        return value;
      }).catch(() => ({}));
      copyRequest.then(value => { if (active) setCopy(value); });
    }
    return () => {
      active = false;
      window.removeEventListener('hane:site-copy-updated', handleUpdate);
    };
  }, []);
  return copy;
}

export function copyValue(copy, path, fallback) {
  const value = path.split('.').reduce((current, key) => current?.[key], copy);
  return typeof value === 'string' && value.trim() ? value : fallback;
}
