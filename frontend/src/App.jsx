import { BrowserRouter, Link, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom';
import AuthProvider from './auth/AuthProvider';
import { useAuth } from './hooks/useAuth';
import { API_URL } from './api/client';
import { AccountLayout, ErrorNotice } from './components/AccountUI';
import LoginPage from './pages/auth/LoginPage';
import RegistrationPage from './pages/auth/RegisterPage';
import WelcomePage from './pages/WelcomePage';
import UserDashboard from './pages/dashboard/UserDashboard';
import HospitalsPage from './pages/HospitalsPage';
import DonationHistory from './pages/donations/DonationHistory';
import AddDonation from './pages/donations/AddDonations';
import RequestBlood from './pages/requirements/RequestBlood';
import MyRequests from './pages/requirements/MyRequests';

function SessionGate() {
  const { loading, error, retry, logout } = useAuth();
  if (loading) return <AccountLayout title="Loading your account"><p role="status">Checking your session…</p></AccountLayout>;
  if (error) return <AccountLayout title="Unable to load your account"><ErrorNotice message={error} /><button onClick={retry} className="underline mr-6">Retry</button><button onClick={logout} className="underline">Sign out</button></AccountLayout>;
  return <Outlet />;
}
function ProtectedRoute() {
  const { user } = useAuth();
  const location = useLocation();
  return user ? <Outlet /> : <Navigate to="/login" replace state={{ from: location.pathname }} />;
}
function AdminEntry() {
  return <AccountLayout title="BDK coordinator sign in"><p className="mb-4">Use your administrator phone number and password to review blood requests and manage hospital records.</p><a className="inline-block rounded-lg bg-red-700 px-5 py-3 text-white" href={`${API_URL.replace(/\/api\/v1$/, '')}/admin/`}>Admin sign in</a><p className="mt-6">Donating blood? <Link className="underline text-red-700" to="/login">Donor login</Link></p></AccountLayout>;
}
export default function App() {
  return <BrowserRouter><AuthProvider><Routes>
    <Route path="/" element={<WelcomePage />} />
    <Route path="/centers" element={<HospitalsPage />} />
    <Route path="/admin/*" element={<AdminEntry />} />
    <Route element={<SessionGate />}>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegistrationPage />} />
      <Route element={<ProtectedRoute />}>
        <Route path="/requirements/new" element={<RequestBlood />} />
        <Route path="/my-requests" element={<MyRequests key="list" />} />
        <Route path="/my-requests/:id" element={<MyRequests key="detail" />} />
        <Route path="/dashboard" element={<UserDashboard />} />
        <Route path="/profile" element={<UserDashboard />} />
        <Route path="/donation-history" element={<DonationHistory />} />
        <Route path="/add-donation" element={<AddDonation />} />
      </Route>
    </Route>
    <Route path="*" element={<AccountLayout title="Page not found"><Link className="underline" to="/">Back to home</Link></AccountLayout>} />
  </Routes></AuthProvider></BrowserRouter>;
}
