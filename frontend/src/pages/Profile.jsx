import { useEffect, useState } from 'react';
import { Save, Shield, User } from 'lucide-react';
import { api } from '../lib/api';
import { INDIAN_CITIES } from '../lib/format';
import { useAuth } from '../context/AuthContext';
import { Badge, ErrorBanner, LoadingState, SuccessBanner } from '../components/UI';

const METRO_FY26 = ['Delhi', 'Mumbai', 'Kolkata', 'Chennai', 'Bengaluru', 'Hyderabad', 'Pune', 'Ahmedabad'];

export default function Profile() {
  const { refreshProfile } = useAuth();
  const [form, setForm] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    api
      .getProfile()
      .then((data) => setForm(data))
      .catch((err) => setError(err.message || 'Could not load profile.'))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setSaving(true);
    try {
      const updated = await api.updateProfile({
        full_name: form.full_name,
        age: Number(form.age),
        residential_status: form.residential_status,
        employment_type: form.employment_type,
        city: form.city,
        financial_year: form.financial_year,
        preferred_regime: form.preferred_regime,
        pan_masked: form.pan_masked,
        phone: form.phone,
        theme: form.theme,
        email_reminders: form.email_reminders,
        auto_save_calcs: form.auto_save_calcs,
      });
      setForm(updated);
      await refreshProfile();
      setSuccess('Profile updated successfully. Full PAN inputs are automatically masked for your security.');
    } catch (err) {
      setError(err.message || 'Failed to update profile.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState message="Loading taxpayer profile..." />;
  if (!form) return <ErrorBanner message={error} />;

  const isMetro = METRO_FY26.map((c) => c.toLowerCase()).includes((form.city || '').toLowerCase());
  const ageGroup =
    form.age >= 80 ? 'Super Senior (80+)' : form.age >= 60 ? 'Senior Citizen (60–79)' : 'Individual (< 60)';

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
          <User className="w-6 h-6 text-brand-700 dark:text-brand-400" />
          Taxpayer Profile
        </h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Your age, city, employment, and residential status directly personalize your tax calculations.
        </p>
      </div>

      <ErrorBanner message={error} />
      <SuccessBanner message={success} />

      <form onSubmit={handleSave} className="card p-6 sm:p-8 space-y-6">
        <div className="flex flex-wrap items-center gap-4 pb-5 border-b border-slate-100 dark:border-slate-800">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-brand-700 to-emerald-600 text-white text-2xl font-extrabold flex items-center justify-center shadow-md">
            {form.full_name?.charAt(0)?.toUpperCase() || 'U'}
          </div>
          <div>
            <h3 className="text-lg font-extrabold text-slate-900 dark:text-white">{form.full_name}</h3>
            <p className="text-sm text-slate-500 dark:text-slate-400">{form.email}</p>
            <div className="flex flex-wrap gap-2 mt-2">
              <Badge tone="blue">{ageGroup}</Badge>
              <Badge tone={isMetro ? 'green' : 'slate'}>
                {form.city} · {isMetro ? '50% HRA Metro' : '40% Non-Metro'}
              </Badge>
            </div>
          </div>
        </div>

        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <label className="label-text">Full Name</label>
            <input
              type="text"
              required
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="input-field"
            />
          </div>
          <div>
            <label className="label-text">Email (Account ID)</label>
            <input type="email" disabled value={form.email} className="input-field opacity-70 cursor-not-allowed" />
          </div>
          <div>
            <label className="label-text">Age (Years)</label>
            <input
              type="number"
              min={18}
              max={110}
              required
              value={form.age}
              onChange={(e) => setForm({ ...form, age: Number(e.target.value) })}
              className="input-field"
            />
          </div>
          <div>
            <label className="label-text">City of Residence</label>
            <select
              value={form.city}
              onChange={(e) => setForm({ ...form, city: e.target.value })}
              className="input-field"
            >
              {INDIAN_CITIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label-text">Employment Type</label>
            <select
              value={form.employment_type}
              onChange={(e) => setForm({ ...form, employment_type: e.target.value })}
              className="input-field"
            >
              <option value="salaried_private">Salaried (Private Sector)</option>
              <option value="salaried_govt">Salaried (Government)</option>
              <option value="self_employed">Self-Employed / Business</option>
              <option value="pensioner">Pensioner / Retired</option>
            </select>
          </div>
          <div>
            <label className="label-text">Residential Status</label>
            <select
              value={form.residential_status}
              onChange={(e) => setForm({ ...form, residential_status: e.target.value })}
              className="input-field"
            >
              <option value="resident">Resident Indian</option>
              <option value="rnor">RNOR</option>
              <option value="non_resident">Non-Resident Indian (NRI)</option>
            </select>
          </div>
          <div>
            <label className="label-text">Phone Number (Optional)</label>
            <input
              type="text"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              placeholder="+91 98765 43210"
              className="input-field"
            />
          </div>
          <div>
            <label className="label-text">PAN (Auto-masked for privacy)</label>
            <input
              type="text"
              value={form.pan_masked}
              onChange={(e) => setForm({ ...form, pan_masked: e.target.value.toUpperCase() })}
              placeholder="e.g., ABCDE1234F → XXXXXX234F"
              className="input-field"
            />
          </div>
        </div>

        <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 p-3.5 flex items-start gap-2.5 text-xs text-slate-600 dark:text-slate-300">
          <Shield className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
          <span>
            For your security, SmartTax AI never stores your full PAN, Aadhaar, or bank account numbers. Only the last 4 characters are kept masked for PDF report labels.
          </span>
        </div>

        <button type="submit" disabled={saving} className="btn-primary">
          <Save className="w-4 h-4" />
          {saving ? 'Saving...' : 'Save Profile Changes'}
        </button>
      </form>
    </div>
  );
}
