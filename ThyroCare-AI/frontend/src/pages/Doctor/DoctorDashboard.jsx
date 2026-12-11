import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  ShieldAlert,
  Users,
} from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import {
  AlertBox,
  EmptyState,
  LoadingSpinner,
  StatCard,
  StatusBadge,
} from '../../components/MedicalUI';

export default function DoctorDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get('/doctor/dashboard')
      .then((res) => setData(res.data))
      .catch((err) => setError(extractErrorMessage(err, 'Failed to load doctor dashboard.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading clinical dashboard..." />;
  if (error) return <AlertBox type="error">{error}</AlertBox>;

  const { doctor, stats, recent_activity, upcoming_appointments } = data;
  const isVerified = doctor.verification_status === 'verified';

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="font-display text-2xl font-bold text-slate-900">Dr. {doctor.full_name}</h1>
            <StatusBadge status={doctor.verification_status} />
          </div>
          <p className="mt-0.5 text-sm text-slate-500">
            {doctor.doctor_code} • {doctor.specialization} • {doctor.hospital_name}
          </p>
        </div>
        {isVerified && (
          <div className="flex gap-2.5">
            <Link to="/doctor/reports" className="btn-primary">
              <ClipboardCheck className="h-4 w-4" />
              Review Cases
            </Link>
            <Link to="/doctor/appointments" className="btn-secondary">
              <Calendar className="h-4 w-4" />
              Appointments
            </Link>
          </div>
        )}
      </div>

      {!isVerified && (
        <AlertBox type="warning" title="Verification Required for Clinical Access">
          Your doctor account status is currently <strong>{doctor.verification_status}</strong>. For patient
          privacy and safety, access to patient ultrasound scans, reports, and appointments is blocked until
          an administrator verifies your credentials.{' '}
          <Link to="/admin/verify-doctors" className="font-bold underline">
            Open Prototype Admin Verification
          </Link>
        </AlertBox>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard title="Authorized Patients" value={stats.assigned_patients} icon={Users} accent="teal" />
        <StatCard title="Pending Reviews" value={stats.pending_reviews} icon={Clock} accent="amber" />
        <StatCard title="Reviewed Cases" value={stats.reviewed_cases} icon={CheckCircle2} accent="sky" />
        <StatCard
          title="Model Disagreements"
          value={stats.disagreement_cases}
          icon={AlertTriangle}
          accent="rose"
        />
        <StatCard title="Appointments" value={stats.upcoming_appointments} icon={Calendar} accent="teal" />
      </div>

      {isVerified && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="font-display text-lg font-bold text-slate-900">
                Patient-Shared Screening Queue
              </h2>
              <Link to="/doctor/reports" className="text-sm font-semibold text-teal-600 hover:underline">
                View all
              </Link>
            </div>
            {recent_activity.length === 0 ? (
              <EmptyState
                icon={ShieldAlert}
                title="No shared reports yet"
                description="Patients explicitly share their ultrasound reports with you before they appear in your clinical queue."
              />
            ) : (
              <div className="clinical-card divide-y divide-slate-100">
                {recent_activity.map((r) => (
                  <Link
                    key={r.id}
                    to={`/doctor/reports/${r.id}`}
                    className="flex flex-wrap items-center justify-between gap-3 px-5 py-4 hover:bg-slate-50"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-sm font-bold text-slate-900">{r.report_code}</span>
                        <StatusBadge status={r.review_status} />
                        {r.model_agreement === false && (
                          <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-bold text-rose-700">
                            Model Disagreement
                          </span>
                        )}
                      </div>
                      <p className="mt-1 text-xs text-slate-500">
                        Patient: {r.patient_name} ({r.patient_code}) • {r.detection_count} nodule(s)
                      </p>
                    </div>
                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-teal-600">
                      Open Review <ArrowRight className="h-3.5 w-3.5" />
                    </span>
                  </Link>
                ))}
              </div>
            )}
          </div>

          <div>
            <div className="mb-3 flex items-center justify-between">
              <h2 className="font-display text-lg font-bold text-slate-900">Upcoming Visits</h2>
              <Link to="/doctor/appointments" className="text-sm font-semibold text-teal-600 hover:underline">
                Manage
              </Link>
            </div>
            {!upcoming_appointments || upcoming_appointments.length === 0 ? (
              <EmptyState icon={Calendar} title="No upcoming visits" description="Schedule is clear." />
            ) : (
              <div className="clinical-card divide-y divide-slate-100">
                {upcoming_appointments.map((a) => (
                  <div key={a.id} className="p-4">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-semibold text-slate-900">{a.patient_name}</p>
                      <StatusBadge status={a.status} />
                    </div>
                    <p className="mt-1 text-xs font-medium text-teal-700">
                      {a.appointment_date} at {a.appointment_time}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
