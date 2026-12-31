import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../../api/client';
import { useAuth } from '../../hooks/useAuth';
import { AccountLayout, ErrorNotice, Field, Submit } from '../../components/AccountUI';

export default function AddDonation() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const today = new Date().toLocaleDateString('en-CA');
  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values = Object.fromEntries(form);
    for (const key of ['bp_systolic', 'bp_diastolic', 'weight_kg', 'hemoglobin', 'pulse']) {
      values[key] = values[key] === '' ? null : Number(values[key]);
    }
    values.counted_in_prior = form.has('counted_in_prior');
    setBusy(true); setError('');
    try {
      await api.request('/donations', { auth: true, method: 'POST', body: JSON.stringify(values) });
      navigate('/donation-history', { replace: true, state: { saved: true } });
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }
  return <AccountLayout title="Record a donation">
    <Link className="underline text-red-700" to="/dashboard">Back to dashboard</Link>
    <p className="my-5 text-gray-600">Add a previous or recent donation. Health readings are optional: enter only readings you have.</p>
    <ErrorNotice message={error} />
    <form onSubmit={submit}>
      <Field label="Donation date" name="donation_date" type="date" min={user.date_of_birth} max={today} required />
      <Field label="Donation type" name="donation_type"><select id="donation_type" name="donation_type" className="block w-full border rounded-lg p-3 mt-1"><option value="BLOOD">Whole blood</option><option value="SDP">SDP</option><option value="WBC">WBC</option></select></Field>
      <Field label="Hospital / donation centre (optional)" name="hospital_name_text" maxLength={200} />
      <label className="block rounded-lg bg-red-50 p-4 mb-5"><input type="checkbox" name="counted_in_prior" className="mr-2" />This donation was included in my registration counts.
        <span className="block mt-2 text-sm text-gray-600">Select this when adding details for an already-counted donation. Your lifetime total will stay the same.</span>
      </label>
      <fieldset className="border rounded-xl p-4 mb-5"><legend>Health readings (optional)</legend>
        <div className="grid sm:grid-cols-2 gap-x-4">
          <Field label="Weight (kg)" name="weight_kg" type="number" min="1" max="500" step="0.01" />
          <Field label="Hemoglobin (g/dL)" name="hemoglobin" type="number" min="1" max="30" step="0.1" />
          <Field label="Systolic BP (mmHg)" name="bp_systolic" type="number" min="70" max="220" />
          <Field label="Diastolic BP (mmHg)" name="bp_diastolic" type="number" min="40" max="140" />
          <Field label="Pulse (bpm)" name="pulse" type="number" min="20" max="250" />
        </div>
        <p className="text-sm text-gray-600">Enter both BP readings together, or leave both blank.</p>
      </fieldset>
      <Field label="Notes (optional)" name="notes"><textarea id="notes" name="notes" maxLength={2000} rows={3} className="block w-full border rounded-lg p-3 mt-1" /></Field>
      <Submit busy={busy}>Save donation</Submit>
    </form>
  </AccountLayout>;
}
