import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Activity, Calendar, FileText } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { AlertBox, LoadingSpinner, StatusBadge } from '../../components/MedicalUI';

export default function MedicalHistoryPage() {
  const [history, setHistory] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get('/patient/history')
      .then((res) => setHistory(res.data))
      .catch((err) => setError(extractErrorMessage(err, 'Failed to load medical history.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading medical history..." />;
  if (error) return <AlertBox type="error">{error}</AlertBox>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-slate-900">Medical History Timeline</h1>
        <p className="mt-0.5 text-sm text-slate-500">
          Consolidated view of your ultrasound screening reports, symptom checks, and appointments.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="clinical-card p-5">
          <div className="mb-3 flex items-center gap-2 font-display text-base font-bold text-slate-900">
            <FileText className="h-4 w-4 text-teal-600" />
            Screening Reports ({history.reports.length})
          </div>
          <div className="space-y-3">
            {history.reports.map((r) => (
              <Link
                key={r.id}
                to={`/patient/reports/${r.id}`}
                className="block rounded-xl border border-slate-100 bg-slate-50 p-3 hover:border-teal-300"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold">{r.report_code}</span>
                  <StatusBadge status={r.review_status} />
                </div>
                <p className="mt-1 text-xs text-slate-600">{r.ai_summary}</p>
              </Link>
            ))}
            {history.reports.length === 0 && <p className="text-xs text-slate-400">No reports recorded.</p>}
          </div>
        </div>

        <div className="clinical-card p-5">
          <div className="mb-3 flex items-center gap-2 font-display text-base font-bold text-slate-900">
            <Activity className="h-4 w-4 text-teal-600" />
            Symptom Assessments ({history.symptom_assessments.length})
          </div>
          <div className="space-y-3">
            {history.symptom_assessments.map((s) => (
              <div key={s.id} className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                <div className="flex items-center justify-between">
                  <StatusBadge status={s.severity} />
                  <span className="text-[11px] text-slate-400">
                    {new Date(s.created_at).toLocaleDateString()}
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-slate-700">{(s.selected_symptoms || []).join(', ')}</p>
              </div>
            ))}
            {history.symptom_assessments.length === 0 && (
              <p className="text-xs text-slate-400">No symptom checks recorded.</p>
            )}
          </div>
        </div>

        <div className="clinical-card p-5">
          <div className="mb-3 flex items-center gap-2 font-display text-base font-bold text-slate-900">
            <Calendar className="h-4 w-4 text-teal-600" />
            Appointments ({history.appointments.length})
          </div>
          <div className="space-y-3">
            {history.appointments.map((a) => (
              <div key={a.id} className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-900">Dr. {a.doctor_name}</span>
                  <StatusBadge status={a.status} />
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {a.appointment_date} at {a.appointment_time}
                </p>
              </div>
            ))}
            {history.appointments.length === 0 && (
              <p className="text-xs text-slate-400">No appointments recorded.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
