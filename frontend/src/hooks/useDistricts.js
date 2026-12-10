import { useEffect, useState } from 'react';
import { api } from '../api/client';

export function useDistricts() {
  const [districts, setDistricts] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    api.request('/districts', { signal: controller.signal }).then(setDistricts).catch(failure => {
      if (failure.name !== 'AbortError') setError(failure.message);
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [attempt]);
  return { districts, error, loading, retry: () => { setError(''); setLoading(true); setAttempt(value => value + 1); } };
}
