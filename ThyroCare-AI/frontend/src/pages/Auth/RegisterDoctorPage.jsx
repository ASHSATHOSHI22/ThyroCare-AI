import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Clock, Stethoscope } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { AlertBox } from '../../components/MedicalUI';

export default function RegisterDoctorPage() {
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    phone: '',
    qualification: '',
    specialization: 'Endocrinology',
    medical_registration_number: '',
    hospital_name: '',
    years_of_experience: 5,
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
      const res = await api.post('/auth/register/doctor', {
        ...form,
        years_of_experience: Number(form.years_of_experience),
      });
      setSuccessInfo(res.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Doctor registration failed.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (successInfo) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-12">
        <div className="clinical-card w-full max-w-lg p-8 text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-amber-100 text-amber-600">
            <Clock className="h-8 w-8" />
          </div>
          <h1 className="mt-4 font-display text-2xl font-bold text-slate-900">
            Doctor Registration Submitted
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            Doctor Code:{' '}
            <span className="rounded-lg bg-slate-100 px-2 py-0.5 font-mono font-bold text-slate-800">
              {successInfo.doctor_code}
            </span>{' '}
            • Status: <strong className="text-amber-700">{successInfo.verification_status}</strong>
          </p>
          <p className="mt-3 text-sm text-slate-600">
            For patient safety, access to patient ultrasound scans and reports remains restricted until an
            administrator verifies your profile.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link to="/admin/verify-doctors" className="btn-primary">
              Open Prototype Admin Verification
            </Link>
            <Link to="/login" className="btn-secondary">
              Sign In
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-10">
      <div className="w-full max-w-2xl">
        <div className="mb-6 text-center">
          <Link to="/landing" className="inline-flex items-center gap-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white">
              <Stethoscope className="h-5 w-5" />
            </div>
            <span className="font-display text-xl font-extrabold text-slate-900">ThyroCare AI</span>
          </Link>
          <h1 className="mt-3 font-display text-2xl font-bold">Doctor Account Registration</h1>
          <p className="mt-1 text-sm text-slate-500">
            Accounts start in <span className="font-semibold text-amber-700">pending</span> verification status.
          </p>
        </div>

        <div className="clinical-card p-6 sm:p-8">
          {error && (
            <div className="mb-5">
              <AlertBox type="error">{error}</AlertBox>
            </div>
          )}

          <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Full Name</label>
              <input
                name="full_name"
                required
                value={form.full_name}
                onChange={handleChange}
                placeholder="Dr. Arjun Patel"
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Work Email</label>
              <input
                name="email"
                type="email"
                required
                value={form.email}
                onChange={handleChange}
                placeholder="doctor@hospital.org"
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Phone</label>
              <input
                name="phone"
                required
                value={form.phone}
                onChange={handleChange}
                placeholder="+1 555-019-8888"
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Qualification</label>
              <input
                name="qualification"
                required
                value={form.qualification}
                onChange={handleChange}
                placeholder="MD, DM Endocrinology"
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Specialization</label>
              <select
                name="specialization"
                value={form.specialization}
                onChange={handleChange}
                className="input-field"
              >
                <option value="Endocrinology">Endocrinology</option>
                <option value="Radiology">Radiology</option>
                <option value="Head & Neck Surgery">Head &amp; Neck Surgery</option>
                <option value="Internal Medicine">Internal Medicine</option>
                <option value="Pathology">Pathology</option>
              </select>
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">
                Medical Registration Number
              </label>
              <input
                name="medical_registration_number"
                required
                value={form.medical_registration_number}
                onChange={handleChange}
                placeholder="MED-REG-2026-01"
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Hospital / Clinic Name</label>
              <input
                name="hospital_name"
                required
                value={form.hospital_name}
                onChange={handleChange}
                placeholder="City Endocrine Center"
                className="input-field"
              />
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium text-slate-700">Years of Experience</label>
              <input
                name="years_of_experience"
                type="number"
                min={0}
                max={70}
                required
                value={form.years_of_experience}
                onChange={handleChange}
                className="input-field"
              />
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
                  I accept the Terms of Service and Academic Prototype Verification Policy, and understand
                  administrator approval is required before viewing patient records.
                </span>
              </label>
            </div>

            <div className="sm:col-span-2">
              <button type="submit" disabled={submitting} className="btn-primary w-full py-3">
                {submitting ? 'Submitting Registration...' : 'Submit Doctor Registration'}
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
