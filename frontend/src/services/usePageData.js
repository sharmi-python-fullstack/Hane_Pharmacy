import { useEffect, useState } from 'react';
import api, { endpointError } from './api';

export default function usePageData(path) {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState({});

  useEffect(() => {
    const controller = new AbortController();
    setResult({});
    api.get(path, { signal: controller.signal, timeout: 55000 })
      .then(({ data }) => setResult({ data }))
      .catch(error => {
        if (!controller.signal.aborted) setResult({ error: endpointError(error) });
      });
    return () => controller.abort();
  }, [path, attempt]);

  return { ...result, retry: () => setAttempt(previous => previous + 1) };
}
