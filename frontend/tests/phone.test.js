import test from 'node:test';
import assert from 'node:assert/strict';
import { phoneFromForm } from '../src/api/phone.js';

function phone(number, code = '+91') {
  return phoneFromForm(new Map([['phone', number], ['country_code', code]]));
}
test('Indian phone entry adds the separate prefix and supports pasting a full number', () => {
  assert.equal(phone('9876543210'), '+919876543210');
  assert.equal(phone('+91 98765 43210'), '+919876543210');
  assert.equal(phone('(98765) 43210'), '+919876543210');
});
test('International codes remain supported', () => {
  assert.equal(phone('7700900123', '+44'), '+447700900123');
});
test('Invalid Indian numbers and non-phone text are rejected', () => {
  for (const value of ['98765', '1234567890', '98765432100', '98765abc10']) assert.throws(() => phone(value));
});
