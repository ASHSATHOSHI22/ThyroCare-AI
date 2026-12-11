import React from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  BarChart3,
  CalendarCheck,
  CheckCircle2,
  Cpu,
  FileText,
  Lock,
  ScanSearch,
  ShieldCheck,
  Stethoscope,
  UserCheck,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { DisclaimerBanner } from '../../components/MedicalUI';

export default function LandingPage() {
  const { isAuthenticated, user } = useAuth();
  const dashboardPath = user?.role === 'doctor' ? '/doctor/dashboard' : '/patient/dashboard';

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6">
          <Link to="/landing" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white shadow-sm">
              <Stethoscope className="h-5 w-5" />
            </div>
            <span className="font-display text-lg font-extrabold tracking-tight text-slate-900">
              ThyroCare <span className="text-teal-600">AI</span>
            </span>
          </Link>

          <nav className="hidden items-center gap-6 text-sm font-medium text-slate-600 md:flex">
            <a href="#pipeline" className="hover:text-teal-600">
              AI Pipeline
            </a>
            <a href="#portals" className="hover:text-teal-600">
              Portals
            </a>
            <Link to="/model-insights" className="hover:text-teal-600">
              Model Evaluation
            </Link>
            <Link to="/admin/verify-doctors" className="hover:text-teal-600">
              Prototype Admin
            </Link>
          </nav>

          <div className="flex items-center gap-2.5">
            {isAuthenticated ? (
              <Link to={dashboardPath} className="btn-primary">
                Go to Dashboard
                <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="btn-secondary">
                  Sign In
                </Link>
                <Link to="/register/patient" className="btn-primary">
                  Get Started
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-slate-900 py-16 text-white sm:py-24">
        <div className="pointer-events-none absolute right-0 top-0 h-96 w-96 rounded-full bg-teal-500/15 blur-3xl" />
        <div className="mx-auto grid max-w-7xl gap-10 px-4 sm:px-6 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-teal-500/30 bg-teal-500/10 px-3.5 py-1 text-xs font-semibold text-teal-300">
              <ShieldCheck className="h-4 w-4" />
              TN5000 Ultrasound AI • YOLOv8n + XGBoost Two-Step Pipeline
            </div>
            <h1 className="mt-5 font-display text-4xl font-extrabold leading-tight tracking-tight sm:text-5xl">
              Intelligent Thyroid Ultrasound Screening &amp; Clinical Collaboration
            </h1>
            <p className="mt-4 max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
              Upload thyroid ultrasound scans for automated nodule localization and two-step benign/malignant
              screening, track structured thyroid symptoms, and share reports securely with verified specialists.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/register/patient" className="btn-primary px-5 py-3 text-base">
                Register as Patient
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/register/doctor"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-800 px-5 py-3 text-base font-semibold text-white transition hover:border-teal-400 hover:bg-slate-800/80"
              >
                Register as Doctor
              </Link>
              <Link
                to="/model-insights"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-700 px-4 py-3 text-sm font-semibold text-slate-300 transition hover:text-white"
              >
                <BarChart3 className="h-4 w-4 text-teal-400" />
                View Model Metrics
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-3xl border border-slate-800 bg-slate-800/60 p-6 shadow-2xl backdrop-blur">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-teal-300">
                Clinical Platform Guarantees
              </h2>
              <ul className="mt-4 space-y-3.5 text-sm text-slate-200">
                <li className="flex items-start gap-3">
                  <ScanSearch className="mt-0.5 h-5 w-5 shrink-0 text-teal-400" />
                  <span>
                    <strong className="text-white">Real Inference Only:</strong> Executes actual{' '}
                    <code className="text-teal-300">best.pt</code> YOLOv8n + 23-feature{' '}
                    <code className="text-teal-300">XGBoost</code> models on original image coordinates.
                  </span>
                </li>
                <li className="flex items-start gap-3">
                  <Lock className="mt-0.5 h-5 w-5 shrink-0 text-teal-400" />
                  <span>
                    <strong className="text-white">Patient-Controlled Privacy:</strong> HttpOnly cookie auth,
                    CSRF protection, private scan storage, and explicit doctor report sharing.
                  </span>
                </li>
                <li className="flex items-start gap-3">
                  <UserCheck className="mt-0.5 h-5 w-5 shrink-0 text-teal-400" />
                  <span>
                    <strong className="text-white">Verified Clinician Access:</strong> Pending doctors cannot
                    view patient scans or clinical records until approved.
                  </span>
                </li>
                <li className="flex items-start gap-3">
                  <FileText className="mt-0.5 h-5 w-5 shrink-0 text-teal-400" />
                  <span>
                    <strong className="text-white">Structured PDF Reports:</strong> Side-by-side original &amp;
                    annotated images, model scores, and physician review notes.
                  </span>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Two-Step Pipeline Section */}
      <section id="pipeline" className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="text-center">
          <span className="text-xs font-bold uppercase tracking-widest text-teal-600">Architecture</span>
          <h2 className="mt-2 font-display text-3xl font-bold text-slate-900">
            Two-Step Ultrasound AI Pipeline
          </h2>
          <p className="mx-auto mt-2 max-w-2xl text-sm text-slate-600">
            Designed around the TN5000 thyroid ultrasound dataset to address class imbalance and combine spatial
            localization with quantitative ROI texture features.
          </p>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          <div className="clinical-card p-6">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-600">
              <ScanSearch className="h-6 w-6" />
            </div>
            <h3 className="mt-4 text-lg font-bold">1. YOLOv8n Nodule Detection</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Detects thyroid nodules at <code className="rounded bg-slate-100 px-1">conf=0.1</code> and{' '}
              <code className="rounded bg-slate-100 px-1">imgsz=640</code> on CPU, extracting bounding boxes and
              rendering clear visual annotations.
            </p>
          </div>

          <div className="clinical-card p-6">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-sky-50 text-sky-600">
              <Cpu className="h-6 w-6" />
            </div>
            <h3 className="mt-4 text-lg font-bold">2. 23-Feature ROI Extraction</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Computes bounding box geometry, relative scale, grayscale intensity statistics, histogram entropy,
              Sobel edge gradients, and contrast on the primary nodule ROI.
            </p>
          </div>

          <div className="clinical-card p-6">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
              <CheckCircle2 className="h-6 w-6" />
            </div>
            <h3 className="mt-4 text-lg font-bold">3. XGBoost Verification</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Verifies Benign (0) vs Malignant (1) classification, flags disagreements between YOLOv8 and XGBoost
              for priority clinician review, and exports PDF reports.
            </p>
          </div>
        </div>
      </section>

      {/* Portals Section */}
      <section id="portals" className="border-t border-slate-200 bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="grid gap-8 md:grid-cols-2">
            <div className="rounded-3xl border border-teal-100 bg-teal-50/40 p-8">
              <div className="inline-flex items-center gap-2 rounded-full bg-teal-100 px-3 py-1 text-xs font-bold text-teal-800">
                <Activity className="h-3.5 w-3.5" />
                For Patients
              </div>
              <h3 className="mt-4 font-display text-2xl font-bold text-slate-900">Patient Screening Portal</h3>
              <ul className="mt-4 space-y-2.5 text-sm text-slate-700">
                <li>• Upload thyroid ultrasound images (JPG/PNG) for AI screening</li>
                <li>• View side-by-side original &amp; annotated images and download PDFs</li>
                <li>• Complete interactive symptom assessment with urgent red-flag triage</li>
                <li>• Book appointments with verified specialists &amp; manage report sharing</li>
              </ul>
              <div className="mt-6 flex gap-3">
                <Link to="/register/patient" className="btn-primary">
                  Create Patient Account
                </Link>
                <Link to="/login" className="btn-secondary">
                  Patient Sign In
                </Link>
              </div>
            </div>

            <div className="rounded-3xl border border-slate-200 bg-slate-50 p-8">
              <div className="inline-flex items-center gap-2 rounded-full bg-slate-200 px-3 py-1 text-xs font-bold text-slate-800">
                <CalendarCheck className="h-3.5 w-3.5" />
                For Clinicians
              </div>
              <h3 className="mt-4 font-display text-2xl font-bold text-slate-900">Doctor Review Portal</h3>
              <ul className="mt-4 space-y-2.5 text-sm text-slate-700">
                <li>• Inspect patient-shared ultrasound scans, bounding boxes &amp; AI scores</li>
                <li>• Prioritize cases where YOLOv8 and XGBoost disagree</li>
                <li>• Record clinical observations, interpretations &amp; follow-up dates</li>
                <li>• Manage availability slots &amp; confirm or reschedule appointments</li>
              </ul>
              <div className="mt-6 flex gap-3">
                <Link to="/register/doctor" className="btn-primary">
                  Register Doctor Profile
                </Link>
                <Link to="/admin/verify-doctors" className="btn-secondary">
                  Prototype Verification
                </Link>
              </div>
            </div>
          </div>

          <div className="mt-10">
            <DisclaimerBanner />
          </div>
        </div>
      </section>
    </div>
  );
}
