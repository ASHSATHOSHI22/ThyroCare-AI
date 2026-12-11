import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, ClipboardCheck } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { AlertBox, EmptyState, LoadingSpinner, StatusBadge } from '../../components/MedicalUI';

export default function DoctorReportsPage() {
  const [reports, setReports] = useState([]);
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get('/doctor/reports')
      .then((res) => setReports(res.data.reports || []))
      .catch((err) => setError(extractErrorMessage(err, 'Unable to load authorized reports.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading clinical screening queue..." />;
  if (error) return <AlertBox type="error">{error}</AlertBox>;

  const filtered = reports.filter((r) => {
    if (filter === 'pending') return ['pending_review', 'under_review'].includes(r.review_status);
    if (filter === 'disagreement') return r.model_agreement === false;
    if (filter === 'reviewed') return ['reviewed', 'further_evaluation_recommended'].includes(r.review_status);
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-slate-900">Clinical Screening Reviews</h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Inspect patient-shared ultrasound scans and record verified clinician interpretations.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {[
            { id: 'all', label: 'All' },
            { id: 'pending', label: 'Pending' },
            { id: 'disagreement', label: 'Model Disagreements' },
            { id: 'reviewed', label: 'Reviewed' },
          ].map((tab) => (
            <button
              type="button"
              key={tab.id}
              onClick={() => setFilter(tab.id)}
              className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold transition ${
                filter === tab.id
                  ? 'bg-teal-600 text-white'
                  : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          icon={ClipboardCheck}
          title="No reports match this filter"
          description="Shared reports from authorized patients will appear here."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {filtered.map((r) => (
            <div key={r.id} className="clinical-card flex flex-col justify-between p-5">
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-sm font-bold text-slate-900">{r.report_code}</span>
                  <div className="flex items-center gap-1.5">
                    {r.model_agreement === false && (
                      <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-bold text-rose-700">
                        Disagreement
                      </span>
                    )}
                    <StatusBadge status={r.review_status} />
                  </div>
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  Patient: <strong>{r.patient_name}</strong> ({r.patient_code})
                </p>
                <p className="mt-2.5 text-sm text-slate-700">{r.ai_summary}</p>
              </div>
              <div className="mt-4 flex justify-end border-t border-slate-100 pt-3">
                <Link to={`/doctor/reports/${r.id}`} className="btn-primary px-4 py-1.5 text-xs">
                  Open Clinical Workspace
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
