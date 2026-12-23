import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  Bot,
  Calculator,
  CheckCircle2,
  FileText,
  Scale,
  ShieldCheck,
  Sparkles,
  TrendingDown,
} from 'lucide-react';
import { api } from '../lib/api';
import { formatINR } from '../lib/format';
import { useAuth } from '../context/AuthContext';
import { Badge, DisclaimerNote } from '../components/UI';

const FEATURES = [
  {
    icon: Calculator,
    title: 'Precision Tax Calculator',
    desc: 'Covers salary, HRA (Rule 2A), business, rental, house property 24(b), interest, and Chapter VI-A deductions.',
  },
  {
    icon: Scale,
    title: 'Old vs New Comparison',
    desc: 'Instant side-by-side comparison with break-even deduction math and clear slab-by-slab explanations.',
  },
  {
    icon: Sparkles,
    title: 'Smart Tax Optimization',
    desc: 'Uncover unused 80C, 80D, 80CCD(1B), 80CCD(2), 80E, 80G & HRA opportunities with regime badges.',
  },
  {
    icon: Bot,
    title: 'AI Tax Assistant',
    desc: 'Ask natural-language tax questions grounded in your own income and deduction profile.',
  },
  {
    icon: FileText,
    title: 'Downloadable PDF Reports',
    desc: 'Generate polished executive tax summaries with charts, regime comparisons, and action plans.',
  },
  {
    icon: ShieldCheck,
    title: 'FY 2026-27 Ready & Secure',
    desc: 'Updated for Income-tax Act, 2025, 8-city HRA metro rule, bcrypt passwords, JWT auth & masked PAN.',
  },
];

export default function Home() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [quickSalary, setQuickSalary] = useState(1450000);
  const [quick80c, setQuick80c] = useState(150000);
  const [quickResult, setQuickResult] = useState(null);
  const [calcLoading, setCalcLoading] = useState(false);

  useEffect(() => {
    let active = true;
    const timer = setTimeout(async () => {
      setCalcLoading(true);
      try {
        const res = await api.calculatePublic({
          financial_year: '2026-27',
          age: 30,
          residential_status: 'resident',
          employment_type: 'salaried_private',
          city: 'Bengaluru',
          selected_regime: 'auto',
          save_to_history: false,
          save_inputs: false,
          income: { annual_salary: Number(quickSalary) || 0 },
          deductions: { sec_80c_epf_ppf: Number(quick80c) || 0 },
        });
        if (active) setQuickResult(res.result);
      } catch {
        // Silent fallback on landing widget
      } finally {
        if (active) setCalcLoading(false);
      }
    }, 250);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [quickSalary, quick80c]);

  return (
    <div className="space-y-10 pb-8">
      {/* Hero */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-brand-900 via-brand-800 to-emerald-700 text-white p-8 sm:p-12 shadow-xl">
        <div className="absolute -top-24 -right-24 w-72 h-72 rounded-full bg-emerald-400/20 blur-3xl" />
        <div className="absolute -bottom-24 -left-24 w-80 h-80 rounded-full bg-blue-400/20 blur-3xl" />

        <div className="relative grid lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-5">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 backdrop-blur px-3.5 py-1.5 text-xs font-semibold text-emerald-100 border border-white/20">
              <Sparkles className="w-3.5 h-3.5" />
              Updated for FY 2026-27 (AY 2027-28) · Income-tax Act, 2025
            </div>
            <h2 className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-tight">
              Plan Smarter.
              <br />
              <span className="text-emerald-300">Keep More of What You Earn.</span>
            </h2>
            <p className="text-blue-100 text-sm sm:text-base max-w-2xl leading-relaxed">
              Your intelligent Indian income tax workspace. Accurately calculate taxes across FY 2024-25 to
              FY 2026-27, compare Old vs New regimes side by side, discover eligible deductions, chat with
              TaxPilot AI, and export executive PDF reports.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              {user ? (
                <>
                  <button
                    type="button"
                    onClick={() => navigate('/dashboard')}
                    className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold px-5 py-3 text-sm shadow-lg transition"
                  >
                    Open Dashboard <ArrowRight className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate('/calculator')}
                    className="inline-flex items-center gap-2 rounded-xl bg-white/15 hover:bg-white/25 border border-white/25 text-white font-semibold px-5 py-3 text-sm transition"
                  >
                    <Calculator className="w-4 h-4" />
                    Income Tax Calculator
                  </button>
                </>
              ) : (
                <>
                  <Link
                    to="/register"
                    className="inline-flex items-center gap-2 rounded-xl bg-emerald-400 hover:bg-emerald-300 text-slate-950 font-bold px-5 py-3 text-sm shadow-lg transition"
                  >
                    Get Started Free <ArrowRight className="w-4 h-4" />
                  </Link>
                  <Link
                    to="/login"
                    className="inline-flex items-center gap-2 rounded-xl bg-white/15 hover:bg-white/25 border border-white/25 text-white font-semibold px-5 py-3 text-sm transition"
                  >
                    Sign In / Try Demo Account
                  </Link>
                </>
              )}
            </div>
            <div className="flex flex-wrap gap-x-6 gap-y-2 pt-3 text-xs text-blue-100">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-300" /> ₹12.75L zero-tax salaried threshold
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-300" /> 8-city 50% HRA metro rule
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-300" /> 14% Employer NPS in New Regime
              </span>
            </div>
          </div>

          {/* Live Quick Estimator Card */}
          <div className="lg:col-span-5">
            <div className="rounded-2xl bg-white text-slate-900 dark:bg-slate-900 dark:text-slate-100 p-6 shadow-2xl border border-white/30">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <p className="text-xs font-bold uppercase tracking-wider text-brand-700 dark:text-brand-400">
                    Live Preview
                  </p>
                  <h3 className="text-base font-extrabold">Instant FY 2026-27 Estimate</h3>
                </div>
                <Badge tone="green">Salaried</Badge>
              </div>

              <div className="space-y-4">
                <div>
                  <div className="flex justify-between text-xs font-semibold mb-1.5">
                    <span className="text-slate-600 dark:text-slate-300">Annual Salary</span>
                    <span className="text-brand-700 dark:text-brand-300">{formatINR(quickSalary)}</span>
                  </div>
                  <input
                    type="range"
                    min={400000}
                    max={4000000}
                    step={25000}
                    value={quickSalary}
                    onChange={(e) => setQuickSalary(Number(e.target.value))}
                    className="w-full accent-brand-700"
                  />
                </div>

                <div>
                  <div className="flex justify-between text-xs font-semibold mb-1.5">
                    <span className="text-slate-600 dark:text-slate-300">Old Regime 80C Deductions</span>
                    <span className="text-emerald-700 dark:text-emerald-400">{formatINR(quick80c)}</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={150000}
                    step={10000}
                    value={quick80c}
                    onChange={(e) => setQuick80c(Number(e.target.value))}
                    className="w-full accent-emerald-600"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3 pt-1">
                  <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3 border border-slate-200 dark:border-slate-700">
                    <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">New Regime Tax</p>
                    <p className="text-lg font-extrabold text-brand-700 dark:text-brand-300 mt-0.5">
                      {calcLoading || !quickResult ? '—' : formatINR(quickResult.new_regime.total_tax)}
                    </p>
                  </div>
                  <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-3 border border-slate-200 dark:border-slate-700">
                    <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">Old Regime Tax</p>
                    <p className="text-lg font-extrabold text-slate-800 dark:text-slate-100 mt-0.5">
                      {calcLoading || !quickResult ? '—' : formatINR(quickResult.old_regime.total_tax)}
                    </p>
                  </div>
                </div>

                {quickResult && (
                  <div className="rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 p-3 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <TrendingDown className="w-4 h-4 text-emerald-700 dark:text-emerald-400 shrink-0" />
                      <span className="text-xs font-bold text-emerald-900 dark:text-emerald-200">
                        {quickResult.recommended_regime.toUpperCase()} Regime Recommended
                      </span>
                    </div>
                    <span className="text-xs font-extrabold text-emerald-700 dark:text-emerald-300">
                      Save {formatINR(quickResult.estimated_savings)}
                    </span>
                  </div>
                )}

                <button
                  type="button"
                  onClick={() => navigate(user ? '/calculator' : '/register')}
                  className="w-full btn-primary"
                >
                  Open Full Calculator with HRA, 80D &amp; NPS
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Feature Grid */}
      <section className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-brand-700 dark:text-brand-400">
              Complete Tax Suite
            </p>
            <h3 className="text-2xl font-extrabold text-slate-900 dark:text-white">
              Everything you need to plan &amp; optimize Indian taxes
            </h3>
          </div>
          <Badge tone="blue">FY 2024-25 · 2025-26 · 2026-27</Badge>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="card-hover p-6 space-y-3">
              <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-brand-50 to-emerald-50 dark:from-brand-950 dark:to-emerald-950 border border-brand-100 dark:border-brand-900 flex items-center justify-center text-brand-700 dark:text-brand-300">
                <Icon className="w-5 h-5" />
              </div>
              <h4 className="font-bold text-slate-900 dark:text-white">{title}</h4>
              <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Key FY 2026-27 Official Snapshot */}
      <section className="card p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
          <div>
            <h3 className="text-lg font-extrabold text-slate-900 dark:text-white">
              FY 2026-27 (AY 2027-28) New Tax Regime Slabs at a Glance
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Configurable in backend/app/tax_rules.json · Verified against official Income Tax Department provisions
            </p>
          </div>
          <Badge tone="green">Default Regime</Badge>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3">
          {[
            ['Up to ₹4L', 'Nil'],
            ['₹4L – ₹8L', '5%'],
            ['₹8L – ₹12L', '10%'],
            ['₹12L – ₹16L', '15%'],
            ['₹16L – ₹20L', '20%'],
            ['₹20L – ₹24L', '25%'],
            ['Above ₹24L', '30%'],
          ].map(([range, rate]) => (
            <div
              key={range}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/60 p-3 text-center"
            >
              <p className="text-[11px] font-medium text-slate-500 dark:text-slate-400">{range}</p>
              <p className="text-lg font-extrabold text-brand-700 dark:text-brand-300 mt-1">{rate}</p>
            </div>
          ))}
        </div>
      </section>

      <DisclaimerNote />
    </div>
  );
}
