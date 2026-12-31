import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useDonations } from '../../hooks/useDonations';
import { AccountLayout, ErrorNotice } from '../../components/AccountUI';

export default function DonationHistory() {
  const [page, setPage] = useState(1);
  const location = useLocation();
  const { data, loading, error, retry } = useDonations('/donations?page=' + page);
  return <AccountLayout title="Your donation history">
    <nav className="flex gap-5 mb-6"><Link className="underline text-red-700" to="/add-donation">Record a donation</Link><Link className="underline" to="/dashboard">Dashboard</Link></nav>
    {location.state?.saved && <p role="status" className="text-green-800 mb-4">Donation saved to your account.</p>}
    {loading && <p role="status">Loading history…</p>}
    <ErrorNotice message={error} />
    {error && <button onClick={retry} className="underline">Retry</button>}
    {!loading && data && <>
      <p className="text-gray-600 mb-4">{data.count} recorded donations. Registration totals without dates are shown separately on your dashboard.</p>
      {!data.count && <p>No records yet. Add your first donation to begin your timeline.</p>}
      <ol className="space-y-4">
        {data.results.map(row => <li key={row.id} className="border rounded-xl p-4">
          <div className="flex justify-between gap-3"><h2 className="font-bold">{row.donation_type === 'BLOOD' ? 'Whole blood' : row.donation_type}</h2><time dateTime={row.donation_date}>{row.donation_date}</time></div>
          <p className="text-gray-600 mt-1">{row.hospital_label || 'Hospital not recorded'}</p>
          <dl className="grid grid-cols-2 gap-3 text-sm my-4">
            <div><dt>Weight</dt><dd>{row.weight_kg == null ? '—' : row.weight_kg + ' kg'}</dd></div>
            <div><dt>Blood pressure</dt><dd>{row.bp_systolic == null ? '—' : row.bp_systolic + '/' + row.bp_diastolic + ' mmHg'}</dd></div>
            <div><dt>Hemoglobin</dt><dd>{row.hemoglobin == null ? '—' : row.hemoglobin + ' g/dL'}</dd></div>
            <div><dt>Pulse</dt><dd>{row.pulse == null ? '—' : row.pulse + ' bpm'}</dd></div>
          </dl>
          {row.notes && <p className="whitespace-pre-wrap break-words text-sm">{row.notes}</p>}
          {row.counted_in_prior && <p className="text-xs text-gray-500 mt-3">Transferred from registration counts; not counted twice.</p>}
        </li>)}
      </ol>
      <div className="flex items-center gap-5 mt-6">
        <button disabled={!data.previous} onClick={() => setPage(value => value - 1)} className="underline disabled:opacity-40">Previous</button>
        <span>Page {page}</span>
        <button disabled={!data.next} onClick={() => setPage(value => value + 1)} className="underline disabled:opacity-40">Next</button>
      </div>
    </>}
  </AccountLayout>;
}
