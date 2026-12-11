import React, { useEffect, useState } from 'react';
import { KeyRound, Save, UserCircle } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { AlertBox, LoadingSpinner } from '../../components/MedicalUI';

export default function PatientProfilePage() {
  const { refreshSession } = useAuth();
  const [profile, setProfile] = useState({
    full_name: '',
    phone: '',
    date_of_birth: '',
    gender: '',
    email: '',
    patient_code: '',
  });
  const [pwForm, setPwForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: '',
  });
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  useEffect(() => {
    api
      .get('/patient/profile')
      .then((res) => setProfile(res.data))
      .catch((e) => setErr(extractErrorMessage(e)))
      .finally(() => setLoading(false));
  }, []);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setMsg('');
    setErr('');
    try {
      const res = await api.patch('/patient/profile', {
        full_name: profile.full_name,
        phone: profile.phone,
        date_of_birth: profile.date_of_birth,
        gender: profile.gender,
      });
      setMsg(res.data.message);
      await refreshSession();
    } catch (e2) {
      setErr(extractErrorMessage(e2));
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    setMsg('');
    setErr('');
    try {
      const res = await api.post('/auth/change-password', pwForm);
      setMsg(res.data.message);
      setPwForm({ current_password: '', new_password: '', confirm_password: '' });
    } catch (e2) {
      setErr(extractErrorMessage(e2));
    }
  };

  if (loading) return <LoadingSpinner label="Loading profile..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-slate-900">Profile &amp; Security</h1>
        <p className="mt-0.5 text-sm text-slate-500">
          Patient ID: <span className="font-mono font-semibold text-teal-700">{profile.patient_code}</span>
        </p>
      </div>

      {msg && <AlertBox type="success">{msg}</AlertBox>}
      {err && <AlertBox type="error">{err}</AlertBox>}

      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={handleSaveProfile} className="clinical-card space-y-4 p-6">
          <div className="flex items-center gap-2 font-display text-lg font-bold text-slate-900">
            <UserCircle className="h-5 w-5 text-teal-600" />
            Personal Information
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">Email</label>
            <input disabled value={profile.email} className="input-field bg-slate-100 text-slate-500" />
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
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
                Date of Birth
              </label>
              <input
                type="date"
                value={profile.date_of_birth || ''}
                onChange={(e) => setProfile({ ...profile, date_of_birth: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">Gender</label>
              <select
                value={profile.gender || 'Female'}
                onChange={(e) => setProfile({ ...profile, gender: e.target.value })}
                className="input-field"
              >
                <option value="Female">Female</option>
                <option value="Male">Male</option>
                <option value="Non-binary">Non-binary</option>
                <option value="Prefer not to say">Prefer not to say</option>
              </select>
            </div>
          </div>
          <button type="submit" className="btn-primary">
            <Save className="h-4 w-4" />
            Save Profile
          </button>
        </form>

        <form onSubmit={handleChangePassword} className="clinical-card space-y-4 p-6">
          <div className="flex items-center gap-2 font-display text-lg font-bold text-slate-900">
            <KeyRound className="h-5 w-5 text-teal-600" />
            Change Password
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
              Current Password
            </label>
            <input
              type="password"
              required
              value={pwForm.current_password}
              onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
              className="input-field"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">New Password</label>
            <input
              type="password"
              required
              value={pwForm.new_password}
              onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
              className="input-field"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
              Confirm New Password
            </label>
            <input
              type="password"
              required
              value={pwForm.confirm_password}
              onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })}
              className="input-field"
            />
          </div>
          <button type="submit" className="btn-secondary">
            Update Password &amp; Rotate Session
          </button>
        </form>
      </div>
    </div>
  );
}
