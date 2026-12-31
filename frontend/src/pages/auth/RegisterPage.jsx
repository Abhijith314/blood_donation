import { useState } from 'react';
import PhoneField from '../../components/PhoneField';
import { phoneFromForm } from '../../api/phone';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { api } from '../../api/client';
import { useAuth } from '../../hooks/useAuth';
import { useDistricts } from '../../hooks/useDistricts';
import { AccountLayout, ErrorNotice, Field, Submit } from '../../components/AccountUI';

export default function RegistrationPage() {
  const { user } = useAuth();
  const { districts, error: districtError, loading, retry } = useDistricts();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  if (user) return <Navigate to="/dashboard" replace />;
  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values = Object.fromEntries(form);
    delete values.country_code;
    values.district = Number(values.district);
    for (const key of ['prior_blood_count', 'prior_sdp_count', 'prior_wbc_count']) values[key] = Number(values[key]);
    values.last_donated_on ||= null;
    values.whatsapp_opt_in = form.has('whatsapp_opt_in');
    values.is_willing = form.has('is_willing');
    setBusy(true); setError('');
    try {
      values.phone = phoneFromForm(form);
      await api.request('/auth/register', { method: 'POST', body: JSON.stringify(values) });
      navigate('/login', { replace: true, state: { registered: true } });
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }
  return <AccountLayout title="Become a donor">
    <p className="text-gray-600 mb-6">Register using your phone number and date of birth. Registration is open to ages 18–65.</p>
    <ErrorNotice message={error || districtError} />
    {districtError && <button onClick={retry} className="underline mb-4">Retry loading districts</button>}
    <form onSubmit={submit}>
      <Field label="Full name" name="name" autoComplete="name" maxLength={100} required />
      <PhoneField />
      <Field label="Date of birth" name="date_of_birth" type="date" autoComplete="bday" required />
      <Field label="Blood group" name="blood_group"><select id="blood_group" name="blood_group" required defaultValue="" className="block w-full border rounded-lg p-3 mt-1"><option value="" disabled>Select blood group</option>{['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map(group => <option key={group}>{group}</option>)}</select></Field>
      <Field label="District" name="district"><select id="district" name="district" required disabled={loading || !!districtError} defaultValue="" className="block w-full border rounded-lg p-3 mt-1"><option value="" disabled>{loading ? 'Loading districts…' : 'Select district'}</option>{districts.map(district => <option key={district.id} value={district.id}>{district.name}</option>)}</select></Field>
      <Field label="Address (optional)" name="address" autoComplete="street-address" />
      <fieldset className="border rounded-lg p-4 mb-4"><legend>Previous donations</legend>
        <p className="text-sm text-gray-600 mb-3">Enter donations made before joining. After signing in, add their dates and optional health readings to see your history and charts.</p>
        <Field label="Whole blood count" name="prior_blood_count" type="number" min="0" max="2147483647" defaultValue="0" required />
        <Field label="SDP count" name="prior_sdp_count" type="number" min="0" max="2147483647" defaultValue="0" required />
        <Field label="WBC count" name="prior_wbc_count" type="number" min="0" max="2147483647" defaultValue="0" required />
        <Field label="Last donation date (optional)" name="last_donated_on" type="date" />
      </fieldset>
      <label className="block mb-4"><input type="checkbox" name="is_willing" defaultChecked className="mr-2" />I am willing to be contacted about donating.</label>
      <label className="block mb-6"><input type="checkbox" name="whatsapp_opt_in" className="mr-2" />I opt in to WhatsApp donation alerts and reminders.</label>
      <Submit busy={busy} disabled={loading || !!districtError || !districts.length}>Create account</Submit>
    </form>
    <p className="mt-6">Already registered? <Link className="underline text-red-700" to="/login">Sign in</Link></p>
  </AccountLayout>;
}
