import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Briefcase,
  Calculator as CalcIcon,
  CheckCircle2,
  Home as HomeIcon,
  PiggyBank,
  Save,
  Scale,
  Sparkles,
  Wallet,
} from 'lucide-react';
import { api } from '../lib/api';
import { formatINR, INDIAN_CITIES } from '../lib/format';
import { useAuth } from '../context/AuthContext';
import {
  Badge,
  DisclaimerNote,
  ErrorBanner,
  LoadingState,
  SuccessBanner,
} from '../components/UI';

const METRO_FY26 = ['Delhi', 'Mumbai', 'Kolkata', 'Chennai', 'Bengaluru', 'Hyderabad', 'Pune', 'Ahmedabad'];
const METRO_LEGACY = ['Delhi', 'Mumbai', 'Kolkata', 'Chennai'];

function NumberField({ label, value, onChange, helper, max, placeholder = '0' }) {
  return (
    <div>
      <label className="label-text">{label}</label>
      <div className="relative">
        <span className="absolute left-3.5 top-2.5 text-sm font-semibold text-slate-400">₹</span>
        <input
          type="number"
          min={0}
          max={max}
          step="any"
          value={value === 0 ? '' : value}
          onChange={(e) => {
            const raw = e.target.value;
            if (raw === '') return onChange(0);
            const num = Math.max(0, Number(raw));
            if (Number.isFinite(num)) onChange(num);
          }}
          placeholder={placeholder}
          className="input-field pl-8"
        />
      </div>
      {helper && <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-1">{helper}</p>}
    </div>
  );
}

export default function Calculator() {
  const { refreshProfile } = useAuth();
  const [financialYear, setFinancialYear] = useState('2026-27');
  const [meta, setMeta] = useState({
    age: 30,
    residential_status: 'resident',
    employment_type: 'salaried_private',
    city: 'Bengaluru',
    selected_regime: 'auto',
  });
  const [income, setIncome] = useState({
    annual_salary: 0,
    basic_salary: 0,
    dearness_allowance: 0,
    hra_received: 0,
    rent_paid: 0,
    is_metro: true,
    other_allowances: 0,
    employer_nps: 0,
    employer_epf: 0,
    professional_tax: 0,
    business_income: 0,
    rental_income: 0,
    municipal_taxes_paid: 0,
    home_loan_interest_let_out: 0,
    home_loan_interest_self_occupied: 0,
    interest_income_savings: 0,
    interest_income_fd: 0,
    other_income: 0,
  });
  const [deductions, setDeductions] = useState({
    sec_80c_epf_ppf: 0,
    sec_80c_elss: 0,
    sec_80c_lic: 0,
    sec_80c_home_principal: 0,
    sec_80c_others: 0,
    sec_80ccd_1b_nps: 0,
    sec_80d_self_family: 0,
    sec_80d_self_senior: false,
    sec_80d_parents: 0,
    sec_80d_parents_senior: false,
    sec_80d_preventive: 0,
    sec_80e_education_interest: 0,
    sec_80g_100_no_limit: 0,
    sec_80g_50_no_limit: 0,
    sec_80g_100_with_limit: 0,
    sec_80g_50_with_limit: 0,
    other_chapter_via_old: 0,
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [calculating, setCalculating] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadData = useCallback(async (fyOverride) => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getTaxData(fyOverride);
      setFinancialYear(data.financial_year);
      setMeta({
        age: data.profile.age,
        residential_status: data.profile.residential_status,
        employment_type: data.profile.employment_type,
        city: data.profile.city,
        selected_regime: data.profile.preferred_regime || 'auto',
      });
      setIncome((prev) => ({ ...prev, ...data.income }));
      setDeductions((prev) => ({ ...prev, ...data.deductions }));

      // Also run initial preview without saving extra history item
      const calcRes = await api.calculate({
        financial_year: data.financial_year,
        age: data.profile.age,
        residential_status: data.profile.residential_status,
        employment_type: data.profile.employment_type,
        city: data.profile.city,
        selected_regime: data.profile.preferred_regime || 'auto',
        income: data.income,
        deductions: data.deductions,
        save_to_history: false,
        save_inputs: false,
      });
      setResult(calcRes.result);
    } catch (err) {
      setError(err.message || 'Could not load tax calculator data.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const setInc = (k, v) => setIncome((p) => ({ ...p, [k]: v }));
  const setDed = (k, v) => setDeductions((p) => ({ ...p, [k]: v }));

  const metroList = financialYear === '2026-27' ? METRO_FY26 : METRO_LEGACY;
  const cityIsMetro = metroList.map((c) => c.toLowerCase()).includes((meta.city || '').toLowerCase());

  const handleCalculate = async (e) => {
    e?.preventDefault();
    setError('');
    setSuccess('');
    if (meta.age < 18 || meta.age > 110) {
      setError('Please enter a valid age between 18 and 110.');
      return;
    }
    setCalculating(true);
    try {
      const res = await api.calculate({
        financial_year: financialYear,
        age: Number(meta.age),
        residential_status: meta.residential_status,
        employment_type: meta.employment_type,
        city: meta.city,
        selected_regime: meta.selected_regime,
        income,
        deductions,
        save_to_history: true,
        save_inputs: true,
      });
      setResult(res.result);
      await refreshProfile();
      setSuccess(
        `Saved & calculated for ${res.result.fy_label}! ${res.result.recommended_regime.toUpperCase()} Regime recommended (saves ${formatINR(res.result.estimated_savings)}).`
      );
    } catch (err) {
      setError(err.message || 'Tax calculation failed. Please check your entries.');
    } finally {
      setCalculating(false);
    }
  };

  const total80cEntered =
    Number(deductions.sec_80c_epf_ppf) +
    Number(deductions.sec_80c_elss) +
    Number(deductions.sec_80c_lic) +
    Number(deductions.sec_80c_home_principal) +
    Number(deductions.sec_80c_others);

  if (loading) return <LoadingState message="Loading your saved income & deductions..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
            <CalcIcon className="w-6 h-6 text-brand-700 dark:text-brand-400" />
            Income Tax Calculator
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Enter your annual income and deductions. We compute both Old and New regimes accurately.
          </p>
        </div>
        <select
          value={financialYear}
          onChange={(e) => {
            const nextFy = e.target.value;
            setFinancialYear(nextFy);
            loadData(nextFy);
          }}
          className="input-field w-auto text-xs font-bold"
        >
          <option value="2026-27">FY 2026-27 (AY 2027-28)</option>
          <option value="2025-26">FY 2025-26 (AY 2026-27)</option>
          <option value="2024-25">FY 2024-25 (AY 2025-26)</option>
        </select>
      </div>

      <ErrorBanner message={error} />
      <SuccessBanner message={success} />

      <form onSubmit={handleCalculate} className="grid xl:grid-cols-12 gap-6 items-start">
        {/* Left Form Column */}
        <div className="xl:col-span-8 space-y-6">
          {/* Taxpayer Profile */}
          <div className="card p-6 space-y-4">
            <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Briefcase className="w-4 h-4 text-brand-600" /> Taxpayer Details
            </h3>
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div>
                <label className="label-text">Age (Years)</label>
                <input
                  type="number"
                  min={18}
                  max={110}
                  value={meta.age}
                  onChange={(e) => setMeta({ ...meta, age: Number(e.target.value) })}
                  className="input-field"
                />
              </div>
              <div>
                <label className="label-text">Employment Type</label>
                <select
                  value={meta.employment_type}
                  onChange={(e) => setMeta({ ...meta, employment_type: e.target.value })}
                  className="input-field"
                >
                  <option value="salaried_private">Salaried (Private)</option>
                  <option value="salaried_govt">Salaried (Govt)</option>
                  <option value="self_employed">Self-Employed / Business</option>
                  <option value="pensioner">Pensioner</option>
                </select>
              </div>
              <div>
                <label className="label-text">City of Residence</label>
                <select
                  value={meta.city}
                  onChange={(e) => {
                    const c = e.target.value;
                    setMeta({ ...meta, city: c });
                    setInc('is_metro', metroList.map((m) => m.toLowerCase()).includes(c.toLowerCase()));
                  }}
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
                <label className="label-text">Residential Status</label>
                <select
                  value={meta.residential_status}
                  onChange={(e) => setMeta({ ...meta, residential_status: e.target.value })}
                  className="input-field"
                >
                  <option value="resident">Resident Indian</option>
                  <option value="rnor">RNOR</option>
                  <option value="non_resident">NRI</option>
                </select>
              </div>
            </div>
          </div>

          {/* Salary & HRA */}
          <div className="card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <Wallet className="w-4 h-4 text-brand-600" /> Salary &amp; Allowances
              </h3>
              <Badge tone={cityIsMetro ? 'green' : 'slate'}>
                HRA Cap: {cityIsMetro || income.is_metro ? '50% Metro' : '40% Non-Metro'}
              </Badge>
            </div>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
              <NumberField
                label="Annual Salary (excl. HRA & Other)"
                value={income.annual_salary}
                onChange={(v) => setInc('annual_salary', v)}
                helper="Base + bonus + taxable components"
              />
              <NumberField
                label="Basic Salary (for HRA & NPS)"
                value={income.basic_salary}
                onChange={(v) => setInc('basic_salary', v)}
                helper="If 0, defaults to 50% of salary"
              />
              <NumberField
                label="Dearness Allowance (DA)"
                value={income.dearness_allowance}
                onChange={(v) => setInc('dearness_allowance', v)}
              />
              <NumberField
                label="House Rent Allowance (HRA)"
                value={income.hra_received}
                onChange={(v) => setInc('hra_received', v)}
              />
              <NumberField
                label="Annual Rent Paid"
                value={income.rent_paid}
                onChange={(v) => setInc('rent_paid', v)}
                helper="Used for Sec 10(13A) (Old Regime)"
              />
              <NumberField
                label="Other Allowances"
                value={income.other_allowances}
                onChange={(v) => setInc('other_allowances', v)}
                helper="Special, conveyance, etc."
              />
              <NumberField
                label="Employer NPS u/s 80CCD(2)"
                value={income.employer_nps}
                onChange={(v) => setInc('employer_nps', v)}
                helper="Saves tax in BOTH regimes (up to 14%)"
              />
              <NumberField
                label="Employer EPF (for ₹7.5L cap check)"
                value={income.employer_epf}
                onChange={(v) => setInc('employer_epf', v)}
              />
              <NumberField
                label="Professional Tax Paid"
                value={income.professional_tax}
                onChange={(v) => setInc('professional_tax', v)}
                max={2500}
                helper="Capped at ₹2,500 (Old Regime)"
              />
            </div>
            <label className="inline-flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={cityIsMetro || income.is_metro}
                onChange={(e) => setInc('is_metro', e.target.checked)}
                className="rounded accent-brand-700"
              />
              Rented home is in a metro city ({metroList.join(', ')})
            </label>
          </div>

          {/* Business, Rental & Other Income */}
          <div className="card p-6 space-y-4">
            <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <HomeIcon className="w-4 h-4 text-emerald-600" /> Business, Rental, Interest &amp; Other Income
            </h3>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
              <NumberField
                label="Business / Freelance Profit"
                value={income.business_income}
                onChange={(v) => setInc('business_income', v)}
              />
              <NumberField
                label="Annual Rental Income"
                value={income.rental_income}
                onChange={(v) => setInc('rental_income', v)}
                helper="30% standard deduction applied"
              />
              <NumberField
                label="Municipal Taxes Paid"
                value={income.municipal_taxes_paid}
                onChange={(v) => setInc('municipal_taxes_paid', v)}
              />
              <NumberField
                label="Home Loan Interest (Let-out)"
                value={income.home_loan_interest_let_out}
                onChange={(v) => setInc('home_loan_interest_let_out', v)}
              />
              <NumberField
                label="Home Loan Interest — Sec 24(b)"
                value={income.home_loan_interest_self_occupied}
                onChange={(v) => setInc('home_loan_interest_self_occupied', v)}
                helper="Self-occupied: max ₹2L (Old only)"
              />
              <NumberField
                label="Savings Account Interest"
                value={income.interest_income_savings}
                onChange={(v) => setInc('interest_income_savings', v)}
                helper="80TTA ₹10k / 80TTB ₹50k (Old)"
              />
              <NumberField
                label="FD / RD Interest Income"
                value={income.interest_income_fd}
                onChange={(v) => setInc('interest_income_fd', v)}
              />
              <NumberField
                label="Other Income (Dividends, etc.)"
                value={income.other_income}
                onChange={(v) => setInc('other_income', v)}
              />
            </div>
          </div>

          {/* Chapter VI-A Deductions */}
          <div className="card p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
                <PiggyBank className="w-4 h-4 text-emerald-600" /> Tax-Saving Deductions (Chapter VI-A)
              </h3>
              <Badge tone="amber">Old Regime Only (except 80CCD(2))</Badge>
            </div>

            <div>
              <div className="flex justify-between items-center mb-2">
                <p className="text-xs font-bold text-slate-700 dark:text-slate-200">
                  Section 80C Investments (Combined Cap: ₹1,50,000)
                </p>
                <span className={`text-xs font-bold ${total80cEntered > 150000 ? 'text-amber-600' : 'text-emerald-600'}`}>
                  {formatINR(total80cEntered)} / ₹1,50,000
                </span>
              </div>
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
                <NumberField label="EPF / PPF / VPF" value={deductions.sec_80c_epf_ppf} onChange={(v) => setDed('sec_80c_epf_ppf', v)} />
                <NumberField label="ELSS Mutual Funds" value={deductions.sec_80c_elss} onChange={(v) => setDed('sec_80c_elss', v)} />
                <NumberField label="Life Insurance (LIC / Term)" value={deductions.sec_80c_lic} onChange={(v) => setDed('sec_80c_lic', v)} />
                <NumberField label="Home Loan Principal" value={deductions.sec_80c_home_principal} onChange={(v) => setDed('sec_80c_home_principal', v)} />
                <NumberField label="Tuition Fees / NSC / Others" value={deductions.sec_80c_others} onChange={(v) => setDed('sec_80c_others', v)} />
              </div>
            </div>

            <div className="border-t border-slate-100 dark:border-slate-800 pt-4">
              <p className="text-xs font-bold text-slate-700 dark:text-slate-200 mb-3">
                NPS, Health Insurance (80D), Education Loan (80E) &amp; Donations (80G)
              </p>
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
                <NumberField
                  label="80CCD(1B) Self NPS"
                  value={deductions.sec_80ccd_1b_nps}
                  onChange={(v) => setDed('sec_80ccd_1b_nps', v)}
                  helper="Additional max ₹50,000"
                />
                <NumberField
                  label="80D Self & Family"
                  value={deductions.sec_80d_self_family}
                  onChange={(v) => setDed('sec_80d_self_family', v)}
                  helper={deductions.sec_80d_self_senior || meta.age >= 60 ? 'Max ₹50,000 (Senior)' : 'Max ₹25,000'}
                />
                <NumberField
                  label="80D Parents"
                  value={deductions.sec_80d_parents}
                  onChange={(v) => setDed('sec_80d_parents', v)}
                  helper={deductions.sec_80d_parents_senior ? 'Max ₹50,000 (Senior)' : 'Max ₹25,000'}
                />
                <NumberField
                  label="80D Preventive Check-up"
                  value={deductions.sec_80d_preventive}
                  onChange={(v) => setDed('sec_80d_preventive', v)}
                  helper="Sub-limit ₹5,000 within 80D cap"
                />
                <NumberField
                  label="80E Education Loan Interest"
                  value={deductions.sec_80e_education_interest}
                  onChange={(v) => setDed('sec_80e_education_interest', v)}
                  helper="No monetary cap (up to 8 yrs)"
                />
                <NumberField
                  label="80G Donations (100% no limit)"
                  value={deductions.sec_80g_100_no_limit}
                  onChange={(v) => setDed('sec_80g_100_no_limit', v)}
                />
                <NumberField
                  label="80G Donations (50% no limit)"
                  value={deductions.sec_80g_50_no_limit}
                  onChange={(v) => setDed('sec_80g_50_no_limit', v)}
                />
                <NumberField
                  label="80G Donations (Qualifying limit)"
                  value={deductions.sec_80g_50_with_limit}
                  onChange={(v) => setDed('sec_80g_50_with_limit', v)}
                  helper="50% subject to 10% Adj. GTI"
                />
                <NumberField
                  label="Other Ch. VI-A (80DD/80U/etc.)"
                  value={deductions.other_chapter_via_old}
                  onChange={(v) => setDed('other_chapter_via_old', v)}
                />
              </div>
              <div className="flex flex-wrap gap-5 mt-3 text-xs text-slate-600 dark:text-slate-300">
                <label className="inline-flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={deductions.sec_80d_self_senior}
                    onChange={(e) => setDed('sec_80d_self_senior', e.target.checked)}
                    className="rounded accent-brand-700"
                  />
                  Self/Spouse is Senior Citizen (60+)
                </label>
                <label className="inline-flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={deductions.sec_80d_parents_senior}
                    onChange={(e) => setDed('sec_80d_parents_senior', e.target.checked)}
                    className="rounded accent-brand-700"
                  />
                  Parents are Senior Citizens (60+)
                </label>
              </div>
            </div>
          </div>

          <button type="submit" disabled={calculating} className="w-full sm:w-auto btn-primary py-3 px-8 text-sm">
            <Save className="w-4 h-4" />
            {calculating ? 'Calculating & Saving...' : 'Calculate Tax & Save Scenario'}
          </button>
        </div>

        {/* Sticky Live Summary Panel */}
        <div className="xl:col-span-4 xl:sticky xl:top-20 space-y-4">
          {result ? (
            <div className="card p-6 space-y-5 border-t-4 border-t-brand-700">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-brand-700 dark:text-brand-400">
                    Computed Result
                  </p>
                  <h3 className="text-lg font-extrabold text-slate-900 dark:text-white">
                    {result.fy_label}
                  </h3>
                </div>
                <Badge tone="green">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  {result.recommended_regime.toUpperCase()} Best
                </Badge>
              </div>

              <div className="rounded-xl bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200 dark:border-emerald-800 p-4 text-center">
                <p className="text-xs font-semibold text-emerald-800 dark:text-emerald-300">
                  Estimated Savings with {result.recommended_regime.toUpperCase()} Regime
                </p>
                <p className="text-3xl font-extrabold text-emerald-700 dark:text-emerald-300 mt-1">
                  {formatINR(result.estimated_savings)}
                </p>
              </div>

              <div className="grid grid-cols-2 gap-3">
                {['old_regime', 'new_regime'].map((key) => {
                  const r = result[key];
                  const isBest = result.recommended_regime === r.regime;
                  return (
                    <div
                      key={key}
                      className={`rounded-xl p-3.5 border ${
                        isBest
                          ? 'border-emerald-400 bg-emerald-50/40 dark:bg-emerald-950/20'
                          : 'border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/40'
                      }`}
                    >
                      <p className="text-[11px] font-bold uppercase text-slate-500 dark:text-slate-400">
                        {r.regime} Regime
                      </p>
                      <p className="text-lg font-extrabold text-slate-900 dark:text-white mt-1">
                        {formatINR(r.total_tax)}
                      </p>
                      <p className="text-[10px] text-slate-500 mt-0.5">
                        Eff. rate: {r.effective_tax_rate}%
                      </p>
                    </div>
                  );
                })}
              </div>

              <div className="space-y-2 text-xs border-t border-slate-100 dark:border-slate-800 pt-4">
                {[
                  ['Gross Total Income', formatINR(result.old_regime.gross_total_unadjusted), formatINR(result.new_regime.gross_total_unadjusted)],
                  ['Exemptions & Deductions', formatINR(result.old_regime.total_exemptions_and_deductions), formatINR(result.new_regime.total_exemptions_and_deductions)],
                  ['Taxable Income', formatINR(result.old_regime.taxable_income), formatINR(result.new_regime.taxable_income)],
                  ['Slab Income Tax', formatINR(result.old_regime.slab_tax), formatINR(result.new_regime.slab_tax)],
                  ['Rebate u/s 87A', `-${formatINR(result.old_regime.rebate_87a)}`, `-${formatINR(result.new_regime.rebate_87a)}`],
                  ['Health & Edu. Cess (4%)', formatINR(result.old_regime.cess), formatINR(result.new_regime.cess)],
                ].map(([label, oldVal, newVal]) => (
                  <div key={label} className="grid grid-cols-3 gap-2 py-1">
                    <span className="text-slate-600 dark:text-slate-400 truncate">{label}</span>
                    <span className="text-right font-semibold text-slate-800 dark:text-slate-200">{oldVal}</span>
                    <span className="text-right font-semibold text-brand-700 dark:text-brand-300">{newVal}</span>
                  </div>
                ))}
                <div className="grid grid-cols-3 gap-2 pt-2 border-t border-slate-200 dark:border-slate-700 font-bold text-slate-900 dark:text-white">
                  <span>Final Tax</span>
                  <span className="text-right">{formatINR(result.old_regime.total_tax)}</span>
                  <span className="text-right text-emerald-700 dark:text-emerald-400">{formatINR(result.new_regime.total_tax)}</span>
                </div>
              </div>

              <div className="space-y-2 pt-1">
                <Link to="/comparison" className="w-full btn-secondary text-xs">
                  <Scale className="w-3.5 h-3.5" /> View Side-by-Side Comparison
                </Link>
                <Link to="/optimization" className="w-full btn-emerald text-xs">
                  <Sparkles className="w-3.5 h-3.5" /> Optimize Remaining Deductions
                </Link>
              </div>
            </div>
          ) : null}

          <DisclaimerNote />
        </div>
      </form>
    </div>
  );
}
