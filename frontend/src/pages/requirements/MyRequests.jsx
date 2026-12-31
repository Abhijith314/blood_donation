import { useEffect, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { api } from '../../api/client';
import { AccountLayout, ErrorNotice } from '../../components/AccountUI';

export default function MyRequests() {
  const { id } = useParams();
  const location = useLocation();
  const [page, setPage] = useState(1);
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState({ loading: true, data: null, error: '' });
  useEffect(() => {
    const controller = new AbortController();
    api.request(id ? `/requirements/${id}` : `/me/requirements?page=${page}`, { auth: true, signal: controller.signal })
      .then(data => { if (!controller.signal.aborted) setResult({ loading: false, data, error: '' }); })
      .catch(error => { if (!controller.signal.aborted) setResult({ loading: false, data: null, error: error.message }); });
    return () => controller.abort();
  }, [id, page, attempt]);
  function refresh() { setResult({ loading: true, data: null, error: '' }); setAttempt(value => value + 1); }
  const rows = result.data ? (id ? [result.data] : result.data.results) : [];
  return <AccountLayout title={id ? `Blood request #${id}` : 'My blood requests'}>
    <nav className="flex flex-wrap gap-4 mb-5"><Link to="/dashboard" className="underline">Dashboard</Link><Link to="/requirements/new" className="underline text-red-700">Raise blood request</Link>{id && <Link to="/my-requests" className="underline">My requests</Link>}<button onClick={refresh} className="underline">Refresh status</button></nav>
    {location.state?.submitted && <p role="status" className="text-green-800 mb-4">Request submitted. A coordinator will review it.</p>}
    <ErrorNotice message={result.error} />
    {result.loading && <p role="status">Loading requests…</p>}
    {!result.loading && !result.error && !rows.length && <p>You have not raised any blood requests yet.</p>}
    <div className="space-y-5">{rows.map(row => <article key={row.id} className="border rounded-xl p-5">
      <h2 className="text-xl font-semibold mb-2"><Link to={`/my-requests/${row.id}`} className="underline">Request #{row.id} — {row.blood_group}</Link></h2>
      <p className="font-semibold text-red-800">{row.status}</p>
      <p>{row.hospital_name}</p><p>Needed by: {row.needed_by || 'Not specified'}</p>
      <ul className="my-3">{row.needs.map(need => <li key={need.donation_type}>{need.donation_type}: {need.units_needed} units requested</li>)}</ul>
      {id && <dl className="space-y-2">{[['Patient', row.patient_name], ['Patient / IP number', row.patient_id], ['Case details', row.case_details], ['Bystander', row.bystander_name], ['Contact', row.contact_number]].map(([label, value]) => value && <div key={label}><dt className="font-medium">{label}</dt><dd className="whitespace-pre-wrap break-words">{value}</dd></div>)}</dl>}
      {row.status === 'PENDING' && <p className="mt-3 text-gray-600">Awaiting coordinator verification.</p>}
      {row.status === 'APPROVED' && <p className="mt-3 text-gray-600">Verified by a coordinator. Donor acceptance and notifications are not available yet.</p>}
      {row.rejection_reason && <p className="mt-3 text-red-800">Rejection reason: {row.rejection_reason}</p>}
    </article>)}</div>
    {!id && result.data && <nav aria-label="Request pages" className="flex gap-4 mt-6"><button disabled={!result.data.previous || result.loading} onClick={() => { setResult({ loading: true, data: null, error: '' }); setPage(value => value - 1); }} className="underline disabled:opacity-40">Previous</button><span>Page {page}</span><button disabled={!result.data.next || result.loading} onClick={() => { setResult({ loading: true, data: null, error: '' }); setPage(value => value + 1); }} className="underline disabled:opacity-40">Next</button></nav>}
  </AccountLayout>;
}
