import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  CheckCircle2,
  Cpu,
  Download,
  FileCheck2,
  ImagePlus,
  Loader2,
  ScanSearch,
  ShieldCheck,
} from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { AlertBox, DisclaimerBanner, StatusBadge } from '../../components/MedicalUI';

const STAGES = [
  { key: 'validating_image', label: 'Validating Ultrasound Image' },
  { key: 'running_yolo_detection', label: 'Running YOLOv8n Nodule Detection (CPU)' },
  { key: 'extracting_roi_features', label: 'Extracting 23 ROI & Geometry Features' },
  { key: 'running_xgboost_classification', label: 'Running XGBoost Verification' },
  { key: 'generating_screening_report', label: 'Generating Annotated Scan & Report' },
];

export default function UltrasoundUploadPage() {
  const [modelStatus, setModelStatus] = useState(null);
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [consent, setConsent] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [stageIndex, setStageIndex] = useState(-1);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);

  useEffect(() => {
    api
      .get('/models/status')
      .then((res) => setModelStatus(res.data))
      .catch(() => setModelStatus({ ready: false, errors: ['Unable to verify ML model status.'] }));
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFileSelect = (selected) => {
    setError('');
    setResult(null);
    if (!selected) return;
    const ext = selected.name.split('.').pop()?.toLowerCase();
    if (!['jpg', 'jpeg', 'png'].includes(ext || '')) {
      setError('Unsupported file type. Please upload a JPG, JPEG, or PNG ultrasound image.');
      return;
    }
    if (selected.size > 10 * 1024 * 1024) {
      setError('Image exceeds the 10 MB maximum file size limit.');
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(selected);
    setPreviewUrl(URL.createObjectURL(selected));
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Please select a thyroid ultrasound image first.');
      return;
    }
    if (!consent) {
      setError('Please confirm patient screening consent before running AI analysis.');
      return;
    }

    setError('');
    setSubmitting(true);
    setResult(null);
    setStageIndex(0);

    const timer = setInterval(() => {
      setStageIndex((idx) => (idx < STAGES.length - 1 ? idx + 1 : idx));
    }, 450);

    try {
      const formData = new FormData();
      formData.append('image', file);
      formData.append('consent', 'true');

      const res = await api.post('/scans/analyze', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setStageIndex(STAGES.length - 1);
      setResult(res.data);
    } catch (err) {
      setError(extractErrorMessage(err, 'Ultrasound analysis failed.'));
      setStageIndex(-1);
    } finally {
      clearInterval(timer);
      setSubmitting(false);
    }
  };

  const modelsReady = modelStatus?.ready === true;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-slate-900">
            Thyroid Ultrasound AI Screening
          </h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Two-step YOLOv8n detection + 23-feature XGBoost benign/malignant verification
          </p>
        </div>
        {modelStatus && (
          <div
            className={`inline-flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-semibold ${
              modelsReady
                ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                : 'border-red-200 bg-red-50 text-red-800'
            }`}
          >
            <Cpu className="h-4 w-4" />
            {modelsReady
              ? `Models Ready (${modelStatus.device?.toUpperCase()}) • 23 Features`
              : 'Inference Disabled (Missing/Invalid Models)'}
          </div>
        )}
      </div>

      {modelStatus && !modelsReady && (
        <AlertBox type="error" title="ML Inference Unavailable">
          {modelStatus.errors?.join(' ') || 'Required ML artifacts are missing on the server.'}
        </AlertBox>
      )}

      {error && <AlertBox type="error">{error}</AlertBox>}

      {/* Upload Form */}
      <form onSubmit={handleAnalyze} className="clinical-card p-6">
        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            handleFileSelect(e.dataTransfer.files?.[0]);
          }}
          className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50/70 px-6 py-10 text-center transition hover:border-teal-400"
        >
          {previewUrl ? (
            <div className="space-y-3">
              <img
                src={previewUrl}
                alt="Selected ultrasound preview"
                className="mx-auto max-h-64 rounded-xl border border-slate-200 object-contain shadow-sm"
              />
              <p className="text-xs font-medium text-slate-600">
                {file?.name} ({Math.round((file?.size || 0) / 1024)} KB)
              </p>
              <label className="btn-secondary cursor-pointer text-xs">
                Choose Different Image
                <input
                  type="file"
                  accept=".jpg,.jpeg,.png,image/jpeg,image/png"
                  onChange={(e) => handleFileSelect(e.target.files?.[0])}
                  className="hidden"
                />
              </label>
            </div>
          ) : (
            <>
              <div className="mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-teal-50 text-teal-600">
                <ImagePlus className="h-7 w-7" />
              </div>
              <p className="text-sm font-semibold text-slate-800">
                Drag and drop a thyroid ultrasound image here
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Accepted formats: JPG, JPEG, PNG • Max 10 MB • Stored privately
              </p>
              <label className="btn-primary mt-4 cursor-pointer">
                Select Ultrasound Image
                <input
                  type="file"
                  accept=".jpg,.jpeg,.png,image/jpeg,image/png"
                  onChange={(e) => handleFileSelect(e.target.files?.[0])}
                  className="hidden"
                />
              </label>
            </>
          )}
        </div>

        <div className="mt-5 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <label className="flex items-start gap-2.5 text-xs leading-relaxed text-slate-600">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-slate-300 text-teal-600 focus:ring-teal-500"
            />
            <span>
              I consent to automated AI screening of this ultrasound image and understand it is not a medical
              diagnosis.
            </span>
          </label>

          <button
            type="submit"
            disabled={submitting || !modelsReady || !file}
            className="btn-primary shrink-0 px-6 py-3"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Analyzing Ultrasound...
              </>
            ) : (
              <>
                <ScanSearch className="h-4 w-4" />
                Run Two-Step AI Screening
              </>
            )}
          </button>
        </div>

        {/* Live Stage Progress */}
        {submitting && (
          <div className="mt-6 rounded-2xl border border-teal-100 bg-teal-50/50 p-4">
            <p className="mb-3 text-xs font-bold uppercase tracking-wider text-teal-800">
              Pipeline Execution Stages
            </p>
            <div className="grid gap-2 sm:grid-cols-5">
              {STAGES.map((st, idx) => {
                const done = idx < stageIndex;
                const active = idx === stageIndex;
                return (
                  <div
                    key={st.key}
                    className={`rounded-xl border p-2.5 text-xs ${
                      active
                        ? 'border-teal-400 bg-white font-semibold text-teal-800 shadow-sm'
                        : done
                        ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                        : 'border-slate-200 bg-white/60 text-slate-400'
                    }`}
                  >
                    <div className="flex items-center gap-1.5">
                      {done ? (
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                      ) : active ? (
                        <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin text-teal-600" />
                      ) : (
                        <span className="h-2 w-2 rounded-full bg-slate-300" />
                      )}
                      <span>{st.label}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </form>

      {/* Screening Result */}
      {result && (
        <div className="space-y-6">
          <div className="clinical-card p-6">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-4">
              <div>
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-5 w-5 text-teal-600" />
                  <h2 className="font-display text-xl font-bold text-slate-900">
                    Screening Result • {result.scan_code}
                  </h2>
                  <StatusBadge status={result.review_status} />
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  Report {result.report_code} • {result.model_version} • Processed in{' '}
                  {result.processing_duration}s ({result.image_dimensions?.width}×
                  {result.image_dimensions?.height}px)
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <a
                  href={`/api/v1/reports/${result.report_id}/download`}
                  className="btn-secondary"
                  download
                >
                  <Download className="h-4 w-4" />
                  Download PDF
                </a>
                <Link to={`/patient/reports/${result.report_id}`} className="btn-primary">
                  <FileCheck2 className="h-4 w-4" />
                  Open Report &amp; Share with Doctor
                </Link>
              </div>
            </div>

            {result.detection_count === 0 ? (
              <div className="mt-5">
                <AlertBox type="info" title="No Nodule Detected by AI Model">
                  YOLOv8 detected 0 bounding boxes at confidence threshold 0.1. Because no region of interest
                  was localized, XGBoost nodule classification is marked{' '}
                  <strong>Inconclusive / Not Applicable</strong>. Clinical review by a physician is still
                  recommended if symptoms or prior findings exist.
                </AlertBox>
              </div>
            ) : (
              <div className="mt-5 grid gap-4 md:grid-cols-3">
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <p className="text-xs font-semibold uppercase text-slate-500">Step 1: YOLOv8 Detection</p>
                  <p className="mt-1 text-xl font-bold text-slate-900">
                    {result.yolo_label} ({(result.yolo_confidence * 100).toFixed(1)}%)
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    {result.detection_count} nodule region(s) detected
                  </p>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <p className="text-xs font-semibold uppercase text-slate-500">
                    Step 2: XGBoost Verification
                  </p>
                  <p
                    className={`mt-1 text-xl font-bold ${
                      result.xgboost_prediction === 1 ? 'text-rose-600' : 'text-teal-700'
                    }`}
                  >
                    {result.xgboost_label}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Benign: {(result.benign_probability * 100).toFixed(1)}% • Malignant:{' '}
                    {(result.malignant_probability * 100).toFixed(1)}% (raw scores)
                  </p>
                </div>

                <div
                  className={`rounded-2xl border p-4 ${
                    result.model_agreement
                      ? 'border-emerald-200 bg-emerald-50/70'
                      : 'border-amber-200 bg-amber-50'
                  }`}
                >
                  <p className="text-xs font-semibold uppercase text-slate-600">Model Agreement</p>
                  <p className="mt-1 flex items-center gap-1.5 text-lg font-bold text-slate-900">
                    {result.model_agreement ? (
                      <>
                        <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                        Models Agree
                      </>
                    ) : (
                      <>
                        <AlertCircle className="h-5 w-5 text-amber-600" />
                        Models Disagree
                      </>
                    )}
                  </p>
                  <p className="mt-1 text-xs text-slate-600">
                    {result.model_agreement
                      ? 'YOLOv8 and XGBoost align on primary classification.'
                      : 'Disagreement flagged — share with a verified doctor for clinical review.'}
                  </p>
                </div>
              </div>
            )}

            {/* Side-by-Side Images */}
            <div className="mt-6 grid gap-5 md:grid-cols-2">
              <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-900">
                <div className="border-b border-slate-800 px-4 py-2 text-xs font-semibold text-slate-200">
                  Original Ultrasound Image
                </div>
                <img
                  src={result.original_image_url}
                  alt="Original thyroid ultrasound"
                  className="h-72 w-full object-contain p-2"
                />
              </div>

              <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-900">
                <div className="border-b border-slate-800 px-4 py-2 text-xs font-semibold text-teal-300">
                  YOLOv8 Annotated Detections
                </div>
                <img
                  src={result.annotated_image_url}
                  alt="Annotated thyroid ultrasound"
                  className="h-72 w-full object-contain p-2"
                />
              </div>
            </div>

            {/* Bounding Boxes Table */}
            {result.detections?.length > 0 && (
              <div className="mt-6 overflow-x-auto">
                <h3 className="mb-2 text-sm font-bold text-slate-900">
                  Detected Bounding Boxes (Original Image Coordinates)
                </h3>
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 bg-slate-50 text-slate-500">
                    <tr>
                      <th className="px-3 py-2">#</th>
                      <th className="px-3 py-2">Role</th>
                      <th className="px-3 py-2">YOLO Class</th>
                      <th className="px-3 py-2">Confidence</th>
                      <th className="px-3 py-2">Box (xmin, ymin, xmax, ymax)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {result.detections.map((d, idx) => (
                      <tr key={d.id || idx}>
                        <td className="px-3 py-2">{idx + 1}</td>
                        <td className="px-3 py-2 font-medium">
                          {d.is_primary_detection ? 'Primary (XGBoost ROI)' : 'Secondary'}
                        </td>
                        <td className="px-3 py-2">{d.class_label}</td>
                        <td className="px-3 py-2">{(d.yolo_confidence * 100).toFixed(1)}%</td>
                        <td className="px-3 py-2 font-mono">
                          ({d.bbox.xmin}, {d.bbox.ymin}, {d.bbox.xmax}, {d.bbox.ymax})
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <DisclaimerBanner text={result.disclaimer} />
        </div>
      )}
    </div>
  );
}
