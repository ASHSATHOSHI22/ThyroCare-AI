import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, KeyRound, ShieldCheck, Stethoscope, XCircle } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { AlertBox, StatusBadge } from '../../components/MedicalUI';

export default function AdminVerificationPage() {
  const [adminKey, setAdminKey] = useState('');
  const [doctors, setDoctors] = useState([]);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);

  const loadDoctors = async (e) => {
    if (e) e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.get('/admin/doctors', {
        headers: adminKey ? { 'X-Admin-Verification-Key': adminKey.trim() } : {},
      });
      setDoctors(res.data.doctors || []);
      setNotice(res.data.prototype_notice || '');
      setLoaded(true);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load doctor accounts.'));
    } finally {
      setLoading(false);
    }
  };

  const updateStatus = async (doctorId, status) => {
    setError('');
    try {
      await api.post(
        `/admin/doctors/${doctorId}/verify`,
        { verification_status: status },
        { headers: adminKey ? { 'X-Admin-Verification-Key': adminKey.trim() } : {} }
      );
      await loadDoctors();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update doctor status.'));
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-10">
      <div className="mx-auto max-w-5xl">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link to="/landing" className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-600 text-white">
              <Stethoscope className="h-5 w-5" />
            </Link>
            <div>
              <h1 className="font-display text-2xl font-bold text-slate-900">
                Prototype Admin — Doctor Verification
              </h1>
              <p className="text-sm text-slate-500">
                Approve or reject pending clinician accounts for local testing.
              </p>
            </div>
          </div>
          <Link to="/login" className="btn-secondary">
            Go to Sign In
          </Link>
        </div>

        <div className="clinical-card p-6">
          <form onSubmit={loadDoctors} className="flex flex-wrap items-end gap-3">
            <div className="min-w-[260px] flex-1">
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wider text-slate-500">
                Admin Verification Key (from backend .env ADMIN_VERIFICATION_KEY)
              </label>
              <div className="relative">
                <KeyRound className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
                <input
                  type="password"
                  value={adminKey}
                  onChange={(e) => setAdminKey(e.target.value)}
                  placeholder="Enter admin verification key from backend .env"
                  className="input-field pl-9"
                />
              </div>
            </div>
            <button type="submit" disabled={loading} className="btn-primary">
              <ShieldCheck className="h-4 w-4" />
              {loading ? 'Loading...' : 'Load Doctor Queue'}
            </button>
          </form>

          {notice && (
            <div className="mt-4">
              <AlertBox type="info">{notice}</AlertBox>
            </div>
          )}

          {error && (
            <div className="mt-4">
              <AlertBox type="error">{error}</AlertBox>
            </div>
          )}

          {loaded && (
            <div className="mt-6 overflow-x-auto">
              {doctors.length === 0 ? (
                <p className="py-8 text-center text-sm text-slate-500">No doctors registered yet.</p>
              ) : (
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="px-4 py-3">Doctor</th>
                      <th className="px-4 py-3">Credentials</th>
                      <th className="px-4 py-3">Reg. No.</th>
                      <th className="px-4 py-3">Status</th>
                      <th className="px-4 py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {doctors.map((d) => (
                      <tr key={d.id} className="hover:bg-slate-50/70">
                        <td className="px-4 py-3">
                          <p className="font-semibold text-slate-900">{d.full_name}</p>
                          <p className="text-xs text-slate-500">
                            {d.doctor_code} • {d.email}
                          </p>
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-700">
                          <p className="font-medium">{d.qualification}</p>
                          <p className="text-slate-500">
                            {d.specialization} • {d.hospital_name}
                          </p>
                        </td>
                        <td className="px-4 py-3 font-mono text-xs text-slate-700">
                          {d.medical_registration_number}
                        </td>
                        <td className="px-4 py-3">
                          <StatusBadge status={d.verification_status} />
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="inline-flex gap-2">
                            <button
                              type="button"
                              onClick={() => updateStatus(d.id, 'verified')}
                              className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                            >
                              <CheckCircle2 className="h-3.5 w-3.5" />
                              Verify
                            </button>
                            <button
                              type="button"
                              onClick={() => updateStatus(d.id, 'rejected')}
                              className="inline-flex items-center gap-1 rounded-lg bg-red-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-red-700"
                            >
                              <XCircle className="h-3.5 w-3.5" />
                              Reject
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
