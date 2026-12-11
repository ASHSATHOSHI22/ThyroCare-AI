import React from 'react';
import { AlertTriangle, CheckCircle2, Info, Loader2, ShieldAlert } from 'lucide-react';

export function LoadingSpinner({ label = 'Loading...' }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-10 text-slate-500">
      <Loader2 className="h-7 w-7 animate-spin text-teal-600" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  );
}

export function DisclaimerBanner({ compact = false, text }) {
  const defaultText =
    'This AI-generated screening result is not a medical diagnosis. Clinical interpretation by a qualified healthcare professional is required.';
  return (
    <div
      className={`flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/90 text-amber-900 ${
        compact ? 'px-4 py-2.5 text-xs' : 'p-4 text-sm'
      }`}
    >
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
      <p className="leading-relaxed">
        <span className="font-semibold">Medical Disclaimer:</span> {text || defaultText}
      </p>
    </div>
  );
}

const STATUS_STYLES = {
  pending_review: 'bg-amber-100 text-amber-800 border-amber-200',
  under_review: 'bg-sky-100 text-sky-800 border-sky-200',
  reviewed: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  further_evaluation_recommended: 'bg-rose-100 text-rose-800 border-rose-200',
  pending: 'bg-amber-100 text-amber-800 border-amber-200',
  verified: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  rejected: 'bg-red-100 text-red-800 border-red-200',
  requested: 'bg-sky-100 text-sky-800 border-sky-200',
  confirmed: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  completed: 'bg-teal-100 text-teal-800 border-teal-200',
  cancelled: 'bg-slate-100 text-slate-600 border-slate-200',
  Mild: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  Moderate: 'bg-amber-100 text-amber-800 border-amber-200',
  Severe: 'bg-orange-100 text-orange-800 border-orange-200',
  Urgent: 'bg-red-100 text-red-800 border-red-200',
};

export function StatusBadge({ status, label }) {
  const style = STATUS_STYLES[status] || 'bg-slate-100 text-slate-700 border-slate-200';
  const text = label || String(status || 'Unknown').replace(/_/g, ' ');
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold capitalize ${style}`}
    >
      {text}
    </span>
  );
}

export function StatCard({ title, value, subtitle, icon: Icon, accent = 'teal' }) {
  const accentMap = {
    teal: 'bg-teal-50 text-teal-700 border-teal-100',
    amber: 'bg-amber-50 text-amber-700 border-amber-100',
    sky: 'bg-sky-50 text-sky-700 border-sky-100',
    rose: 'bg-rose-50 text-rose-700 border-rose-100',
  };
  return (
    <div className="clinical-card p-5 transition hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</p>
          <p className="mt-2 text-3xl font-bold text-slate-900">{value}</p>
          {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
        </div>
        {Icon && (
          <div className={`rounded-xl border p-2.5 ${accentMap[accent] || accentMap.teal}`}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </div>
  );
}

export function AlertBox({ type = 'info', title, children }) {
  const styles = {
    info: { wrap: 'border-sky-200 bg-sky-50 text-sky-900', icon: Info },
    success: { wrap: 'border-emerald-200 bg-emerald-50 text-emerald-900', icon: CheckCircle2 },
    warning: { wrap: 'border-amber-200 bg-amber-50 text-amber-900', icon: AlertTriangle },
    error: { wrap: 'border-red-200 bg-red-50 text-red-900', icon: ShieldAlert },
  };
  const cfg = styles[type] || styles.info;
  const IconComp = cfg.icon;
  return (
    <div className={`flex items-start gap-3 rounded-2xl border p-4 text-sm ${cfg.wrap}`}>
      <IconComp className="mt-0.5 h-5 w-5 shrink-0" />
      <div>
        {title && <p className="font-semibold">{title}</p>}
        <div className={title ? 'mt-0.5' : ''}>{children}</div>
      </div>
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="clinical-card flex flex-col items-center justify-center px-6 py-12 text-center">
      {Icon && (
        <div className="mb-3 rounded-2xl bg-slate-100 p-3 text-slate-500">
          <Icon className="h-7 w-7" />
        </div>
      )}
      <h3 className="text-base font-semibold text-slate-900">{title}</h3>
      {description && <p className="mt-1 max-w-md text-sm text-slate-500">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
