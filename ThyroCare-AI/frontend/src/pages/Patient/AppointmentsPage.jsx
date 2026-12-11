import React, { useCallback, useEffect, useState } from 'react';
import { Calendar, Clock, Search, Stethoscope, XCircle } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import {
  AlertBox,
  EmptyState,
  LoadingSpinner,
  StatusBadge,
} from '../../components/MedicalUI';

export default function AppointmentsPage() {
  const [doctors, setDoctors] = useState([]);
  const [reports, setReports] = useState([]);
  const [appointments, setAppointments] = useState([]);
  const [search, setSearch] = useState('');
  const [selectedDoctor, setSelectedDoctor] = useState(null);
  const [apptDate, setApptDate] = useState(() => new Date().toISOString().split('T')[0]);
  const [slots, setSlots] = useState([]);
  const [selectedSlot, setSelectedSlot] = useState('');
  const [reason, setReason] = useState('');
  const [shareReportId, setShareReportId] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadAll = useCallback(async () => {
    try {
      const [docRes, apptRes, repRes] = await Promise.all([
        api.get('/doctors', { params: search ? { search } : {} }),
        api.get('/appointments'),
        api.get('/patient/reports'),
      ]);
      const docs = docRes.data.doctors || [];
      setDoctors(docs);
      setAppointments(apptRes.data.appointments || []);
      setReports(repRes.data.reports || []);
      if (docs.length > 0 && !selectedDoctor) {
        setSelectedDoctor(docs[0]);
      }
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load appointments.'));
    } finally {
      setLoading(false);
    }
  }, [search, selectedDoctor]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!selectedDoctor || !apptDate) return;
    api
      .get(`/doctors/${selectedDoctor.id}/availability`, { params: { date: apptDate } })
      .then((res) => {
        const list = res.data.slots || [];
        setSlots(list);
        const firstAvail = list.find((s) => s.available);
        setSelectedSlot(firstAvail ? firstAvail.time : '');
      })
      .catch(() => setSlots([]));
  }, [selectedDoctor, apptDate]);

  const handleBook = async (e) => {
    e.preventDefault();
    if (!selectedDoctor) return;
    setError('');
    setSuccess('');
    try {
      const res = await api.post('/appointments', {
        doctor_id: selectedDoctor.id,
        appointment_date: apptDate,
        appointment_time: selectedSlot,
        reason,
        report_id: shareReportId ? Number(shareReportId) : null,
      });
      setSuccess(
        `Appointment ${res.data.appointment.appointment_code} requested with Dr. ${selectedDoctor.full_name}.`
      );
      setReason('');
      await loadAll();
      // Refresh slot availability
      const availRes = await api.get(`/doctors/${selectedDoctor.id}/availability`, {
        params: { date: apptDate },
      });
      setSlots(availRes.data.slots || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to book appointment.'));
    }
  };

  const handleCancel = async (id) => {
    setError('');
    try {
      await api.patch(`/appointments/${id}`, { status: 'cancelled' });
      await loadAll();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to cancel appointment.'));
    }
  };

  if (loading) return <LoadingSpinner label="Loading verified doctors & appointments..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-slate-900">
          Verified Doctor Directory &amp; Appointments
        </h1>
        <p className="mt-0.5 text-sm text-slate-500">
          Book consultations only with administrator-verified specialists and optionally share a screening report.
        </p>
      </div>

      {error && <AlertBox type="error">{error}</AlertBox>}
      {success && <AlertBox type="success">{success}</AlertBox>}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Verified Doctor Directory */}
        <div className="space-y-4 lg:col-span-5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by doctor name, hospital, or specialty..."
              className="input-field pl-10"
            />
          </div>

          {doctors.length === 0 ? (
            <EmptyState
              icon={Stethoscope}
              title="No verified doctors found"
              description="Doctors must complete registration and prototype administrator verification before appearing here."
            />
          ) : (
            <div className="space-y-3">
              {doctors.map((doc) => {
                const active = selectedDoctor?.id === doc.id;
                return (
                  <button
                    type="button"
                    key={doc.id}
                    onClick={() => setSelectedDoctor(doc)}
                    className={`clinical-card w-full p-4 text-left transition ${
                      active ? 'border-teal-500 ring-2 ring-teal-500/20' : 'hover:border-slate-300'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-semibold text-slate-900">Dr. {doc.full_name}</p>
                        <p className="text-xs text-teal-700">
                          {doc.specialization} • {doc.qualification}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {doc.hospital_name} • {doc.years_of_experience} yrs exp.
                        </p>
                      </div>
                      <StatusBadge status="verified" />
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Booking Form */}
        <div className="lg:col-span-7">
          <div className="clinical-card p-6">
            <h2 className="font-display text-lg font-bold text-slate-900">
              {selectedDoctor ? `Request Visit with Dr. ${selectedDoctor.full_name}` : 'Select a Doctor'}
            </h2>
            {selectedDoctor && (
              <form onSubmit={handleBook} className="mt-4 space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
                      Preferred Date
                    </label>
                    <input
                      type="date"
                      required
                      min={new Date().toISOString().split('T')[0]}
                      value={apptDate}
                      onChange={(e) => setApptDate(e.target.value)}
                      className="input-field"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
                      Share Screening Report (Optional)
                    </label>
                    <select
                      value={shareReportId}
                      onChange={(e) => setShareReportId(e.target.value)}
                      className="input-field"
                    >
                      <option value="">Do not attach a report</option>
                      {reports.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.report_code} ({r.scan_code})
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <label className="mb-1.5 block text-xs font-semibold uppercase text-slate-500">
                    Available Time Slots
                  </label>
                  <div className="flex flex-wrap gap-2">
                    {slots.map((s) => (
                      <button
                        type="button"
                        key={s.time}
                        disabled={!s.available}
                        onClick={() => setSelectedSlot(s.time)}
                        className={`rounded-xl border px-3.5 py-2 text-xs font-semibold transition ${
                          !s.available
                            ? 'cursor-not-allowed border-slate-200 bg-slate-100 text-slate-400 line-through'
                            : selectedSlot === s.time
                            ? 'border-teal-600 bg-teal-600 text-white'
                            : 'border-slate-200 bg-white text-slate-700 hover:border-teal-400'
                        }`}
                      >
                        <Clock className="mr-1 inline h-3 w-3" />
                        {s.time}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
                    Consultation Reason
                  </label>
                  <textarea
                    required
                    rows={3}
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    placeholder="Briefly describe your ultrasound report or thyroid symptoms..."
                    className="input-field"
                  />
                </div>

                <button type="submit" disabled={!selectedSlot} className="btn-primary">
                  <Calendar className="h-4 w-4" />
                  Request Appointment
                </button>
              </form>
            )}
          </div>
        </div>
      </div>

      {/* Appointments List */}
      <div className="clinical-card p-6">
        <h2 className="font-display text-lg font-bold text-slate-900">Your Appointments</h2>
        {appointments.length === 0 ? (
          <p className="mt-3 text-sm text-slate-500">No appointments booked yet.</p>
        ) : (
          <div className="mt-4 divide-y divide-slate-100">
            {appointments.map((a) => (
              <div key={a.id} className="flex flex-wrap items-center justify-between gap-3 py-3.5 text-sm">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-slate-500">{a.appointment_code}</span>
                    <span className="font-semibold text-slate-900">Dr. {a.doctor_name}</span>
                    <StatusBadge status={a.status} />
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    {a.appointment_date} at {a.appointment_time} • {a.hospital_name}
                  </p>
                  {a.doctor_response_note && (
                    <p className="mt-1 text-xs text-teal-700">Doctor note: {a.doctor_response_note}</p>
                  )}
                </div>
                {['requested', 'confirmed'].includes(a.status) && (
                  <button
                    type="button"
                    onClick={() => handleCancel(a.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-red-200 px-3 py-1.5 text-xs font-semibold text-red-600 hover:bg-red-50"
                  >
                    <XCircle className="h-3.5 w-3.5" />
                    Cancel
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
