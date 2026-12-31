import { Link } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useDonations } from '../hooks/useDonations';
import { ErrorNotice } from './AccountUI';

const labels = { BLOOD: 'Whole blood', SDP: 'SDP', WBC: 'WBC' };
const metrics = [
  { title: 'Weight', unit: 'kg', fields: [['weight_kg', 'Weight', '#b91c1c']] },
  { title: 'Blood pressure', unit: 'mmHg', fields: [['bp_systolic', 'Systolic', '#b91c1c'], ['bp_diastolic', 'Diastolic', '#2563eb']] },
  { title: 'Hemoglobin', unit: 'g/dL', fields: [['hemoglobin', 'Hemoglobin', '#7c3aed']] },
  { title: 'Pulse', unit: 'bpm', fields: [['pulse', 'Pulse', '#0f766e']] },
];

export default function DonationCharts() {
  const summary = useDonations('/me/dashboard');
  const health = useDonations('/me/health-stats');
  const rows = (health.data || []).map(row => Object.fromEntries(Object.entries(row).map(([key, value]) =>
    [key, key === 'donation_date' || value == null ? value : Number(value)])));
  return <section className="mb-10" aria-label="Donation analysis">
    <nav className="flex flex-wrap gap-4 mb-6"><Link className="bg-red-700 text-white px-4 py-3 rounded-lg font-semibold" to="/add-donation">Record a donation</Link><Link className="border border-red-200 px-4 py-3 rounded-lg text-red-700" to="/donation-history">View history</Link></nav>
    <ErrorNotice message={summary.error || health.error} />
    {(summary.error || health.error) && <button className="underline mb-4" onClick={() => { summary.retry(); health.retry(); }}>Retry donation data</button>}
    {summary.loading && <p role="status">Loading donation totals…</p>}
    {summary.data && <>
      <div className="grid grid-cols-3 gap-3 mb-4">{Object.entries(summary.data.totals).map(([key, value]) => <div key={key} className="rounded-xl bg-red-50 p-4"><p className="text-sm text-gray-600">{labels[key]}</p><p className="text-3xl font-bold mt-2">{value}</p></div>)}</div>
      <p className="text-sm text-gray-600">Lifetime totals include {Object.values(summary.data.unrecorded_prior).reduce((a, b) => a + b, 0)} donations reported at registration that do not yet have individual records.</p>
      <p className="text-sm text-gray-600 mt-2 mb-6">Last donation reported: {summary.data.last_donated_on || 'Not recorded'}. These charts describe your records, not medical eligibility.</p>
      <h2 className="text-xl font-bold mb-2">Donations over time</h2>
      <p className="text-sm text-gray-500 mb-4">Recorded donations by month. Undated registration counts are excluded.</p>
      {summary.data.monthly.length ? <div className="h-64 w-full" role="img" aria-label="Monthly recorded donations by type"><ResponsiveContainer width="100%" height="100%"><BarChart data={summary.data.monthly}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="month" /><YAxis allowDecimals={false} /><Tooltip /><Legend />{[['BLOOD', '#b91c1c'], ['SDP', '#2563eb'], ['WBC', '#7c3aed']].map(([key, color]) => <Bar key={key} dataKey={key} name={labels[key]} fill={color} stackId="donations" />)}</BarChart></ResponsiveContainer></div>
        : <p className="bg-gray-50 rounded-lg p-5">Add dated donation records to see your activity chart.</p>}
    </>}
    <h2 className="text-xl font-bold mt-8 mb-2">Health trends</h2>
    <p className="text-sm text-gray-500 mb-4">Readings from your latest 100 recorded donations. Missing readings remain blank.</p>
    {health.loading && <p role="status">Loading health readings…</p>}
    {!health.loading && !health.error && <div className="grid md:grid-cols-2 gap-5">{metrics.map(metric => <section key={metric.title} className="border border-gray-200 rounded-xl p-4 min-w-0">
      <h3 className="font-semibold mb-4">{metric.title} ({metric.unit})</h3>
      {rows.some(row => metric.fields.some(([key]) => row[key] != null)) ? <div className="h-56 w-full" role="img" aria-label={metric.title + ' over donation dates'}><ResponsiveContainer width="100%" height="100%"><LineChart data={rows}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="donation_date" tick={{ fontSize: 11 }} /><YAxis width={45} domain={['auto', 'auto']} /><Tooltip /><Legend />{metric.fields.map(([key, name, color]) => <Line key={key} dataKey={key} name={name} stroke={color} strokeWidth={2} dot={{ r: 4 }} connectNulls={false} />)}</LineChart></ResponsiveContainer></div>
        : <p className="text-sm text-gray-500 py-8">No {metric.title.toLowerCase()} readings recorded yet.</p>}
    </section>)}</div>}
    <p className="text-sm mt-4"><Link to="/donation-history" className="underline">Read the exact dates and measurements in your history</Link></p>
  </section>;
}
