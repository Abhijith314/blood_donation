import { useEffect, useRef, useState } from 'react';
import { api } from '../api/client';
import { AuthContext } from './AuthContext';

export default function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const version = useRef(0);
  async function restore() {
    const current = ++version.current;
    setLoading(true); setError('');
    try {
      const profile = api.hasSession() ? await api.request('/me', { auth: true }) : null;
      if (current === version.current) setUser(profile);
    } catch (failure) {
      if (current === version.current && failure.status !== 401) setError(failure.message);
    } finally { if (current === version.current) setLoading(false); }
  }
  useEffect(() => {
    const expired = () => { version.current += 1; setUser(null); setLoading(false); setError(''); };
    window.addEventListener('bdk-session-expired', expired);
    let active = true;
    void Promise.resolve().then(() => { if (active) return restore(); });
    return () => { active = false; version.current += 1; window.removeEventListener('bdk-session-expired', expired); };
  }, []);
  async function login(phone, date_of_birth) {
    const tokens = await api.request('/auth/login', { method: 'POST', body: JSON.stringify({ phone, date_of_birth }) });
    api.setTokens(tokens);
    const profile = await api.request('/me', { auth: true });
    setUser(profile); setError('');
    return profile;
  }
  function logout() {
    version.current += 1; api.clear(); setUser(null); setError(''); setLoading(false);
  }
  async function updateProfile(values) {
    const current = version.current;
    const profile = await api.request('/me', { auth: true, method: 'PATCH', body: JSON.stringify(values) });
    if (current === version.current) setUser(profile);
    return profile;
  }
  return <AuthContext.Provider value={{ user, loading, error, retry: restore, login, logout, updateProfile }}>{children}</AuthContext.Provider>;
}
