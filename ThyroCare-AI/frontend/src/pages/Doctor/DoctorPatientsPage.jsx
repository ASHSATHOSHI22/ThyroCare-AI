import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Users } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { AlertBox, EmptyState, LoadingSpinner, StatusBadge } from '../../components/MedicalUI';

export default function DoctorPatientsPage() {
  const [patients, setPatients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get('/doctor/patients')
      .then((res) => setPatients(res.data.patients || []))
      .catch((err) => setError(extractErrorMessage(err, 'Unable to load authorized patients.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading authorized patients..." />;
  if (error) return <AlertBox type="error">{error}</AlertBox>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-slate-900">Authorized Patients</h1>
        <p className="mt-0.5 text-sm text-slate-500">
          Patients who have granted active access to their thyroid screening reports.
        </p>
      </div>

      {patients.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No authorized patients yet"
          description="Patients appear here once they share a screening report or book an appointment with a report."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {patients.map((p) => (
            <div key={p.patient_id} className="clinical-card p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="text-base font-bold text-slate-900">{p.full_name}</h2>
                  <p className="text-xs text-slate-500">
                    {p.patient_code} • DOB: {p.date_of_birth} • {p.gender || 'N/A'}
                  </p>
                </div>
                <span className="rounded-full bg-teal-50 px-2.5 py-1 text-xs font-semibold text-teal-700">
                  {p.shared_reports_count} shared report(s)
                </span>
              </div>

              {p.symptom_history?.length > 0 && (
                <div className="mt-3 rounded-xl bg-slate-50 p-3 text-xs">
                  <p className="font-semibold text-slate-600">Latest Symptom Check</p>
                  <div className="mt-1 flex items-center gap-2">
                    <StatusBadge status={p.symptom_history[0].severity} />
                    <span className="truncate text-slate-700">
                      {(p.symptom_history[0].selected_symptoms || []).join(', ')}
                    </span>
                  </div>
                </div>
              )}

              <div className="mt-4 flex justify-end">
                <Link to={`/doctor/reports/${p.latest_report_id}`} className="btn-primary px-3.5 py-1.5 text-xs">
                  Inspect Latest Report
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
