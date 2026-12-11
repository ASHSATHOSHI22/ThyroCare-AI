import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Stethoscope } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { AlertBox } from '../../components/MedicalUI';

export default function RegisterPatientPage() {
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone: '',
    date_of_birth: '',
    gender: 'Female',
    password: '',
    confirm_password: '',
    consent: false,
  });
  const [error, setError] = useState('');
  const [successInfo, setSuccessInfo] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setForm((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const res = await api.post('/auth/register/patient', form);
      setSuccessInfo(res.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Patient registration failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (successInfo) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-12">
        <div className="clinical-card w-full max-w-md p-8 text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-600">
            <CheckCircle2 className="h-8 w-8" />
          </div>
          <h1 className="mt-4 font-display text-2xl font-bold text-slate-900">Registration Complete</h1>
          <p className="mt-2 text-sm text-slate-600">
            Your Patient ID is{' '}
            <span className="rounded-lg bg-teal-50 px-2 py-0.5 font-mono font-bold text-teal-700">
              {successInfo.patient_code}
            </span>
          </p>
          <p className="mt-2 text-xs text-slate-500">
            Sign in to access ultrasound screening, symptom assessments, and specialist appointments.
          </p>
          <Link to="/login" className="btn-primary mt-6 w-full">
            Proceed to Sign In
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-10">
      <div className="w-full max-w-xl">
        <div className="mb-6 text-center">
          <Link to="/landing" className="inline-flex items-center gap-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white">
              <Stethoscope className="h-5 w-5" />
            </div>
            <span className="font-display text-xl font-extrabold text-slate-900">ThyroCare AI</span>
          </Link>
          <h1 className="mt-3 font-display text-2xl font-bold">Patient Account Registration</h1>
          <p className="mt-1 text-sm text-slate-500">Create your personal thyroid screening &amp; wellness portal.</p>
        </div>

        <div className="clinical-card p-6 sm:p-8">
          {error && (
            <div className="mb-5">
              <AlertBox type="error">{error}</AlertBox>
            </div>
          )}

          <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-sm font-medium text-slate-700">Full Name</label>
              <input
                name="full_name"
                required
                value={form.full_name}
                onChange={handleChange}
                placeholder="Jane Doe"
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Email Address</label>
              <input
                name="email"
                type="email"
                required
                value={form.email}
                onChange={handleChange}
                placeholder="jane@example.com"
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Mobile Phone</label>
              <input
                name="phone"
                required
                value={form.phone}
                onChange={handleChange}
                placeholder="+1 555-010-2000"
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Date of Birth</label>
              <input
                name="date_of_birth"
                type="date"
                required
                value={form.date_of_birth}
                onChange={handleChange}
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Gender</label>
              <select name="gender" value={form.gender} onChange={handleChange} className="input-field">
                <option value="Female">Female</option>
                <option value="Male">Male</option>
                <option value="Non-binary">Non-binary</option>
                <option value="Prefer not to say">Prefer not to say</option>
              </select>
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Password</label>
              <input
                name="password"
                type="password"
                required
                value={form.password}
                onChange={handleChange}
                placeholder="Min 8 chars, upper/lower/num/symbol"
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Confirm Password</label>
              <input
                name="confirm_password"
                type="password"
                required
                value={form.confirm_password}
                onChange={handleChange}
                placeholder="Re-enter password"
                className="input-field"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="flex items-start gap-2.5 text-xs leading-relaxed text-slate-600">
                <input
                  name="consent"
                  type="checkbox"
                  checked={form.consent}
                  onChange={handleChange}
                  className="mt-0.5 h-4 w-4 rounded border-slate-300 text-teal-600 focus:ring-teal-500"
                />
                <span>
                  I accept the Terms of Service and Privacy Notice, and understand ThyroCare AI provides preliminary
                  AI screening rather than a medical diagnosis.
                </span>
              </label>
            </div>

            <div className="sm:col-span-2">
              <button type="submit" disabled={submitting} className="btn-primary w-full py-3">
                {submitting ? 'Creating Account...' : 'Register Patient Account'}
              </button>
            </div>
          </form>

          <p className="mt-5 text-center text-sm text-slate-600">
            Already registered?{' '}
            <Link to="/login" className="font-semibold text-teal-600 hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
