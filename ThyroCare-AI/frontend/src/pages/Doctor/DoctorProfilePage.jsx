import React, { useEffect, useState } from 'react';
import { Calendar, Save, UserCircle } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { AlertBox, LoadingSpinner, StatusBadge } from '../../components/MedicalUI';

export default function DoctorProfilePage() {
  const { refreshSession } = useAuth();
  const [profile, setProfile] = useState(null);
  const [daysInput, setDaysInput] = useState('');
  const [slotsInput, setSlotsInput] = useState('');
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  useEffect(() => {
    api
      .get('/doctor/profile')
      .then((res) => {
        setProfile(res.data);
        setDaysInput((res.data.availability?.days || []).join(', '));
        setSlotsInput((res.data.availability?.slots || []).join(', '));
      })
      .catch((e) => setErr(extractErrorMessage(e)))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setMsg('');
    setErr('');
    try {
      const days = daysInput
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
      const slots = slotsInput
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
      const res = await api.patch('/doctor/profile', {
        full_name: profile.full_name,
        phone: profile.phone,
        hospital_name: profile.hospital_name,
        availability: { days, slots },
      });
      setMsg(res.data.message);
      await refreshSession();
    } catch (e2) {
      setErr(extractErrorMessage(e2));
    }
  };

  if (loading) return <LoadingSpinner label="Loading doctor profile..." />;
  if (!profile) return <AlertBox type="error">{err || 'Profile unavailable'}</AlertBox>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="font-display text-2xl font-bold text-slate-900">Doctor Profile &amp; Availability</h1>
        <StatusBadge status={profile.verification_status} />
      </div>

      {msg && <AlertBox type="success">{msg}</AlertBox>}
      {err && <AlertBox type="error">{err}</AlertBox>}

      <form onSubmit={handleSave} className="clinical-card grid gap-4 p-6 sm:grid-cols-2">
        <div className="flex items-center gap-2 font-display text-lg font-bold text-slate-900 sm:col-span-2">
          <UserCircle className="h-5 w-5 text-teal-600" />
          Clinician Details ({profile.doctor_code})
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">Full Name</label>
          <input
            required
            value={profile.full_name}
            onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
            className="input-field"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">Phone</label>
          <input
            required
            value={profile.phone}
            onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
            className="input-field"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">Hospital / Clinic</label>
          <input
            required
            value={profile.hospital_name}
            onChange={(e) => setProfile({ ...profile, hospital_name: e.target.value })}
            className="input-field"
          />
        </div>
        <div>
          <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
            Medical Reg. Number
          </label>
          <input
            disabled
            value={profile.medical_registration_number}
            className="input-field bg-slate-100 text-slate-500"
          />
        </div>

        <div className="mt-2 flex items-center gap-2 font-display text-base font-bold text-slate-900 sm:col-span-2">
          <Calendar className="h-4 w-4 text-teal-600" />
          Appointment Schedule Configuration
        </div>
        <div>
          <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
            Working Days (comma-separated)
          </label>
          <input value={daysInput} onChange={(e) => setDaysInput(e.target.value)} className="input-field" />
        </div>
        <div>
          <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
            Time Slots (comma-separated)
          </label>
          <input value={slotsInput} onChange={(e) => setSlotsInput(e.target.value)} className="input-field" />
        </div>

        <div className="sm:col-span-2">
          <button type="submit" className="btn-primary">
            <Save className="h-4 w-4" />
            Save Profile &amp; Schedule
          </button>
        </div>
      </form>
    </div>
  );
}
