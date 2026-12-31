export function phoneFromForm(form) {
  const code = form.get('country_code').trim();
  const input = form.get('phone').replace(/[\s()-]/g, '');
  const phone = input.startsWith('+') ? input : `${code}${input}`;
  if (!/^\+[1-9][0-9]{7,14}$/.test(phone)) throw new Error('Enter a valid mobile number and country code.');
  if (phone.startsWith('+91') && !/^\+91[6-9][0-9]{9}$/.test(phone)) throw new Error('Enter a valid 10-digit Indian mobile number.');
  return phone;
}
