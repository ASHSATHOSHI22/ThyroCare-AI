import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Download,
  Share2,
  Trash2,
  UserMinus,
} from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import {
  AlertBox,
  DisclaimerBanner,
  LoadingSpinner,
  StatusBadge,
} from '../../components/MedicalUI';

export default function ReportDetailPage() {
  const { reportId } = useParams();
  const navigate = useNavigate();
  const [report, setReport] = useState(null);
  const [doctors, setDoctors] = useState([]);
  const [selectedDoctorId, setSelectedDoctorId] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [feedback, setFeedback] = useState('');

  const loadData = useCallback(async () => {
    try {
      const [repRes, docRes] = await Promise.all([
        api.get(`/reports/${reportId}`),
        api.get('/doctors'),
      ]);
      setReport(repRes.data.report);
      const docList = docRes.data.doctors || [];
      setDoctors(docList);
      if (docList.length > 0 && !selectedDoctorId) {
        setSelectedDoctorId(String(docList[0].id));
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load screening report.'));
    } finally {
      setLoading(false);
    }
  }, [reportId, selectedDoctorId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleShare = async (e) => {
    e.preventDefault();
    if (!selectedDoctorId) return;
    setError('');
    setFeedback('');
    try {
      const res = await api.post(`/reports/${reportId}/share`, {
        doctor_id: Number(selectedDoctorId),
      });
      setFeedback(res.data.message);
      await loadData();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to share report.'));
    }
  };

  const handleRevoke = async (doctorId) => {
    setError('');
    setFeedback('');
    try {
      const res = await api.delete(`/reports/${reportId}/share/${doctorId}`);
      setFeedback(res.data.message);
      await loadData();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to revoke access.'));
    }
  };

  const handleDeleteScan = async () => {
    if (!report?.scan_id) return;
    if (!window.confirm('Delete this ultrasound scan, images, and screening report permanently?')) return;
    try {
      await api.delete(`/patient/scans/${report.scan_id}`);
      navigate('/patient/reports');
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to delete scan.'));
    }
  };

  if (loading) return <LoadingSpinner label="Loading screening report..." />;
  if (error && !report) return <AlertBox type="error">{error}</AlertBox>;
  if (!report) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/patient/reports" className="btn-secondary">
          <ArrowLeft className="h-4 w-4" />
          Back to Reports
        </Link>
        <div className="flex flex-wrap gap-2">
          <a href={`/api/v1/reports/${report.id}/download`} download className="btn-primary">
            <Download className="h-4 w-4" />
            Download PDF Report
          </a>
          <button type="button" onClick={handleDeleteScan} className="btn-danger">
            <Trash2 className="h-4 w-4" />
            Delete Scan
          </button>
        </div>
      </div>

      {error && <AlertBox type="error">{error}</AlertBox>}
      {feedback && <AlertBox type="success">{feedback}</AlertBox>}

      {/* Report Header */}
      <div className="clinical-card p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
          <div>
            <div className="flex items-center gap-2.5">
              <h1 className="font-display text-2xl font-bold text-slate-900">{report.report_code}</h1>
              <StatusBadge status={report.review_status} />
            </div>
            <p className="mt-1 text-xs text-slate-500">
              Scan {report.scan_code} • {report.created_at_display} • {report.model_version}
            </p>
          </div>
          <div className="text-right text-xs text-slate-600">
            <p>
              Patient: <strong>{report.patient_name}</strong> ({report.patient_code})
            </p>
            <p>Processing Time: {report.processing_duration?.toFixed(3)}s</p>
          </div>
        </div>

        {/* Side-by-side images */}
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-900">
            <div className="border-b border-slate-800 px-4 py-2 text-xs font-semibold text-slate-200">
              Original Ultrasound
            </div>
            <img src={report.original_image_url} alt="Original ultrasound" className="h-72 w-full object-contain p-2" />
          </div>
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-900">
            <div className="border-b border-slate-800 px-4 py-2 text-xs font-semibold text-teal-300">
              YOLOv8 Annotated Image
            </div>
            <img src={report.annotated_image_url} alt="Annotated ultrasound" className="h-72 w-full object-contain p-2" />
          </div>
        </div>

        {/* AI Findings */}
        <div className="mt-6 grid gap-4 md:grid-cols-3">
          <div className="rounded-xl bg-slate-50 p-4">
            <p className="text-xs font-semibold uppercase text-slate-500">YOLOv8 Detection</p>
            <p className="mt-1 text-lg font-bold text-slate-900">
              {report.detection_count === 0
                ? 'No nodule detected'
                : `${report.yolo_prediction === 1 ? 'Malignant' : 'Benign'} (${(
                    (report.yolo_confidence || 0) * 100
                  ).toFixed(1)}%)`}
            </p>
          </div>
          <div className="rounded-xl bg-slate-50 p-4">
            <p className="text-xs font-semibold uppercase text-slate-500">XGBoost Classification</p>
            <p className="mt-1 text-lg font-bold text-slate-900">
              {report.detection_count === 0 || report.xgboost_prediction === null
                ? 'Inconclusive / N/A'
                : report.xgboost_prediction === 1
                ? 'Malignant'
                : 'Benign'}
            </p>
            {report.benign_probability !== null && (
              <p className="text-xs text-slate-500">
                Benign {(report.benign_probability * 100).toFixed(1)}% • Malignant{' '}
                {(report.malignant_probability * 100).toFixed(1)}%
              </p>
            )}
          </div>
          <div className="rounded-xl bg-slate-50 p-4">
            <p className="text-xs font-semibold uppercase text-slate-500">Model Agreement</p>
            <p className="mt-1 text-lg font-bold text-slate-900">
              {report.model_agreement === null
                ? 'Not Applicable'
                : report.model_agreement
                ? 'Models Agree'
                : 'Models Disagree'}
            </p>
          </div>
        </div>

        <p className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-700">
          <strong>AI Summary:</strong> {report.ai_summary}
        </p>
      </div>

      {/* Doctor Clinical Review Section */}
      <div className="clinical-card p-6">
        <h2 className="font-display text-lg font-bold text-slate-900">Doctor Clinical Observations</h2>
        {report.clinical_observations || report.doctor_interpretation ? (
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <p className="text-xs font-semibold uppercase text-slate-500">Reviewing Clinician</p>
              <p className="mt-1 text-sm font-medium text-slate-900">
                Dr. {report.doctor_name} ({report.doctor_code}) • {report.reviewed_at_display}
              </p>
            </div>
            <div>
              <p className="text-xs font-semibold uppercase text-slate-500">Follow-up Date</p>
              <p className="mt-1 text-sm font-medium text-slate-900">{report.follow_up_date || 'Not set'}</p>
            </div>
            <div className="sm:col-span-2">
              <p className="text-xs font-semibold uppercase text-slate-500">Clinical Observations</p>
              <p className="mt-1 text-sm text-slate-700">{report.clinical_observations || '—'}</p>
            </div>
            <div className="sm:col-span-2">
              <p className="text-xs font-semibold uppercase text-slate-500">Doctor Interpretation</p>
              <p className="mt-1 text-sm text-slate-700">{report.doctor_interpretation || '—'}</p>
            </div>
            {report.additional_recommendations && (
              <div className="sm:col-span-2">
                <p className="text-xs font-semibold uppercase text-slate-500">Recommendations</p>
                <p className="mt-1 text-sm text-slate-700">{report.additional_recommendations}</p>
              </div>
            )}
          </div>
        ) : (
          <p className="mt-2 text-sm text-slate-500">
            Not yet reviewed by a verified doctor. Share this report below to request clinician feedback.
          </p>
        )}
      </div>

      {/* Explicit Patient-to-Doctor Sharing */}
      <div className="clinical-card p-6">
        <h2 className="font-display text-lg font-bold text-slate-900">
          Share Report with a Verified Doctor
        </h2>
        <p className="mt-1 text-xs text-slate-500">
          Doctors can only access reports you explicitly share with them. You may revoke access anytime.
        </p>

        {doctors.length === 0 ? (
          <p className="mt-3 text-sm text-amber-700">
            No verified doctors are currently available. Register &amp; verify a doctor via Prototype Admin to
            test clinical sharing.
          </p>
        ) : (
          <form onSubmit={handleShare} className="mt-4 flex flex-wrap items-center gap-3">
            <select
              value={selectedDoctorId}
              onChange={(e) => setSelectedDoctorId(e.target.value)}
              className="input-field max-w-md"
            >
              {doctors.map((d) => (
                <option key={d.id} value={d.id}>
                  Dr. {d.full_name} — {d.specialization} ({d.hospital_name})
                </option>
              ))}
            </select>
            <button type="submit" className="btn-primary">
              <Share2 className="h-4 w-4" />
              Grant Report Access
            </button>
          </form>
        )}

        {report.shared_with?.length > 0 && (
          <div className="mt-4 space-y-2">
            <p className="text-xs font-semibold uppercase text-slate-500">Active Sharing Permissions</p>
            {report.shared_with.map((s) => (
              <div
                key={s.doctor_id}
                className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm"
              >
                <span>
                  Dr. <strong>{s.doctor_name}</strong>{' '}
                  <span className="text-xs text-slate-400">
                    (shared {s.granted_at ? new Date(s.granted_at).toLocaleDateString() : ''})
                  </span>
                </span>
                <button
                  type="button"
                  onClick={() => handleRevoke(s.doctor_id)}
                  className="inline-flex items-center gap-1 text-xs font-semibold text-red-600 hover:underline"
                >
                  <UserMinus className="h-3.5 w-3.5" />
                  Revoke Access
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <DisclaimerBanner text={report.disclaimer} />
    </div>
  );
}
