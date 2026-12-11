import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Download, FileText, ScanSearch } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import {
  AlertBox,
  DisclaimerBanner,
  EmptyState,
  LoadingSpinner,
  StatusBadge,
} from '../../components/MedicalUI';

export default function ReportsListPage() {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get('/patient/reports')
      .then((res) => setReports(res.data.reports || []))
      .catch((err) => setError(extractErrorMessage(err, 'Failed to load medical reports.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading your screening reports..." />;
  if (error) return <AlertBox type="error">{error}</AlertBox>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold text-slate-900">My Screening Reports</h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Review AI findings, download PDF reports, and control which doctors can access each report.
          </p>
        </div>
        <Link to="/patient/ultrasound" className="btn-primary">
          <ScanSearch className="h-4 w-4" />
          New Screening
        </Link>
      </div>

      {reports.length === 0 ? (
        <EmptyState
          icon={FileText}
          title="No reports available"
          description="Upload an ultrasound image to generate a structured thyroid screening report."
          action={
            <Link to="/patient/ultrasound" className="btn-primary">
              Upload Ultrasound
            </Link>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {reports.map((rep) => (
            <div key={rep.id} className="clinical-card flex flex-col justify-between p-5">
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-sm font-bold text-slate-900">{rep.report_code}</span>
                  <StatusBadge status={rep.review_status} />
                </div>
                <p className="mt-1 text-xs text-slate-400">
                  Scan {rep.scan_code} • {rep.created_at ? new Date(rep.created_at).toLocaleString() : ''}
                </p>
                <p className="mt-3 text-sm text-slate-700">{rep.ai_summary}</p>
                {rep.doctor_name && (
                  <p className="mt-2 text-xs font-medium text-teal-700">
                    Assigned/Reviewed by Dr. {rep.doctor_name}
                  </p>
                )}
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-4">
                <a
                  href={`/api/v1/reports/${rep.id}/download`}
                  download
                  className="btn-secondary px-3 py-1.5 text-xs"
                >
                  <Download className="h-3.5 w-3.5" />
                  PDF
                </a>
                <Link to={`/patient/reports/${rep.id}`} className="btn-primary px-3.5 py-1.5 text-xs">
                  View &amp; Share
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}

      <DisclaimerBanner compact />
    </div>
  );
}
