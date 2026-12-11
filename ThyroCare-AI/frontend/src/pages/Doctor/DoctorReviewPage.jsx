import React, { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Download, Save } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { AlertBox, LoadingSpinner, StatusBadge } from '../../components/MedicalUI';

export default function DoctorReviewPage() {
  const { reportId } = useParams();
  const [report, setReport] = useState(null);
  const [form, setForm] = useState({
    review_status: 'reviewed',
    clinical_observations: '',
    doctor_interpretation: '',
    additional_recommendations: '',
    follow_up_date: '',
    doctor_notes: '',
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadReport = useCallback(async () => {
    try {
      const res = await api.get(`/reports/${reportId}`);
      const r = res.data.report;
      setReport(r);
      setForm({
        review_status: r.review_status === 'pending_review' ? 'reviewed' : r.review_status,
        clinical_observations: r.clinical_observations || '',
        doctor_interpretation: r.doctor_interpretation || '',
        additional_recommendations: r.additional_recommendations || '',
        follow_up_date: r.follow_up_date || '',
        doctor_notes: r.doctor_notes || '',
      });
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load screening report.'));
    } finally {
      setLoading(false);
    }
  }, [reportId]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setSaving(true);
    try {
      const res = await api.post(`/doctor/reports/${reportId}/review`, form);
      setSuccess(res.data.message);
      await loadReport();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to save clinical review.'));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading clinical review workspace..." />;
  if (error && !report) return <AlertBox type="error">{error}</AlertBox>;
  if (!report) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/doctor/reports" className="btn-secondary">
          <ArrowLeft className="h-4 w-4" />
          Back to Queue
        </Link>
        <a href={`/api/v1/reports/${report.id}/download`} download className="btn-secondary">
          <Download className="h-4 w-4" />
          Export Report PDF
        </a>
      </div>

      {error && <AlertBox type="error">{error}</AlertBox>}
      {success && <AlertBox type="success">{success}</AlertBox>}

      {/* Patient & AI Overview */}
      <div className="clinical-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="font-display text-2xl font-bold text-slate-900">{report.report_code}</h1>
              <StatusBadge status={report.review_status} />
            </div>
            <p className="mt-1 text-sm text-slate-600">
              Patient: <strong>{report.patient_name}</strong> ({report.patient_code}) • DOB:{' '}
              {report.patient_dob} • Gender: {report.patient_gender || 'N/A'}
            </p>
          </div>
          {report.model_agreement === false && (
            <span className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-bold text-rose-700">
              YOLOv8 &amp; XGBoost Disagree — Priority Review
            </span>
          )}
        </div>

        <div className="mt-5 grid gap-4 md:grid-cols-2">
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-900">
            <div className="border-b border-slate-800 px-4 py-2 text-xs font-semibold text-slate-200">
              Original Ultrasound
            </div>
            <img src={report.original_image_url} alt="Original" className="h-72 w-full object-contain p-2" />
          </div>
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-900">
            <div className="border-b border-slate-800 px-4 py-2 text-xs font-semibold text-teal-300">
              YOLOv8 Annotated Ultrasound
            </div>
            <img src={report.annotated_image_url} alt="Annotated" className="h-72 w-full object-contain p-2" />
          </div>
        </div>

        <div className="mt-5 grid gap-4 md:grid-cols-3">
          <div className="rounded-xl bg-slate-50 p-4 text-sm">
            <p className="text-xs font-semibold uppercase text-slate-500">YOLOv8 Step 1</p>
            <p className="mt-1 font-bold text-slate-900">
              {report.detection_count === 0
                ? 'No detection'
                : `${report.yolo_prediction === 1 ? 'Malignant' : 'Benign'} (${(
                    (report.yolo_confidence || 0) * 100
                  ).toFixed(1)}%)`}
            </p>
          </div>
          <div className="rounded-xl bg-slate-50 p-4 text-sm">
            <p className="text-xs font-semibold uppercase text-slate-500">XGBoost Step 2</p>
            <p className="mt-1 font-bold text-slate-900">
              {report.xgboost_prediction === null
                ? 'Inconclusive / N/A'
                : report.xgboost_prediction === 1
                ? 'Malignant'
                : 'Benign'}
            </p>
          </div>
          <div className="rounded-xl bg-slate-50 p-4 text-sm">
            <p className="text-xs font-semibold uppercase text-slate-500">AI Summary</p>
            <p className="mt-1 text-xs text-slate-700">{report.ai_summary}</p>
          </div>
        </div>

        {report.symptom_assessments?.length > 0 && (
          <div className="mt-5 rounded-2xl border border-slate-200 bg-slate-50 p-4">
            <p className="text-xs font-bold uppercase text-slate-600">Recent Patient Symptom Checks</p>
            <div className="mt-2 space-y-2">
              {report.symptom_assessments.slice(0, 3).map((s) => (
                <div key={s.id} className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span>
                    <StatusBadge status={s.severity} />{' '}
                    <span className="ml-2 text-slate-700">{(s.selected_symptoms || []).join(', ')}</span>
                  </span>
                  <span className="text-slate-400">{new Date(s.created_at).toLocaleDateString()}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Clinical Review Form */}
      <form onSubmit={handleSave} className="clinical-card space-y-4 p-6">
        <h2 className="font-display text-lg font-bold text-slate-900">Record Clinical Review</h2>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">Review Status</label>
            <select
              value={form.review_status}
              onChange={(e) => setForm({ ...form, review_status: e.target.value })}
              className="input-field"
            >
              <option value="under_review">Under Review</option>
              <option value="reviewed">Reviewed</option>
              <option value="further_evaluation_recommended">Further Evaluation Recommended</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
              Follow-Up Date (Optional)
            </label>
            <input
              type="date"
              value={form.follow_up_date}
              onChange={(e) => setForm({ ...form, follow_up_date: e.target.value })}
              className="input-field"
            />
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
            Clinical Observations (Echogenicity, Margins, Calcifications)
          </label>
          <textarea
            rows={3}
            value={form.clinical_observations}
            onChange={(e) => setForm({ ...form, clinical_observations: e.target.value })}
            placeholder="Describe sonographic characteristics observed..."
            className="input-field"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
            Doctor Interpretation
          </label>
          <textarea
            rows={3}
            value={form.doctor_interpretation}
            onChange={(e) => setForm({ ...form, doctor_interpretation: e.target.value })}
            placeholder="Clinical impression and correlation with AI screening..."
            className="input-field"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
            Additional Recommendations
          </label>
          <textarea
            rows={2}
            value={form.additional_recommendations}
            onChange={(e) => setForm({ ...form, additional_recommendations: e.target.value })}
            placeholder="e.g., Serum TSH, repeat ultrasound, or FNA biopsy evaluation..."
            className="input-field"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
            Internal Clinician Notes
          </label>
          <input
            value={form.doctor_notes}
            onChange={(e) => setForm({ ...form, doctor_notes: e.target.value })}
            placeholder="Optional clinician note"
            className="input-field"
          />
        </div>

        <button type="submit" disabled={saving} className="btn-primary px-6 py-3">
          <Save className="h-4 w-4" />
          {saving ? 'Saving Clinical Review...' : 'Save Clinical Review & Notify Patient'}
        </button>
      </form>

      {/* Revision History */}
      {report.revision_history?.length > 0 && (
        <div className="clinical-card p-6">
          <h3 className="font-display text-base font-bold text-slate-900">Review Revision History</h3>
          <div className="mt-3 space-y-2.5">
            {report.revision_history.map((rev, i) => (
              <div key={i} className="rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-900">
                    Dr. {rev.doctor_name} ({rev.doctor_code}) — {rev.review_status}
                  </span>
                  <span className="text-slate-400">{new Date(rev.timestamp).toLocaleString()}</span>
                </div>
                {rev.doctor_interpretation && (
                  <p className="mt-1 text-slate-600">{rev.doctor_interpretation}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
