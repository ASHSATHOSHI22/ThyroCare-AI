import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft, Cpu, ShieldCheck } from 'lucide-react';
import api from '../../services/api';
import { DisclaimerBanner, LoadingSpinner } from '../../components/MedicalUI';

export default function ModelInsightsPage() {
  const [status, setStatus] = useState(null);
  const [evalMeta, setEvalMeta] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([api.get('/models/status'), api.get('/models/evaluation')])
      .then(([sRes, eRes]) => {
        setStatus(sRes.data);
        setEvalMeta(eRes.data);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading ML pipeline diagnostics & evaluation..." />;

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-slate-900">
            Two-Step AI Model Insights &amp; Evaluation
          </h1>
          <p className="mt-0.5 text-sm text-slate-500">{evalMeta?.architecture}</p>
        </div>
        <Link to="/landing" className="btn-secondary">
          <ArrowLeft className="h-4 w-4" />
          Back to Home
        </Link>
      </div>

      {/* Live Readiness Card */}
      <div className="clinical-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Cpu className="h-5 w-5 text-teal-600" />
            <h2 className="font-display text-lg font-bold text-slate-900">
              Runtime Model Readiness ({status?.model_version})
            </h2>
          </div>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold ${
              status?.ready ? 'bg-emerald-100 text-emerald-800' : 'bg-red-100 text-red-800'
            }`}
          >
            <ShieldCheck className="h-4 w-4" />
            {status?.ready ? `Ready on ${status.device?.toUpperCase()}` : 'Not Ready'}
          </span>
        </div>

        <p className="mt-2 text-xs text-slate-600">Dataset: {evalMeta?.dataset}</p>

        <div className="mt-4">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Canonical 23 ROI &amp; Geometry Features ({status?.feature_count}/23)
          </p>
          <div className="flex flex-wrap gap-1.5">
            {(status?.feature_names || []).map((f) => (
              <span
                key={f}
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 font-mono text-[11px] text-slate-700"
              >
                {f}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Evaluation Charts */}
      <div className="grid gap-6 md:grid-cols-2">
        {(evalMeta?.assets || []).map((asset) => (
          <div key={asset.filename} className="clinical-card overflow-hidden">
            <div className="border-b border-slate-100 bg-slate-50 px-5 py-3">
              <h3 className="text-sm font-bold text-slate-900">{asset.title}</h3>
            </div>
            <div className="p-4">
              <img
                src={asset.url}
                alt={asset.title}
                loading="lazy"
                className="max-h-80 w-full rounded-xl object-contain"
              />
            </div>
          </div>
        ))}
      </div>

      <DisclaimerBanner />
    </div>
  );
}
