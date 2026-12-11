import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Activity, ArrowRight, ShieldCheck, Stethoscope } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';

export default function SplashPage() {
  const navigate = useNavigate();
  const { user, isAuthenticated, loading } = useAuth();
  const [modelReady, setModelReady] = useState(null);
  const [progress, setProgress] = useState(15);

  useEffect(() => {
    api
      .get('/health')
      .then((res) => setModelReady(Boolean(res.data?.models_ready)))
      .catch(() => setModelReady(false));

    const t1 = setTimeout(() => setProgress(62), 350);
    const t2 = setTimeout(() => setProgress(100), 1100);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
    };
  }, []);

  useEffect(() => {
    if (loading) return;
    const timer = setTimeout(() => {
      if (isAuthenticated) {
        navigate(user?.role === 'doctor' ? '/doctor/dashboard' : '/patient/dashboard', { replace: true });
      } else {
        navigate('/landing', { replace: true });
      }
    }, 2000);
    return () => clearTimeout(timer);
  }, [loading, isAuthenticated, user, navigate]);

  const handleContinue = () => {
    if (isAuthenticated) {
      navigate(user?.role === 'doctor' ? '/doctor/dashboard' : '/patient/dashboard', { replace: true });
    } else {
      navigate('/landing', { replace: true });
    }
  };

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden bg-slate-950 px-6 text-white">
      <div className="pointer-events-none absolute -top-36 h-96 w-96 rounded-full bg-teal-500/20 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-36 h-96 w-96 rounded-full bg-sky-500/15 blur-3xl" />

      <div className="relative z-10 flex max-w-lg flex-col items-center text-center">
        <div className="relative mb-6 flex h-24 w-24 items-center justify-center rounded-3xl bg-gradient-to-br from-teal-400 to-teal-600 shadow-2xl shadow-teal-500/30">
          <Stethoscope className="h-12 w-12 text-white" />
          <span className="absolute -bottom-1 -right-1 flex h-7 w-7 items-center justify-center rounded-full bg-slate-900 ring-2 ring-teal-400">
            <Activity className="h-4 w-4 text-teal-400" />
          </span>
        </div>

        <h1 className="font-display text-4xl font-extrabold tracking-tight sm:text-5xl">
          ThyroCare <span className="text-teal-400">AI</span>
        </h1>
        <p className="mt-3 text-base text-slate-300">
          Two-Step Thyroid Ultrasound Screening &amp; Clinical Assistance Platform
        </p>

        <div className="mt-8 w-72">
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-full rounded-full bg-gradient-to-r from-teal-400 to-sky-400 transition-all duration-700"
              style={{ width: `${progress}%` }}
            />
          </div>
          <div className="mt-3 flex items-center justify-center gap-2 text-xs text-slate-400">
            <ShieldCheck className="h-4 w-4 text-teal-400" />
            <span>
              {modelReady === null
                ? 'Initializing YOLOv8n + XGBoost inference engine...'
                : modelReady
                ? 'YOLOv8n + XGBoost models ready on CPU'
                : 'Connecting to clinical backend...'}
            </span>
          </div>
        </div>

        <button
          type="button"
          onClick={handleContinue}
          className="mt-8 inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/80 px-5 py-2.5 text-sm font-semibold text-slate-200 transition hover:border-teal-500 hover:text-white"
        >
          Continue Now
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
