import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  ArrowUpRight,
  Bot,
  Calculator,
  FileText,
  IndianRupee,
  Scale,
  Sparkles,
  TrendingDown,
  Wallet,
} from 'lucide-react';
import { api } from '../lib/api';
import { formatDateTime, formatINR, formatINRCompact } from '../lib/format';
import { Badge, DisclaimerNote, ErrorBanner, LoadingState, StatCard } from '../components/UI';

const PIE_COLORS = ['#1d4ed8', '#059669', '#0ea5e9', '#6366f1', '#f59e0b'];

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [fy, setFy] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async (selectedFy) => {
    setLoading(true);
    setError('');
    try {
      const res = await api.getDashboard(selectedFy || undefined);
      setData(res);
      if (!selectedFy) setFy(res.profile.financial_year);
    } catch (err) {
      setError(err.message || 'Failed to load dashboard data.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <LoadingState message="Building your tax intelligence dashboard..." />;
  if (error) return <ErrorBanner message={error} onRetry={() => load(fy)} />;
  if (!data) return null;

  const { kpis, calculation, recent_calculations } = data;
  const compareChartData = [
    {
      metric: 'Taxable Income',
      'Old Regime': calculation.old_regime.taxable_income,
      'New Regime': calculation.new_regime.taxable_income,
    },
    {
      metric: 'Deductions',
      'Old Regime': calculation.old_regime.total_exemptions_and_deductions,
      'New Regime': calculation.new_regime.total_exemptions_and_deductions,
    },
    {
      metric: 'Total Tax',
      'Old Regime': calculation.old_regime.total_tax,
      'New Regime': calculation.new_regime.total_tax,
    },
  ];

  const hasIncome = kpis.annual_income > 0;

  return (
    <div className="space-y-6">
      {/* Header Row */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white">
              Welcome, {data.user.full_name.split(' ')[0]}
            </h2>
            <Badge tone="blue">{calculation.fy_label}</Badge>
          </div>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            {calculation.governing_act}
          </p>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <select
            value={fy}
            onChange={(e) => {
              setFy(e.target.value);
              load(e.target.value);
            }}
            className="input-field w-auto py-2 text-xs font-semibold"
          >
            <option value="2026-27">FY 2026-27 (AY 2027-28)</option>
            <option value="2025-26">FY 2025-26 (AY 2026-27)</option>
            <option value="2024-25">FY 2024-25 (AY 2025-26)</option>
          </select>
          <Link to="/calculator" className="btn-primary py-2 text-xs">
            <Calculator className="w-3.5 h-3.5" /> Update Income
          </Link>
        </div>
      </div>

      {/* Onboarding Banner if user hasn't entered income */}
      {!hasIncome && (
        <div className="card p-6 bg-gradient-to-r from-brand-50 to-emerald-50 dark:from-brand-950/50 dark:to-emerald-950/40 border-brand-200 dark:border-brand-800 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div>
            <h3 className="font-bold text-slate-900 dark:text-white">
              Ready to calculate your {calculation.fy_label} tax?
            </h3>
            <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
              Enter your salary, HRA, business or rental income, and deductions to unlock personalized savings.
            </p>
          </div>
          <Link to="/calculator" className="btn-emerald shrink-0">
            Start Tax Calculator <ArrowUpRight className="w-4 h-4" />
          </Link>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Annual Gross Income"
          value={formatINR(kpis.annual_income)}
          subtitle={`Monthly take-home est.: ${formatINR(
            (kpis.selected_regime === 'new'
              ? calculation.new_regime.take_home_monthly
              : calculation.old_regime.take_home_monthly)
          )}`}
          icon={IndianRupee}
          accent="blue"
        />
        <StatCard
          title="Estimated Tax Liability"
          value={formatINR(kpis.estimated_tax_liability)}
          subtitle={`Effective rate: ${kpis.effective_tax_rate}% · ~${formatINR(kpis.monthly_tds)}/mo`}
          icon={Wallet}
          accent="indigo"
        />
        <StatCard
          title="Estimated Regime Savings"
          value={formatINR(kpis.estimated_tax_savings)}
          subtitle={`By opting for ${kpis.recommended_regime.toUpperCase()} Regime`}
          icon={TrendingDown}
          accent="green"
        />
        <StatCard
          title="Selected Tax Regime"
          value={`${kpis.selected_regime.toUpperCase()} Regime`}
          subtitle={
            kpis.selected_regime === kpis.recommended_regime
              ? 'Optimal choice for your profile'
              : `Switch to ${kpis.recommended_regime.toUpperCase()} to save more`
          }
          icon={Scale}
          accent={kpis.selected_regime === kpis.recommended_regime ? 'green' : 'amber'}
        />
      </div>

      {/* Recommendation Callout */}
      <div className="card p-5 border-l-4 border-l-emerald-600 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <Badge tone="green">Tax Planning Summary</Badge>
            <span className="text-xs text-slate-500 dark:text-slate-400">
              {kpis.reports_count} saved PDF report(s)
            </span>
          </div>
          <p className="text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
            {calculation.explanation}
          </p>
        </div>
        <div className="flex flex-wrap gap-2 shrink-0">
          <Link to="/comparison" className="btn-secondary py-2 text-xs">
            <Scale className="w-3.5 h-3.5" /> Full Comparison
          </Link>
          <Link to="/reports" className="btn-emerald py-2 text-xs">
            <FileText className="w-3.5 h-3.5" /> Export PDF
          </Link>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 card p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-bold text-slate-900 dark:text-white">Old vs New Regime Snapshot</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Taxable income, exemptions/deductions, and final tax payable
              </p>
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={compareChartData} margin={{ top: 10, right: 12, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" strokeOpacity={0.25} />
                <XAxis dataKey="metric" tick={{ fontSize: 12 }} />
                <YAxis tickFormatter={(v) => formatINRCompact(v)} tick={{ fontSize: 11 }} width={72} />
                <Tooltip formatter={(value) => formatINR(value)} />
                <Legend />
                <Bar dataKey="Old Regime" fill="#1e40af" radius={[8, 8, 0, 0]} />
                <Bar dataKey="New Regime" fill="#059669" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 card p-5">
          <h3 className="font-bold text-slate-900 dark:text-white">Income Composition</h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">
            Distribution of your gross earnings by source
          </p>
          {calculation.income_breakdown.length > 0 ? (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={calculation.income_breakdown}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="48%"
                    innerRadius={56}
                    outerRadius={88}
                    paddingAngle={3}
                  >
                    {calculation.income_breakdown.map((entry, idx) => (
                      <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(val) => formatINR(val)} />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-72 flex items-center justify-center text-sm text-slate-400">
              Add income details to view your breakdown chart.
            </div>
          )}
        </div>
      </div>

      {/* Bottom Row: Top Recommendations + Recent Calculations */}
      <div className="grid lg:grid-cols-12 gap-5">
        <div className="lg:col-span-6 card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-emerald-600" />
              Top Tax-Saving Opportunities
            </h3>
            <Link to="/optimization" className="text-xs font-semibold text-brand-700 dark:text-brand-400 hover:underline">
              View all
            </Link>
          </div>
          {calculation.recommendations.length > 0 ? (
            <div className="space-y-3">
              {calculation.recommendations.slice(0, 3).map((rec) => (
                <div
                  key={rec.id}
                  className="rounded-xl border border-slate-200 dark:border-slate-800 p-3.5 hover:border-brand-200 dark:hover:border-brand-800 transition"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-xs font-extrabold text-brand-700 dark:text-brand-300">
                          {rec.section}
                        </span>
                        <Badge tone={rec.regime_applicability === 'both' ? 'green' : 'amber'}>
                          {rec.regime_applicability === 'both' ? 'Both Regimes' : 'Old Only'}
                        </Badge>
                      </div>
                      <p className="text-sm font-semibold text-slate-900 dark:text-white mt-1">
                        {rec.title}
                      </p>
                    </div>
                    <span className="text-xs font-extrabold text-emerald-700 dark:text-emerald-400 shrink-0">
                      Save ~{formatINR(rec.estimated_tax_saving)}
                    </span>
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-400 mt-1.5">{rec.action}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">All major deductions are optimized for your profile!</p>
          )}
          <Link to="/assistant" className="w-full btn-secondary text-xs">
            <Bot className="w-4 h-4 text-brand-600" /> Ask AI Tax Assistant for Personalized Plan
          </Link>
        </div>

        <div className="lg:col-span-6 card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-slate-900 dark:text-white">Recent Calculation History</h3>
            <Link to="/calculator" className="text-xs font-semibold text-brand-700 dark:text-brand-400 hover:underline">
              New calculation
            </Link>
          </div>
          {recent_calculations.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                    <th className="text-left py-2 font-semibold">FY</th>
                    <th className="text-right py-2 font-semibold">Income</th>
                    <th className="text-right py-2 font-semibold">Old Tax</th>
                    <th className="text-right py-2 font-semibold">New Tax</th>
                    <th className="text-right py-2 font-semibold">Best</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                  {recent_calculations.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                      <td className="py-2.5">
                        <div className="font-semibold text-slate-900 dark:text-white">{c.financial_year}</div>
                        <div className="text-[10px] text-slate-400">{formatDateTime(c.created_at)}</div>
                      </td>
                      <td className="text-right py-2.5 font-medium">{formatINRCompact(c.gross_total_income)}</td>
                      <td className="text-right py-2.5">{formatINR(c.old_total_tax)}</td>
                      <td className="text-right py-2.5">{formatINR(c.new_total_tax)}</td>
                      <td className="text-right py-2.5">
                        <Badge tone="green">{c.recommended_regime.toUpperCase()}</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-8 text-center">
              No saved calculations yet. Run your first calculation to track tax scenarios over time.
            </p>
          )}
        </div>
      </div>

      <DisclaimerNote text={calculation.disclaimer} />
    </div>
  );
}
