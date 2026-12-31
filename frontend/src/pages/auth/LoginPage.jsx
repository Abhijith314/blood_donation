import { useState } from 'react';
import PhoneField from '../../components/PhoneField';
import { phoneFromForm } from '../../api/phone';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { AccountLayout, ErrorNotice, Field, Submit } from '../../components/AccountUI';

export default function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/dashboard" replace />;
  async function submit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true); setError('');
    try {
      await login(phoneFromForm(form), form.get('date_of_birth'));
      navigate(location.state?.from || '/dashboard', { replace: true });
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }
  return <AccountLayout title="Welcome back">
    {location.state?.registered && <p role="status" className="mb-4 text-green-800">Account created. Sign in with your phone number and date of birth.</p>}
    <p className="mb-6 text-gray-600">Sign in to your donor account. Coordinators: <Link to="/admin" className="underline text-red-700">Admin sign in</Link>.</p>
    <ErrorNotice message={error} />
    <form onSubmit={submit}>
      <PhoneField />
      <Field label="Date of birth" name="date_of_birth" type="date" autoComplete="bday" required />
      <Submit busy={busy}>Sign in</Submit>
    </form>
    <p className="mt-6">New donor? <Link className="text-red-700 underline" to="/register">Create an account</Link></p>
  </AccountLayout>;
}
