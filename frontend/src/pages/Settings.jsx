import { useEffect, useState } from 'react';
import { BookOpen, Moon, Save, Settings as SettingsIcon, Sun } from 'lucide-react';
import { api } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { Badge, ErrorBanner, LoadingState, SuccessBanner } from '../components/UI';

export default function Settings() {
  const { refreshProfile } = useAuth();
  const { theme, setTheme } = useTheme();
  const [form, setForm] = useState(null);
  const [rules, setRules] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  useEffect(() => {
    Promise.all([api.getProfile(), api.getRules()])
      .then(([prof, r]) => {
        setForm(prof);
        setRules(r);
      })
      .catch((err) => setError(err.message || 'Could not load settings.'))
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
        age: form.age,
        residential_status: form.residential_status,
        employment_type: form.employment_type,
        city: form.city,
        financial_year: form.financial_year,
        preferred_regime: form.preferred_regime,
        pan_masked: form.pan_masked,
        phone: form.phone,
        theme,
        email_reminders: form.email_reminders,
        auto_save_calcs: form.auto_save_calcs,
      });
      setForm(updated);
      await refreshProfile();
      setSuccess('Preferences saved successfully.');
    } catch (err) {
      setError(err.message || 'Failed to save preferences.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState message="Loading preferences & tax rules..." />;
  if (!form) return <ErrorBanner message={error} />;

  const activeRule = rules?.financial_years?.[form.financial_year];

  return (
    <div className="max-w-4xl space-y-6">
      <div>
        <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
          <SettingsIcon className="w-6 h-6 text-brand-700 dark:text-brand-400" />
          Settings &amp; Tax Rules Configuration
        </h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
          Customize appearance, default financial year, regime preferences, and inspect official tax rules.
        </p>
      </div>

      <ErrorBanner message={error} />
      <SuccessBanner message={success} />

      <form onSubmit={handleSave} className="card p-6 space-y-6">
        {/* Theme Selector */}
        <div className="space-y-3">
          <h3 className="font-bold text-slate-900 dark:text-white text-sm">Appearance</h3>
          <div className="grid grid-cols-2 gap-3 max-w-sm">
            <button
              type="button"
              onClick={() => setTheme('light')}
              className={`rounded-xl border p-3.5 flex items-center gap-2.5 text-sm font-semibold transition ${
                theme === 'light'
                  ? 'border-brand-600 bg-brand-50 text-brand-800'
                  : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'
              }`}
            >
              <Sun className="w-4 h-4 text-amber-500" /> Light Mode
            </button>
            <button
              type="button"
              onClick={() => setTheme('dark')}
              className={`rounded-xl border p-3.5 flex items-center gap-2.5 text-sm font-semibold transition ${
                theme === 'dark'
                  ? 'border-brand-500 bg-brand-950/60 text-brand-200'
                  : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'
              }`}
            >
              <Moon className="w-4 h-4 text-indigo-400" /> Dark Mode
            </button>
          </div>
        </div>

        <div className="grid sm:grid-cols-2 gap-4 border-t border-slate-100 dark:border-slate-800 pt-5">
          <div>
            <label className="label-text">Default Financial Year</label>
            <select
              value={form.financial_year}
              onChange={(e) => setForm({ ...form, financial_year: e.target.value })}
              className="input-field"
            >
              <option value="2026-27">FY 2026-27 (AY 2027-28)</option>
              <option value="2025-26">FY 2025-26 (AY 2026-27)</option>
              <option value="2024-25">FY 2024-25 (AY 2025-26)</option>
            </select>
          </div>
          <div>
            <label className="label-text">Preferred Tax Regime</label>
            <select
              value={form.preferred_regime}
              onChange={(e) => setForm({ ...form, preferred_regime: e.target.value })}
              className="input-field"
            >
              <option value="auto">Auto-Recommend Lowest Tax</option>
              <option value="new">Always Show New Tax Regime</option>
              <option value="old">Always Show Old Tax Regime</option>
            </select>
          </div>
        </div>

        <div className="space-y-3 border-t border-slate-100 dark:border-slate-800 pt-5">
          <label className="flex items-center justify-between gap-4 cursor-pointer">
            <div>
              <p className="text-sm font-semibold text-slate-900 dark:text-white">
                Auto-save calculations to history
              </p>
              <p className="text-xs text-slate-500">Keep a timeline of scenario comparisons for review</p>
            </div>
            <input
              type="checkbox"
              checked={form.auto_save_calcs}
              onChange={(e) => setForm({ ...form, auto_save_calcs: e.target.checked })}
              className="w-4 h-4 accent-brand-700"
            />
          </label>
          <label className="flex items-center justify-between gap-4 cursor-pointer">
            <div>
              <p className="text-sm font-semibold text-slate-900 dark:text-white">
                Tax-saving deadline reminders
              </p>
              <p className="text-xs text-slate-500">Remind before advance tax and March 31 deadlines</p>
            </div>
            <input
              type="checkbox"
              checked={form.email_reminders}
              onChange={(e) => setForm({ ...form, email_reminders: e.target.checked })}
              className="w-4 h-4 accent-brand-700"
            />
          </label>
        </div>

        <button type="submit" disabled={saving} className="btn-primary">
          <Save className="w-4 h-4" />
          {saving ? 'Saving...' : 'Save Preferences'}
        </button>
      </form>

      {/* Official Tax Rules Reference Viewer */}
      {activeRule && (
        <div className="card p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <BookOpen className="w-4 h-4 text-brand-600" />
              Active Tax Rules Reference — {activeRule.label}
            </h3>
            <Badge tone="green">Verified {rules.metadata.last_verified}</Badge>
          </div>
          <p className="text-xs text-slate-600 dark:text-slate-400">
            <strong>Governing Law:</strong> {activeRule.governing_act}
          </p>
          <div className="grid sm:grid-cols-2 gap-4 text-xs">
            <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-4 space-y-1.5">
              <p className="font-bold text-brand-700 dark:text-brand-300">New Tax Regime</p>
              <p>Standard Deduction: ₹{activeRule.new_regime.standard_deduction.toLocaleString('en-IN')}</p>
              <p>
                Rebate u/s 87A: Up to ₹{activeRule.new_regime.rebate_87a.max_rebate.toLocaleString('en-IN')} (taxable ≤ ₹
                {activeRule.new_regime.rebate_87a.max_taxable_income.toLocaleString('en-IN')})
              </p>
              <p>Employer NPS 80CCD(2): {activeRule.deduction_caps.sec_80ccd_2_new_pct * 100}% of Basic+DA</p>
            </div>
            <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-4 space-y-1.5">
              <p className="font-bold text-slate-800 dark:text-slate-100">Old Tax Regime</p>
              <p>Standard Deduction: ₹{activeRule.old_regime.standard_deduction.toLocaleString('en-IN')}</p>
              <p>
                Rebate u/s 87A: Up to ₹{activeRule.old_regime.rebate_87a.max_rebate.toLocaleString('en-IN')} (taxable ≤ ₹
                {activeRule.old_regime.rebate_87a.max_taxable_income.toLocaleString('en-IN')})
              </p>
              <p>HRA 50% Metro Cities: {activeRule.hra_metro_cities.join(', ')}</p>
            </div>
          </div>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            Rules are stored cleanly in <code>backend/app/tax_rules.json</code> so slabs, rebate limits, and deduction caps can be updated easily whenever new Finance Acts are enacted.
          </p>
        </div>
      )}
    </div>
  );
}
