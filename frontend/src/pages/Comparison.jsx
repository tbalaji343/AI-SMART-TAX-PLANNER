import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Calculator, CheckCircle2, FileText, Scale, TrendingDown } from 'lucide-react';
import { api } from '../lib/api';
import { formatINR, formatINRCompact } from '../lib/format';
import { Badge, DisclaimerNote, ErrorBanner, LoadingState } from '../components/UI';

export default function Comparison() {
  const [data, setData] = useState(null);
  const [fy, setFy] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async (selectedFy) => {
    setLoading(true);
    setError('');
    try {
      const res = await api.getDashboard(selectedFy || undefined);
      setData(res.calculation);
      if (!selectedFy) setFy(res.calculation.financial_year);
    } catch (err) {
      setError(err.message || 'Failed to load regime comparison.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <LoadingState message="Comparing Old vs New tax regimes..." />;
  if (error) return <ErrorBanner message={error} onRetry={() => load(fy)} />;
  if (!data) return null;

  const oldR = data.old_regime;
  const newR = data.new_regime;
  const winner = data.recommended_regime;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
            <Scale className="w-6 h-6 text-brand-700 dark:text-brand-400" />
            Old vs New Tax Regime Comparison
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Detailed side-by-side breakdown for {data.fy_label} · {data.governing_act}
          </p>
        </div>
        <select
          value={fy}
          onChange={(e) => {
            setFy(e.target.value);
            load(e.target.value);
          }}
          className="input-field w-auto text-xs font-bold"
        >
          <option value="2026-27">FY 2026-27 (AY 2027-28)</option>
          <option value="2025-26">FY 2025-26 (AY 2026-27)</option>
          <option value="2024-25">FY 2024-25 (AY 2025-26)</option>
        </select>
      </div>

      {/* Winner Banner */}
      <div className="rounded-2xl bg-gradient-to-r from-brand-800 to-emerald-700 text-white p-6 shadow-lg flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="space-y-1.5 max-w-3xl">
          <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-200">
            <TrendingDown className="w-4 h-4" /> Recommended Tax Regime
          </div>
          <h3 className="text-2xl font-extrabold">
            {winner === 'new' ? 'New Tax Regime' : 'Old Tax Regime'} saves you {formatINR(data.estimated_savings)}/year
          </h3>
          <p className="text-sm text-blue-100 leading-relaxed">{data.explanation}</p>
          {winner === 'new' && data.breakeven_extra_deduction_old > 0 && (
            <p className="text-xs text-emerald-200 font-semibold pt-1">
              Break-even insight: Claiming ~{formatINR(data.breakeven_extra_deduction_old)} in additional Old-Regime deductions would make both regimes equal.
            </p>
          )}
        </div>
        <div className="flex gap-2 shrink-0">
          <Link to="/calculator" className="btn-secondary bg-white text-slate-900 border-0 text-xs">
            <Calculator className="w-3.5 h-3.5" /> Adjust Inputs
          </Link>
          <Link to="/reports" className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-400 hover:bg-emerald-300 text-slate-950 font-bold px-4 py-2.5 text-xs transition">
            <FileText className="w-3.5 h-3.5" /> PDF Report
          </Link>
        </div>
      </div>

      {/* Side-by-Side Cards */}
      <div className="grid md:grid-cols-2 gap-5">
        {[
          { obj: oldR, label: 'Old Tax Regime', key: 'old', desc: 'Allows HRA, 80C, 80D, 80E, 80G, 24(b), 80CCD(1B) & 80TTA/80TTB' },
          { obj: newR, label: 'New Tax Regime (Default)', key: 'new', desc: 'Lower wider slabs, ₹75k std deduction, 14% Employer NPS u/s 80CCD(2)' },
        ].map(({ obj, label, key, desc }) => {
          const isWinner = winner === key;
          return (
            <div
              key={key}
              className={`card p-6 space-y-4 ${
                isWinner ? 'ring-2 ring-emerald-500 border-emerald-400' : ''
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h4 className="text-lg font-extrabold text-slate-900 dark:text-white">{label}</h4>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{desc}</p>
                </div>
                {isWinner && (
                  <Badge tone="green">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Best Choice
                  </Badge>
                )}
              </div>

              <div className="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-4 flex items-center justify-between">
                <div>
                  <p className="text-xs text-slate-500 dark:text-slate-400">Final Estimated Tax</p>
                  <p className="text-3xl font-extrabold text-slate-900 dark:text-white mt-0.5">
                    {formatINR(obj.total_tax)}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-xs text-slate-500">Effective Rate</p>
                  <p className="text-lg font-bold text-brand-700 dark:text-brand-300">
                    {obj.effective_tax_rate}%
                  </p>
                  <p className="text-[11px] text-slate-400">~{formatINR(obj.monthly_tax)}/mo</p>
                </div>
              </div>

              <dl className="space-y-2 text-sm">
                {[
                  ['Gross Unadjusted Income', formatINR(obj.gross_total_unadjusted)],
                  ['Standard Deduction', `-${formatINR(obj.standard_deduction)}`],
                  ['HRA Exemption (10(13A))', `-${formatINR(obj.hra_exemption)}`],
                  ['Professional Tax', `-${formatINR(obj.professional_tax)}`],
                  ['House Property Net Income', formatINR(obj.house_property_income)],
                  ['Chapter VI-A Deductions', `-${formatINR(obj.chapter_via_deductions)}`],
                  ['Taxable Income (rounded u/s 288A)', formatINR(obj.taxable_income)],
                  ['Slab Tax', formatINR(obj.slab_tax)],
                  ['Rebate u/s 87A', `-${formatINR(obj.rebate_87a)}`],
                  ['Marginal Relief', `-${formatINR(obj.rebate_marginal_relief + obj.surcharge_marginal_relief)}`],
                  ['Surcharge', formatINR(obj.surcharge)],
                  ['Health & Education Cess (4%)', formatINR(obj.cess)],
                ].map(([k, v]) => (
                  <div key={k} className="flex justify-between gap-2 border-b border-slate-100 dark:border-slate-800/80 pb-1.5">
                    <dt className="text-slate-600 dark:text-slate-400">{k}</dt>
                    <dd className="font-semibold text-slate-900 dark:text-slate-100">{v}</dd>
                  </div>
                ))}
              </dl>
            </div>
          );
        })}
      </div>

      {/* Income Sensitivity Chart */}
      <div className="card p-6">
        <h3 className="font-bold text-slate-900 dark:text-white">
          Tax Liability Across Income Levels (Keeping Your Current Deductions)
        </h3>
        <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">
          See where Old vs New Regime crossover happens between ₹6L and ₹50L.
        </p>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data.comparison_curve} margin={{ top: 10, right: 16, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#94a3b8" strokeOpacity={0.25} />
              <XAxis dataKey="income_label" tick={{ fontSize: 12 }} />
              <YAxis tickFormatter={(v) => formatINRCompact(v)} tick={{ fontSize: 11 }} width={72} />
              <Tooltip formatter={(val) => formatINR(val)} />
              <Legend />
              <Area
                type="monotone"
                dataKey="old_tax"
                name="Old Regime Tax"
                stroke="#1e40af"
                fill="#1e40af"
                fillOpacity={0.14}
                strokeWidth={2.5}
              />
              <Area
                type="monotone"
                dataKey="new_tax"
                name="New Regime Tax"
                stroke="#059669"
                fill="#059669"
                fillOpacity={0.14}
                strokeWidth={2.5}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Slab-wise Breakdown Tables */}
      <div className="grid lg:grid-cols-2 gap-5">
        {[
          { obj: oldR, title: 'Old Regime Slab Breakdown' },
          { obj: newR, title: 'New Regime Slab Breakdown' },
        ].map(({ obj, title }) => (
          <div key={title} className="card p-5 overflow-x-auto">
            <h4 className="font-bold text-slate-900 dark:text-white mb-3">{title}</h4>
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                  <th className="text-left py-2">Slab</th>
                  <th className="text-right py-2">Rate</th>
                  <th className="text-right py-2">Income in Slab</th>
                  <th className="text-right py-2">Tax</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
                {obj.slab_breakdown.map((s) => (
                  <tr key={s.label}>
                    <td className="py-2 font-medium text-slate-800 dark:text-slate-200">{s.label}</td>
                    <td className="py-2 text-right font-semibold text-brand-700 dark:text-brand-300">
                      {s.rate_pct}%
                    </td>
                    <td className="py-2 text-right">{formatINR(s.taxable_in_slab)}</td>
                    <td className="py-2 text-right font-bold">{formatINR(s.tax)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      </div>

      <DisclaimerNote text={data.disclaimer} />
    </div>
  );
}
