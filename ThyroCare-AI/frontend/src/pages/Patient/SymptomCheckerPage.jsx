import React, { useEffect, useState } from 'react';
import { Activity, AlertOctagon, CheckSquare, Clock, Utensils } from 'lucide-react';
import api, { extractErrorMessage } from '../../services/api';
import { AlertBox, DisclaimerBanner, LoadingSpinner, StatusBadge } from '../../components/MedicalUI';

import aerobicImg from '../../assets/symptom_images/aerobic.png';
import breakfastImg from '../../assets/symptom_images/breakfast.png';
import cyclingImg from '../../assets/symptom_images/cycling.png';
import dinnerImg from '../../assets/symptom_images/dinner.png';
import lunchImg from '../../assets/symptom_images/lunch.png';
import meditationImg from '../../assets/symptom_images/meditation.png';
import noCardioImg from '../../assets/symptom_images/no_cardio.png';
import restingImg from '../../assets/symptom_images/resting.png';
import snacksImg from '../../assets/symptom_images/snacks.png';
import stretchingImg from '../../assets/symptom_images/stretching.png';
import swimmingImg from '../../assets/symptom_images/swimming.png';
import walkingImg from '../../assets/symptom_images/walking.png';
import yogaImg from '../../assets/symptom_images/yoga.png';

const IMAGE_MAP = {
  aerobic: aerobicImg,
  breakfast: breakfastImg,
  cycling: cyclingImg,
  dinner: dinnerImg,
  lunch: lunchImg,
  meditation: meditationImg,
  no_cardio: noCardioImg,
  resting: restingImg,
  snacks: snacksImg,
  stretching: stretchingImg,
  swimming: swimmingImg,
  walking: walkingImg,
  yoga: yogaImg,
};

export default function SymptomCheckerPage() {
  const [catalog, setCatalog] = useState(null);
  const [history, setHistory] = useState([]);
  const [selectedSymptoms, setSelectedSymptoms] = useState([]);
  const [urgentSymptoms, setUrgentSymptoms] = useState([]);
  const [duration, setDuration] = useState('2');
  const [severity, setSeverity] = useState('');
  const [cravings, setCravings] = useState('');
  const [assessment, setAssessment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const fetchAll = async () => {
    try {
      const [catRes, histRes] = await Promise.all([
        api.get('/symptoms/catalog'),
        api.get('/symptoms/history'),
      ]);
      setCatalog(catRes.data);
      setHistory(histRes.data.assessments || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load symptom checker.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAll();
  }, []);

  const toggleItem = (list, setter, id) => {
    setter(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const res = await api.post('/symptoms/assess', {
        selected_symptoms: selectedSymptoms,
        urgent_symptoms: urgentSymptoms,
        symptom_duration: Number(duration),
        overall_severity: severity ? Number(severity) : null,
        food_cravings: cravings,
      });
      setAssessment(res.data.assessment);
      await fetchAll();
    } catch (err) {
      setError(extractErrorMessage(err, 'Unable to evaluate symptoms.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading symptom assessment catalog..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-slate-900">Thyroid Symptom Checker</h1>
        <p className="mt-0.5 text-sm text-slate-500">
          Educational self-assessment tool with red-flag symptom triage and lifestyle guidance.
        </p>
      </div>

      <DisclaimerBanner text={catalog?.disclaimer} />

      {error && <AlertBox type="error">{error}</AlertBox>}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Urgent Red Flags */}
        <div className="rounded-2xl border border-red-200 bg-red-50/70 p-5">
          <div className="flex items-center gap-2 text-red-800">
            <AlertOctagon className="h-5 w-5" />
            <h2 className="font-display text-base font-bold">Urgent Red-Flag Symptoms (Check if Present)</h2>
          </div>
          <p className="mt-1 text-xs text-red-700">
            If you experience any of these, seek immediate in-person clinical evaluation rather than routine self-care.
          </p>
          <div className="mt-3 grid gap-2.5 sm:grid-cols-3">
            {(catalog?.urgent_symptoms || []).map((u) => {
              const checked = urgentSymptoms.includes(u.id);
              return (
                <button
                  type="button"
                  key={u.id}
                  onClick={() => toggleItem(urgentSymptoms, setUrgentSymptoms, u.id)}
                  className={`rounded-xl border p-3 text-left text-xs font-medium transition ${
                    checked
                      ? 'border-red-500 bg-red-600 text-white shadow-sm'
                      : 'border-red-200 bg-white text-red-900 hover:bg-red-50'
                  }`}
                >
                  {u.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Standard Symptoms */}
        <div className="clinical-card p-6">
          <div className="flex items-center gap-2">
            <CheckSquare className="h-5 w-5 text-teal-600" />
            <h2 className="font-display text-lg font-bold text-slate-900">
              Select General Thyroid Symptoms
            </h2>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {(catalog?.symptoms || []).map((sym) => {
              const active = selectedSymptoms.includes(sym.id);
              return (
                <button
                  type="button"
                  key={sym.id}
                  onClick={() => toggleItem(selectedSymptoms, setSelectedSymptoms, sym.id)}
                  className={`flex items-center justify-between rounded-xl border px-4 py-3 text-left text-sm font-medium transition ${
                    active
                      ? 'border-teal-500 bg-teal-50 text-teal-900 ring-1 ring-teal-500'
                      : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  <span>{sym.label}</span>
                  <span
                    className={`h-4 w-4 rounded-full border ${
                      active ? 'border-teal-600 bg-teal-600' : 'border-slate-300'
                    }`}
                  />
                </button>
              );
            })}
          </div>

          <div className="mt-6 grid gap-4 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
                Symptom Duration
              </label>
              <select value={duration} onChange={(e) => setDuration(e.target.value)} className="input-field">
                {(catalog?.durations || []).map((d) => (
                  <option key={d.code} value={d.code}>
                    {d.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
                Self-Rated Severity (Optional)
              </label>
              <select value={severity} onChange={(e) => setSeverity(e.target.value)} className="input-field">
                <option value="">Auto-calculate from score</option>
                <option value="1">Mild</option>
                <option value="2">Moderate</option>
                <option value="3">Severe</option>
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold uppercase text-slate-500">
                Food Cravings (Optional)
              </label>
              <input
                value={cravings}
                onChange={(e) => setCravings(e.target.value)}
                placeholder="e.g., salty, sweets, carbs"
                className="input-field"
              />
            </div>
          </div>

          <button type="submit" disabled={submitting} className="btn-primary mt-6 px-6 py-3">
            <Activity className="h-4 w-4" />
            {submitting ? 'Evaluating Symptoms...' : 'Analyze Symptoms'}
          </button>
        </div>
      </form>

      {/* Assessment Result */}
      {assessment && (
        <div className="clinical-card space-y-5 p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div>
              <div className="flex items-center gap-2.5">
                <h2 className="font-display text-xl font-bold text-slate-900">
                  {assessment.condition_summary}
                </h2>
                <StatusBadge status={assessment.severity} />
              </div>
              <p className="mt-1 text-xs text-slate-500">
                Assessment Score: {assessment.assessment_score} • Duration: {assessment.duration_label}
              </p>
            </div>
          </div>

          <AlertBox type={assessment.urgent_flag ? 'error' : 'info'} title="Clinical Guidance">
            {assessment.guidance_banner}
          </AlertBox>

          {/* Precautions */}
          <div>
            <h3 className="mb-2 text-sm font-bold text-slate-900">Recommended Precautions</h3>
            <ul className="space-y-1.5 text-sm text-slate-700">
              {(assessment.recommendations?.precautions || []).map((p, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-teal-600" />
                  <span>{p}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Diet Plan with Images */}
          {assessment.recommendations?.diet?.length > 0 && (
            <div>
              <h3 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-900">
                <Utensils className="h-4 w-4 text-teal-600" />
                Balanced Nutrition Ideas
              </h3>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {assessment.recommendations.diet.map((item, idx) => (
                  <div key={idx} className="overflow-hidden rounded-xl border border-slate-200 bg-slate-50">
                    {IMAGE_MAP[item.image] && (
                      <img
                        src={IMAGE_MAP[item.image]}
                        alt={item.meal}
                        className="h-28 w-full object-cover"
                      />
                    )}
                    <div className="p-3">
                      <p className="text-xs font-bold uppercase text-teal-700">{item.meal}</p>
                      <p className="mt-1 text-xs text-slate-600">{item.text}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Exercise Plan with Images */}
          {assessment.recommendations?.exercise?.length > 0 && (
            <div>
              <h3 className="mb-3 text-sm font-bold text-slate-900">Suggested Activity Guidance</h3>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {assessment.recommendations.exercise.map((ex, idx) => (
                  <div
                    key={idx}
                    className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-3"
                  >
                    {IMAGE_MAP[ex.image] && (
                      <img
                        src={IMAGE_MAP[ex.image]}
                        alt={ex.text}
                        className="h-14 w-14 shrink-0 rounded-lg object-cover"
                      />
                    )}
                    <p className="text-xs font-medium text-slate-700">{ex.text}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {assessment.recommendations?.cravings_note && (
            <AlertBox type="info" title="Appetite &amp; Cravings Note">
              {assessment.recommendations.cravings_note}
            </AlertBox>
          )}
        </div>
      )}

      {/* History */}
      {history.length > 0 && (
        <div className="clinical-card p-6">
          <div className="mb-3 flex items-center gap-2">
            <Clock className="h-4 w-4 text-slate-500" />
            <h2 className="font-display text-lg font-bold text-slate-900">Past Symptom Assessments</h2>
          </div>
          <div className="divide-y divide-slate-100">
            {history.slice(0, 6).map((item) => (
              <div key={item.id} className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm">
                <div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={item.severity} />
                    <span className="font-medium text-slate-900">
                      {(item.selected_symptoms || []).join(', ') || 'No symptoms listed'}
                    </span>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Duration: {item.duration_label} • Score: {item.assessment_score}
                  </p>
                </div>
                <span className="text-xs text-slate-400">
                  {new Date(item.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
