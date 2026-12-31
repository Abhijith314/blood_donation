import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createApiClient } from '../src/api/client.js';
import { ApiError } from '../src/api/client.js';

test('nested donation need errors include the row and field', () => {
  const error = new ApiError(400, { needs: [{}, { units_needed: ['Must be at least 1.'] }] });
  assert.equal(error.message, 'needs 2.units_needed: Must be at least 1.');
});

function setup(transport, onExpired) {
  const values = new Map();
  const storage = { getItem: key => values.get(key), setItem: (key, value) => values.set(key, value), removeItem: key => values.delete(key) };
  return createApiClient({ baseUrl: 'http://test/api/v1', transport, storage, onExpired });
}
const response = (status, data) => new Response(JSON.stringify(data), { status });

test('public calls never send a stored bearer token', async () => {
  const client = setup(async (url, options) => {
    assert.equal(url, 'http://test/api/v1/districts');
    assert.equal(options.headers.Authorization, undefined);
    return response(200, [{ id: 1 }]);
  });
  client.setTokens({ access: 'private', refresh: 'refresh' });
  assert.deepEqual(await client.request('/districts'), [{ id: 1 }]);
});

test('concurrent expired requests share one refresh', async () => {
  let refreshes = 0;
  const client = setup(async (url, options) => {
    if (url.endsWith('/auth/refresh')) {
      refreshes++;
      assert.deepEqual(JSON.parse(options.body), { refresh: 'refresh' });
      return response(200, { access: 'new' });
    }
    return options.headers.Authorization === 'Bearer new' ? response(200, { name: 'Donor' }) : response(401, {});
  });
  client.setTokens({ access: 'old', refresh: 'refresh' });
  const results = await Promise.all([client.request('/me', { auth: true }), client.request('/me', { auth: true })]);
  assert.equal(refreshes, 1);
  assert.equal(results[0].name, 'Donor');
  assert.equal(results[1].name, 'Donor');
});

test('invalid refresh clears the session and reports expiry', async () => {
  let expired = 0;
  const client = setup(async () => response(401, { detail: 'Expired' }), () => expired++);
  client.setTokens({ access: 'old', refresh: 'invalid' });
  await assert.rejects(client.request('/me', { auth: true }), { status: 401 });
  assert.equal(client.hasSession(), false);
  assert.equal(expired, 1);
});

test('network failure during refresh preserves the session', async () => {
  const client = setup(async url => {
    if (url.endsWith('/auth/refresh')) throw new TypeError('Offline');
    return response(401, {});
  });
  client.setTokens({ access: 'old', refresh: 'valid' });
  await assert.rejects(client.request('/me', { auth: true }), /Cannot reach the API/);
  assert.equal(client.hasSession(), true);
});

test('refresh finishing after logout cannot restore the session', async () => {
  let complete;
  let started;
  const waiting = new Promise(resolve => { started = resolve; });
  const client = setup(async url => {
    if (url.endsWith('/auth/refresh')) { started(); return new Promise(resolve => { complete = resolve; }); }
    return response(401, {});
  });
  client.setTokens({ access: 'old', refresh: 'valid' });
  const pending = client.request('/me', { auth: true });
  await waiting;
  client.clear();
  complete(response(200, { access: 'new' }));
  await assert.rejects(pending, { status: 401 });
  assert.equal(client.hasSession(), false);
});

test('field validation errors remain readable', async () => {
  const client = setup(async () => response(400, { phone: ['Already registered.'] }));
  await assert.rejects(client.request('/auth/register', { method: 'POST', body: '{}' }), /phone: Already registered/);
});

test('refresh throttling preserves the session', async () => {
  const client = setup(async url => response(url.endsWith('/auth/refresh') ? 429 : 401, { detail: 'Try later.' }));
  client.setTokens({ access: 'old', refresh: 'valid' });
  await assert.rejects(client.request('/me', { auth: true }), { status: 429 });
  assert.equal(client.hasSession(), true);
});
