import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  Calendar,
  CheckCircle2,
  Clock,
  FileText,
  ScanSearch,
  Stethoscope,
} from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import {
  AlertBox,
  DisclaimerBanner,
  EmptyState,
  LoadingSpinner,
  StatCard,
  StatusBadge,
} from '../../components/MedicalUI';

export default function PatientDashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get('/patient/dashboard')
      .then((res) => setData(res.data))
      .catch((err) => setError(extractErrorMessage(err, 'Failed to load patient dashboard.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading patient dashboard..." />;
  if (error) return <AlertBox type="error">{error}</AlertBox>;

  const { patient, stats, recent_activity, latest_reviewed_report, upcoming_appointments } = data;

  return (
    <div className="space-y-6">
      {/* Header & Quick Actions */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-slate-900">
            Welcome back, {patient.full_name}
          </h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Patient ID: <span className="font-mono font-semibold text-teal-700">{patient.patient_code}</span>
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link to="/patient/ultrasound" className="btn-primary">
            <ScanSearch className="h-4 w-4" />
            New Ultrasound Screening
          </Link>
          <Link to="/patient/symptoms" className="btn-secondary">
            <Activity className="h-4 w-4 text-teal-600" />
            Symptom Checker
          </Link>
          <Link to="/patient/appointments" className="btn-secondary">
            <Calendar className="h-4 w-4 text-teal-600" />
            Book Doctor
          </Link>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total Scans"
          value={stats.total_scans}
          subtitle="Uploaded ultrasounds"
          icon={ScanSearch}
          accent="teal"
        />
        <StatCard
          title="Completed Screenings"
          value={stats.completed_screenings}
          subtitle="Two-step AI analyzed"
          icon={CheckCircle2}
          accent="sky"
        />
        <StatCard
          title="Awaiting Doctor Review"
          value={stats.reports_awaiting_review}
          subtitle="Pending clinician notes"
          icon={Clock}
          accent="amber"
        />
        <StatCard
          title="Upcoming Appointments"
          value={stats.upcoming_appointments}
          subtitle="Requested or confirmed"
          icon={Calendar}
          accent="teal"
        />
      </div>

      {/* Latest Reviewed Report Highlight */}
      {latest_reviewed_report && (
        <div className="clinical-card border-teal-200 bg-gradient-to-r from-teal-50/70 to-white p-5">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <Stethoscope className="h-5 w-5 text-teal-600" />
                <span className="text-xs font-bold uppercase tracking-wider text-teal-700">
                  Latest Clinician-Reviewed Report
                </span>
                <StatusBadge status={latest_reviewed_report.review_status} />
              </div>
              <h2 className="mt-2 text-lg font-bold text-slate-900">
                {latest_reviewed_report.report_code} • Reviewed by Dr. {latest_reviewed_report.doctor_name}
              </h2>
              <p className="mt-1 text-sm text-slate-700">
                {latest_reviewed_report.doctor_interpretation || latest_reviewed_report.clinical_observations}
              </p>
            </div>
            <Link to={`/patient/reports/${latest_reviewed_report.id}`} className="btn-primary shrink-0">
              View Full Report
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      )}

      {/* Main Content Grid */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-display text-lg font-bold text-slate-900">Recent Screening Reports</h2>
            <Link to="/patient/reports" className="text-sm font-semibold text-teal-600 hover:underline">
              View all
            </Link>
          </div>
          {recent_activity.length === 0 ? (
            <EmptyState
              icon={FileText}
              title="No ultrasound screenings yet"
              description="Upload a thyroid ultrasound image to generate your first two-step AI screening report."
              action={
                <Link to="/patient/ultrasound" className="btn-primary">
                  Upload Ultrasound Scan
                </Link>
              }
            />
          ) : (
            <div className="clinical-card overflow-hidden">
              <div className="divide-y divide-slate-100">
                {recent_activity.map((rep) => (
                  <Link
                    key={rep.id}
                    to={`/patient/reports/${rep.id}`}
                    className="flex flex-wrap items-center justify-between gap-3 px-5 py-4 transition hover:bg-slate-50"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-sm font-bold text-slate-900">{rep.report_code}</span>
                        <StatusBadge status={rep.review_status} />
                      </div>
                      <p className="mt-1 text-xs text-slate-500">
                        {rep.detection_count === 0
                          ? 'No nodule detected by AI model'
                          : `${rep.detection_count} nodule(s) • XGBoost: ${
                              rep.xgboost_prediction === 1 ? 'Malignant' : 'Benign'
                            }`}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-slate-400">
                        {rep.created_at ? new Date(rep.created_at).toLocaleDateString() : ''}
                      </p>
                      <span className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-teal-600">
                        Inspect <ArrowRight className="h-3.5 w-3.5" />
                      </span>
                    </div>
                  </Link>
                ))}
              </div>
            </div>
          )}
        </div>

        <div>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-display text-lg font-bold text-slate-900">Upcoming Appointments</h2>
            <Link to="/patient/appointments" className="text-sm font-semibold text-teal-600 hover:underline">
              Manage
            </Link>
          </div>
          {upcoming_appointments.length === 0 ? (
            <EmptyState
              icon={Calendar}
              title="No upcoming visits"
              description="Browse verified endocrinologists & radiologists to schedule a review."
            />
          ) : (
            <div className="clinical-card divide-y divide-slate-100">
              {upcoming_appointments.map((appt) => (
                <div key={appt.id} className="p-4">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold text-slate-900">Dr. {appt.doctor_name}</p>
                    <StatusBadge status={appt.status} />
                  </div>
                  <p className="text-xs text-slate-500">{appt.specialization}</p>
                  <p className="mt-2 text-xs font-medium text-teal-700">
                    {appt.appointment_date} at {appt.appointment_time}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <DisclaimerBanner compact />
    </div>
  );
}
