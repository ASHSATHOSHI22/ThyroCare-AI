import React, { useEffect, useState } from 'react';
import { Calendar, CheckCircle2, XCircle } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { AlertBox, EmptyState, LoadingSpinner, StatusBadge } from '../../components/MedicalUI';

export default function DoctorAppointmentsPage() {
  const [appointments, setAppointments] = useState([]);
  const [notes, setNotes] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [feedback, setFeedback] = useState('');

  const loadAppts = async () => {
    try {
      const res = await api.get('/appointments');
      setAppointments(res.data.appointments || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load appointments.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAppts();
  }, []);

  const updateAppt = async (id, status) => {
    setError('');
    setFeedback('');
    try {
      const res = await api.patch(`/appointments/${id}`, {
        status,
        doctor_response_note: notes[id] || '',
      });
      setFeedback(res.data.message);
      await loadAppts();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to update appointment.'));
    }
  };

  if (loading) return <LoadingSpinner label="Loading clinical appointments..." />;
  if (error && appointments.length === 0) return <AlertBox type="error">{error}</AlertBox>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-slate-900">Appointment Management</h1>
        <p className="mt-0.5 text-sm text-slate-500">
          Confirm, complete, or decline patient consultation requests.
        </p>
      </div>

      {error && <AlertBox type="error">{error}</AlertBox>}
      {feedback && <AlertBox type="success">{feedback}</AlertBox>}

      {appointments.length === 0 ? (
        <EmptyState
          icon={Calendar}
          title="No appointments scheduled"
          description="Patient consultation requests will appear here."
        />
      ) : (
        <div className="space-y-4">
          {appointments.map((a) => (
            <div key={a.id} className="clinical-card p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-slate-500">{a.appointment_code}</span>
                    <span className="text-base font-bold text-slate-900">{a.patient_name}</span>
                    <span className="text-xs text-slate-400">({a.patient_code})</span>
                    <StatusBadge status={a.status} />
                  </div>
                  <p className="mt-1 text-sm font-medium text-teal-700">
                    {a.appointment_date} at {a.appointment_time}
                  </p>
                  <p className="mt-1 text-xs text-slate-600">Reason: {a.reason}</p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {a.status === 'requested' && (
                    <>
                      <button
                        type="button"
                        onClick={() => updateAppt(a.id, 'confirmed')}
                        className="btn-primary px-3 py-1.5 text-xs"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Confirm
                      </button>
                      <button
                        type="button"
                        onClick={() => updateAppt(a.id, 'rejected')}
                        className="btn-danger px-3 py-1.5 text-xs"
                      >
                        <XCircle className="h-3.5 w-3.5" />
                        Decline
                      </button>
                    </>
                  )}
                  {a.status === 'confirmed' && (
                    <button
                      type="button"
                      onClick={() => updateAppt(a.id, 'completed')}
                      className="btn-primary px-3 py-1.5 text-xs"
                    >
                      Mark Completed
                    </button>
                  )}
                </div>
              </div>

              {['requested', 'confirmed'].includes(a.status) && (
                <div className="mt-3">
                  <input
                    value={notes[a.id] ?? a.doctor_response_note ?? ''}
                    onChange={(e) => setNotes({ ...notes, [a.id]: e.target.value })}
                    placeholder="Optional response note for patient..."
                    className="input-field text-xs"
                  />
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
