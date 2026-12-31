import { useState } from 'react';
import DonationCharts from '../../components/DonationCharts';
import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { useDistricts } from '../../hooks/useDistricts';
import { AccountLayout, ErrorNotice, Field, Submit } from '../../components/AccountUI';

export default function UserDashboard() {
  const { user, logout, updateProfile } = useAuth();
  const { districts, loading, error: districtError, retry } = useDistricts();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true); setError(''); setSaved(false);
    try {
      await updateProfile({ name: form.get('name'), address: form.get('address'), district: Number(form.get('district')), is_willing: form.has('is_willing'), whatsapp_opt_in: form.has('whatsapp_opt_in') });
      setSaved(true);
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }
  return <AccountLayout wide title={`Welcome, ${user.name}`}>
    <nav aria-label="Blood requests" className="flex flex-wrap gap-4 mb-5"><Link to="/requirements/new" className="rounded-lg bg-red-700 text-white px-4 py-3 font-semibold">Raise blood request</Link><Link to="/my-requests" className="rounded-lg border border-red-200 px-4 py-3 text-red-700">My requests</Link><Link to="/admin" className="underline self-center">Admin sign in</Link></nav>
    <nav className="flex gap-5 flex-wrap mb-6"><Link className="underline text-red-700" to="/centers">Find hospitals</Link><button onClick={logout} className="underline">Sign out</button></nav>
    <dl className="grid grid-cols-2 gap-4 rounded-lg bg-red-50 p-4 mb-6">
      <div><dt>Blood group</dt><dd className="text-xl font-bold">{user.blood_group}</dd></div>
      <div><dt>Phone</dt><dd className="break-all">{user.phone}</dd></div>
    </dl>
    <DonationCharts />
    <h2 className="text-xl font-bold mb-4">Your profile</h2>
    <ErrorNotice message={error || districtError} />
    {districtError && <button onClick={retry} className="underline mb-4">Retry loading districts</button>}
    {saved && <p role="status" className="mb-4 text-green-800">Profile saved.</p>}
    <form onSubmit={submit} onChange={() => setSaved(false)}>
      <Field label="Full name" name="name" defaultValue={user.name} maxLength={100} required />
      <Field label="Address" name="address" defaultValue={user.address} />
      <Field label="District" name="district"><select key={loading ? 'loading' : 'loaded'} id="district" name="district" defaultValue={user.district} disabled={loading || !!districtError} required className="block w-full border rounded-lg p-3 mt-1">{loading ? <option>Loading districts…</option> : districts.map(district => <option key={district.id} value={district.id}>{district.name}</option>)}</select></Field>
      <label className="block mb-4"><input type="checkbox" name="is_willing" defaultChecked={user.is_willing} className="mr-2" />Available to be contacted about donating</label>
      <label className="block mb-4"><input type="checkbox" name="whatsapp_opt_in" defaultChecked={user.whatsapp_opt_in} className="mr-2" />WhatsApp donation alerts and reminders</label>
      <Submit busy={busy} disabled={loading || !!districtError}>Save profile</Submit>
    </form>
  </AccountLayout>;
}
