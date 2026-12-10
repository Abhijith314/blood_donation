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
function PendingFeature() {
  return <AccountLayout title="This feature is coming next"><p className="mb-4">Donation and case management are not available yet.</p><Link to="/dashboard" className="underline">Back to dashboard</Link></AccountLayout>;
}
function AdminEntry() {
  return <AccountLayout title="Administrator sign in"><p className="mb-4">Administrators use the password-protected Django admin.</p><a className="underline text-red-700" href={`${API_URL.replace(/\/api\/v1$/, '')}/admin/`}>Open administration</a></AccountLayout>;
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
        <Route path="/dashboard" element={<UserDashboard />} />
        <Route path="/profile" element={<UserDashboard />} />
        <Route path="/donation-history" element={<PendingFeature />} />
        <Route path="/add-donation" element={<PendingFeature />} />
      </Route>
    </Route>
    <Route path="*" element={<AccountLayout title="Page not found"><Link className="underline" to="/">Back to home</Link></AccountLayout>} />
  </Routes></AuthProvider></BrowserRouter>;
}
