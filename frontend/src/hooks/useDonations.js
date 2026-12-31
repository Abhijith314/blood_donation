import { useEffect, useState } from 'react';
import { api } from '../api/client';

export function useDonations(path) {
  const [state, setState] = useState({ data: null, loading: true, error: '' });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    api.request(path, { auth: true, signal: controller.signal }).then(data => {
      if (!controller.signal.aborted) setState({ path, data, loading: false, error: '' });
    }).catch(error => {
      if (!controller.signal.aborted) setState({ path, data: null, loading: false, error: error.message });
    });
    return () => controller.abort();
  }, [path, attempt]);
  const current = state.path === path ? state : { data: null, loading: true, error: '' };
  return { ...current, retry: () => { setState({ data: null, loading: true, error: '' }); setAttempt(value => value + 1); } };
}
