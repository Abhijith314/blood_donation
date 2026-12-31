import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../../api/client';
import { phoneFromForm } from '../../api/phone';
import PhoneField from '../../components/PhoneField';
import { AccountLayout, ErrorNotice, Field, Submit } from '../../components/AccountUI';

export default function RequestBlood() {
  const [hospitals, setHospitals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [lookupError, setLookupError] = useState('');
  const [attempt, setAttempt] = useState(0);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [needs, setNeeds] = useState([{ donation_type: 'BLOOD', units_needed: 1 }]);
  const navigate = useNavigate();
  useEffect(() => {
    const controller = new AbortController();
    api.request('/hospitals', { signal: controller.signal }).then(data => {
      if (!controller.signal.aborted) setHospitals(data);
    }).catch(failure => { if (failure.name !== 'AbortError') setLookupError(failure.message); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [attempt]);
  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setError(''); setBusy(true);
    try {
      const payload = Object.fromEntries(['patient_name', 'patient_id', 'case_details', 'blood_group', 'bystander_name'].map(key => [key, form.get(key)]));
      payload.hospital = Number(form.get('hospital'));
      payload.patient_age = form.get('patient_age') === '' ? null : Number(form.get('patient_age'));
      payload.needed_by = form.get('needed_by') || null;
      payload.contact_number = phoneFromForm(form);
      payload.needs = needs.map(need => ({ ...need, units_needed: Number(need.units_needed) }));
      const created = await api.request('/requirements', { auth: true, method: 'POST', body: JSON.stringify(payload) });
      navigate(`/my-requests/${created.id}`, { replace: true, state: { submitted: true } });
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }
  const changeNeed = (index, field, value) => setNeeds(previous => previous.map((need, i) => i === index ? { ...need, [field]: value } : need));
  return <AccountLayout title="Raise blood request">
    <nav className="flex gap-4 mb-5"><Link to="/dashboard" className="underline">Dashboard</Link><Link to="/my-requests" className="underline">My requests</Link></nav>
    <p className="mb-5 text-gray-600">A BDK coordinator will verify your request before approving it. Submission does not guarantee a donor or immediate assistance.</p>
    <ErrorNotice message={error || lookupError} />
    {lookupError && <button type="button" className="underline mb-4" onClick={() => { setLookupError(''); setLoading(true); setAttempt(value => value + 1); }}>Retry hospitals</button>}
    {!loading && !lookupError && !hospitals.length && <p role="status" className="mb-4">No verified hospitals are available yet. Ask a coordinator to add your hospital before submitting.</p>}
    <form onSubmit={submit}>
      <Field label="Patient name" name="patient_name" maxLength={100} required />
      <Field label="Hospital patient / IP number" name="patient_id" maxLength={50} required />
      <Field label="Patient age (optional)" name="patient_age" type="number" min="0" max="120" />
      <Field label="Case details" name="case_details"><textarea id="case_details" name="case_details" className="w-full border rounded-lg p-3 mt-1" rows={3} maxLength={4000} required /></Field>
      <Field label="Blood group" name="blood_group"><select id="blood_group" name="blood_group" defaultValue="" className="w-full border rounded-lg p-3 mt-1" required><option value="" disabled>Select blood group</option>{['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map(group => <option key={group}>{group}</option>)}</select></Field>
      <Field label="Hospital" name="hospital"><select id="hospital" name="hospital" defaultValue="" disabled={loading || !!lookupError} className="w-full border rounded-lg p-3 mt-1" required><option value="" disabled>{loading ? 'Loading hospitals…' : 'Select verified hospital'}</option>{hospitals.map(hospital => <option key={hospital.id} value={hospital.id}>{hospital.name}{hospital.address ? ` — ${hospital.address}` : ''}</option>)}</select></Field>
      <Field label="Bystander name" name="bystander_name" maxLength={100} required />
      <p className="font-medium mb-2">Bystander contact number</p><PhoneField />
      <Field label="Needed by (optional)" name="needed_by" type="date" />
      <fieldset className="border rounded-lg p-4 mb-5"><legend>Donation types and units needed</legend>
        {needs.map((need, index) => <div key={index} className="flex flex-wrap items-end gap-3 mb-4">
          <label className="flex-1">Type<select aria-label={`Donation type ${index + 1}`} className="block w-full border rounded p-2" value={need.donation_type} onChange={event => changeNeed(index, 'donation_type', event.target.value)}>{['BLOOD', 'SDP', 'WBC'].map(type => <option key={type} disabled={needs.some((other, i) => i !== index && other.donation_type === type)}>{type}</option>)}</select></label>
          <label className="w-24">Units<input aria-label={`Units ${index + 1}`} className="block w-full border rounded p-2" type="number" min="1" max="1000" required value={need.units_needed} onChange={event => changeNeed(index, 'units_needed', event.target.value)} /></label>
          {needs.length > 1 && <button type="button" aria-label={`Remove donation type ${index + 1}`} className="underline p-2" onClick={() => setNeeds(previous => previous.filter((_, i) => i !== index))}>Remove</button>}
        </div>)}
        {needs.length < 3 && <button type="button" className="underline text-red-700" onClick={() => setNeeds(previous => [...previous, { donation_type: ['BLOOD', 'SDP', 'WBC'].find(type => !previous.some(need => need.donation_type === type)), units_needed: 1 }])}>Add another donation type</button>}
      </fieldset>
      <Submit busy={busy} disabled={loading || !!lookupError || !hospitals.length}>Submit for review</Submit>
    </form>
  </AccountLayout>;
}
