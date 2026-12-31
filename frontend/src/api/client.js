export const API_URL = (import.meta.env?.VITE_API_URL || 'http://localhost:8000/api/v1').replace(/\/$/, '');

function describeError(value, prefix = '') {
  if (Array.isArray(value)) return value.map((item, index) => describeError(item, typeof item === 'object' ? `${prefix} ${index + 1}` : prefix)).filter(Boolean).join(' ');
  if (value && typeof value === 'object') return Object.entries(value).map(([key, item]) => describeError(item, ['detail', 'non_field_errors'].includes(key) ? prefix : `${prefix}${prefix ? '.' : ''}${key}`)).filter(Boolean).join(' ');
  return value ? `${prefix ? `${prefix}: ` : ''}${value}` : '';
}

export class ApiError extends Error {
  constructor(status, data) {
    const message = describeError(data) || 'The server could not complete this request.';
    super(message);
    this.status = status;
  }
}

export function createApiClient({ baseUrl = API_URL, transport = globalThis.fetch, storage = globalThis.sessionStorage, onExpired = () => {} } = {}) {
  const key = 'bdk_tokens';
  let generation = 0;
  let refreshing = null;
  const tokens = () => {
    try { return JSON.parse(storage.getItem(key) || 'null'); }
    catch { return null; }
  };
  const clear = () => { generation += 1; storage.removeItem(key); };
  const setTokens = (value) => { generation += 1; storage.setItem(key, JSON.stringify(value)); };
  async function send(path, options, access) {
    let response;
    try {
      response = await transport(`${baseUrl}${path}`, {
        ...options,
        headers: { ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...options.headers, ...(access ? { Authorization: `Bearer ${access}` } : {}) },
      });
    } catch (error) {
      if (error.name === 'AbortError') throw error;
      throw new Error('Cannot reach the API. Check that the backend is running and try again.', { cause: error });
    }
    const data = await response.json().catch(() => null);
    if (!response.ok) throw new ApiError(response.status, data);
    return data;
  }
  async function refresh() {
    if (!refreshing) {
      const previous = tokens();
      const version = generation;
      refreshing = (async () => {
        if (!previous?.refresh) throw new ApiError(401, { detail: 'Please sign in again.' });
        const data = await send('/auth/refresh', { method: 'POST', body: JSON.stringify({ refresh: previous.refresh }) });
        if (version !== generation) throw new ApiError(401, { detail: 'Your session has changed. Please sign in again.' });
        storage.setItem(key, JSON.stringify({ ...previous, ...data }));
        return data.access;
      })().catch(error => {
        if (error.status === 401 && version === generation) { clear(); onExpired(); }
        throw error;
      }).finally(() => { refreshing = null; });
    }
    return refreshing;
  }
  async function request(path, { auth = false, ...options } = {}) {
    const access = auth ? tokens()?.access : null;
    const version = generation;
    try { return await send(path, options, access); }
    catch (error) {
      if (!auth || error.status !== 401 || version !== generation) throw error;
      const nextAccess = tokens()?.access !== access ? tokens()?.access : await refresh();
      try { return await send(path, options, nextAccess); }
      catch (retryError) {
        if (retryError.status === 401 && version === generation) { clear(); onExpired(); }
        throw retryError;
      }
    }
  }
  return { request, setTokens, clear, hasSession: () => Boolean(tokens()?.refresh) };
}

export const api = createApiClient({ onExpired: () => window.dispatchEvent(new Event('bdk-session-expired')) });
