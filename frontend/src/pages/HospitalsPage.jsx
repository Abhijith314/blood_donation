import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import { useDistricts } from '../hooks/useDistricts';
import { AccountLayout, ErrorNotice, Field } from '../components/AccountUI';

export default function HospitalsPage() {
  const { districts, error: districtError, retry: retryDistricts } = useDistricts();
  const [district, setDistrict] = useState('');
  const [result, setResult] = useState({ loading: true, hospitals: [], error: '' });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    api.request(`/hospitals${district ? `?district=${district}` : ''}`, { signal: controller.signal })
      .then(hospitals => { if (!controller.signal.aborted) setResult({ hospitals, loading: false, error: '' }); })
      .catch(error => { if (error.name !== 'AbortError') setResult({ hospitals: [], loading: false, error: error.message }); });
    return () => controller.abort();
  }, [district, attempt]);
  function reload() { setResult({ loading: true, hospitals: [], error: '' }); setAttempt(value => value + 1); }
  return <AccountLayout title="Verified hospitals">
    <Link to="/dashboard" className="underline text-red-700">My dashboard</Link>
    <div className="mt-6"><Field label="Filter by district" name="district"><select id="district" className="block w-full border rounded-lg p-3" value={district} onChange={event => { setDistrict(event.target.value); setResult({ loading: true, hospitals: [], error: '' }); }}><option value="">All districts</option>{districts.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></Field></div>
    <ErrorNotice message={districtError || result.error} />
    {(districtError || result.error) && <button className="underline mb-4" onClick={() => { retryDistricts(); reload(); }}>Retry</button>}
    {result.loading ? <p role="status">Loading hospitals…</p> : !result.error && (result.hospitals.length ? <ul className="space-y-4">{result.hospitals.map(hospital => <li key={hospital.id} className="border rounded-lg p-4"><h2 className="font-bold">{hospital.name}</h2><p>{hospital.address || 'Address not provided'}</p><p>{districts.find(item => item.id === hospital.district)?.name}</p></li>)}</ul> : <p>No verified hospitals are listed for this selection yet.</p>)}
  </AccountLayout>;
}
