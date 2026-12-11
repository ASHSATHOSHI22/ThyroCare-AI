import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { KeyRound, Stethoscope } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { AlertBox } from '../../components/MedicalUI';

export default function ForgotPasswordPage() {
  const [step, setStep] = useState('request'); // 'request' | 'reset' | 'done'
  const [email, setEmail] = useState('');
  const [devTokenInfo, setDevTokenInfo] = useState(null);
  const [token, setToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleRequest = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.post('/auth/forgot-password', { email: email.trim() });
      setDevTokenInfo(res.data);
      if (res.data?.dev_reset_token) {
        setToken(res.data.dev_reset_token);
      }
      setStep('reset');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await api.post('/auth/reset-password', {
        token: token.trim(),
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setStep('done');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-12">
      <div className="w-full max-w-md">
        <div className="mb-6 text-center">
          <Link to="/landing" className="inline-flex items-center gap-2">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white">
              <Stethoscope className="h-5 w-5" />
            </div>
            <span className="font-display text-xl font-extrabold text-slate-900">ThyroCare AI</span>
          </Link>
          <h1 className="mt-3 font-display text-2xl font-bold">Password Recovery</h1>
        </div>

        <div className="clinical-card p-6 sm:p-8">
          {error && (
            <div className="mb-4">
              <AlertBox type="error">{error}</AlertBox>
            </div>
          )}

          {step === 'request' && (
            <form onSubmit={handleRequest} className="space-y-4">
              <p className="text-sm text-slate-600">
                Enter your registered email address to generate a single-use expiring password reset token.
              </p>
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">Email Address</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="input-field"
                />
              </div>
              <button type="submit" disabled={loading} className="btn-primary w-full">
                {loading ? 'Generating Reset Token...' : 'Request Reset Token'}
              </button>
            </form>
          )}

          {step === 'reset' && (
            <form onSubmit={handleReset} className="space-y-4">
              {devTokenInfo?.message && (
                <AlertBox type="info" title="Local Prototype Notice">
                  <p className="text-xs">{devTokenInfo.message}</p>
                  {devTokenInfo.dev_reset_token && (
                    <p className="mt-1.5 break-all rounded bg-white p-2 font-mono text-[11px] text-slate-800">
                      {devTokenInfo.dev_reset_token}
                    </p>
                  )}
                </AlertBox>
              )}
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">Reset Token</label>
                <input
                  required
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  placeholder="Paste reset token"
                  className="input-field font-mono text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">New Password</label>
                <input
                  type="password"
                  required
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Strong password"
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">Confirm New Password</label>
                <input
                  type="password"
                  required
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Repeat password"
                  className="input-field"
                />
              </div>
              <button type="submit" disabled={loading} className="btn-primary w-full">
                {loading ? 'Updating Password...' : 'Reset Password'}
              </button>
            </form>
          )}

          {step === 'done' && (
            <div className="text-center">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-600">
                <KeyRound className="h-6 w-6" />
              </div>
              <h2 className="mt-3 text-lg font-bold text-slate-900">Password Updated</h2>
              <p className="mt-1 text-sm text-slate-600">
                All existing sessions were revoked. Sign in with your new password.
              </p>
              <Link to="/login" className="btn-primary mt-5 w-full">
                Back to Sign In
              </Link>
            </div>
          )}

          <div className="mt-5 text-center text-sm">
            <Link to="/login" className="font-semibold text-teal-600 hover:underline">
              Return to Sign In
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
