import { Link } from 'react-router-dom';

export function AccountLayout({ title, children, wide = false }) {
  return <main className="min-h-screen bg-red-50 px-4 py-10 text-gray-900"><div className={`${wide ? 'max-w-5xl' : 'max-w-2xl'} mx-auto`}>
    <Link to="/" className="text-2xl font-bold text-red-700">LifeFlow</Link>
    <section className="bg-white shadow-sm border border-red-100 rounded-2xl p-6 sm:p-10 mt-6"><h1 className="text-3xl font-bold mb-6">{title}</h1>{children}</section>
  </div></main>;
}
export function Field({ label, name, children, ...props }) {
  return <label className="block text-sm font-medium mb-4" htmlFor={name}>{label}
    {children || <input id={name} name={name} className="block w-full mt-1 rounded-lg border border-gray-300 p-3" {...props} />}
  </label>;
}
export function Submit({ busy, children, disabled = false }) {
  return <button type="submit" disabled={busy || disabled} className="bg-red-700 hover:bg-red-800 text-white rounded-lg px-5 py-3 font-semibold disabled:opacity-50">{busy ? 'Please wait…' : children}</button>;
}
export function ErrorNotice({ message }) {
  return message ? <p role="alert" className="bg-red-50 text-red-800 p-3 rounded-lg mb-4">{message}</p> : null;
}
