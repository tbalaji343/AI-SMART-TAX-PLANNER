import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, CheckCircle2, Info, Sparkles, XCircle } from 'lucide-react';
import { api } from '../lib/api';
import { formatINR } from '../lib/format';
import { Badge, DisclaimerNote, ErrorBanner, LoadingState } from '../components/UI';

export default function Optimization() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.getOptimization();
      setData(res);
    } catch (err) {
      setError(err.message || 'Could not load tax optimization opportunities.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <LoadingState message="Analyzing eligible Indian tax deductions..." />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data) return null;

  const newMap = Object.fromEntries(data.new_regime.deduction_items.map((d) => [d.section, d]));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-emerald-600" />
            Tax Optimization &amp; Planning Recommendations
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Personalized opportunities for {data.fy_label} showing exact regime eligibility.
          </p>
        </div>
        <Link to="/calculator" className="btn-primary text-xs">
          Update Tax Information <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      {/* HRA Metro Rule Info Banner */}
      <div className="rounded-xl bg-brand-50 dark:bg-brand-950/50 border border-brand-200 dark:border-brand-800 px-4 py-3 flex items-start gap-3">
        <Info className="w-4 h-4 text-brand-700 dark:text-brand-300 mt-0.5 shrink-0" />
        <div className="text-xs text-brand-900 dark:text-brand-200 leading-relaxed">
          <strong>HRA City Status ({data.city}):</strong>{' '}
          {data.old_regime.hra_details.is_metro ? '50% Metro cap applies' : '40% Non-Metro cap applies'}.{' '}
          {data.hra_note}
        </div>
      </div>

      {/* Personalized Action Cards */}
      <div className="space-y-4">
        <h3 className="text-base font-extrabold text-slate-900 dark:text-white">
          Actionable Tax-Saving Suggestions ({data.recommendations.length})
        </h3>
        {data.recommendations.length > 0 ? (
          <div className="grid md:grid-cols-2 gap-4">
            {data.recommendations.map((rec) => {
              const pct =
                rec.max_limit && rec.max_limit > 0
                  ? Math.min(100, Math.round((rec.current_used / rec.max_limit) * 100))
                  : null;
              return (
                <div key={rec.id} className="card-hover p-5 flex flex-col justify-between gap-4">
                  <div className="space-y-2.5">
                    <div className="flex items-start justify-between gap-2 flex-wrap">
                      <div className="flex items-center gap-2 flex-wrap">
                        <Badge tone="blue">{rec.section}</Badge>
                        <Badge tone={rec.regime_applicability === 'both' ? 'green' : 'amber'}>
                          {rec.regime_applicability === 'both' ? 'Both Regimes' : 'Old Regime Only'}
                        </Badge>
                        <Badge
                          tone={
                            rec.priority === 'high' ? 'rose' : rec.priority === 'medium' ? 'amber' : 'slate'
                          }
                        >
                          {rec.priority.toUpperCase()} PRIORITY
                        </Badge>
                      </div>
                      <span className="text-sm font-extrabold text-emerald-700 dark:text-emerald-400">
                        Save ~{formatINR(rec.estimated_tax_saving)}
                      </span>
                    </div>

                    <h4 className="font-bold text-slate-900 dark:text-white">{rec.title}</h4>
                    <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                      {rec.action}
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      <strong>Eligibility:</strong> {rec.eligibility}
                    </p>
                  </div>

                  {pct !== null && (
                    <div className="space-y-1.5 pt-2 border-t border-slate-100 dark:border-slate-800">
                      <div className="flex justify-between text-xs font-semibold">
                        <span className="text-slate-500">
                          Utilized: {formatINR(rec.current_used)} / {formatINR(rec.max_limit)}
                        </span>
                        <span className="text-brand-700 dark:text-brand-300">{pct}%</span>
                      </div>
                      <div className="w-full h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all ${
                            pct >= 90 ? 'bg-emerald-500' : 'bg-brand-600'
                          }`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        ) : (
          <div className="card p-8 text-center text-sm text-slate-500">
            Excellent! All applicable deductions appear maximized for your current data.
          </div>
        )}
      </div>

      {/* Regime Eligibility Matrix */}
      <div className="card p-6 overflow-x-auto space-y-4">
        <div>
          <h3 className="text-base font-extrabold text-slate-900 dark:text-white">
            Deductions Matrix: Old vs New Tax Regime
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Side-by-side eligibility and allowed amounts for {data.fy_label}
          </p>
        </div>

        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 dark:border-slate-800 text-xs uppercase text-slate-500">
              <th className="text-left py-2.5 pr-4">Provision</th>
              <th className="text-left py-2.5 pr-4">Description</th>
              <th className="text-right py-2.5 pr-4">Claimed</th>
              <th className="text-center py-2.5 pr-4">Old Regime</th>
              <th className="text-center py-2.5">New Regime</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
            {data.old_regime.deduction_items.map((item) => {
              const newItem = newMap[item.section];
              const newOk = Boolean(newItem?.eligible);
              return (
                <tr key={item.section} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                  <td className="py-3 pr-4 font-bold text-brand-700 dark:text-brand-300 whitespace-nowrap">
                    {item.section}
                  </td>
                  <td className="py-3 pr-4">
                    <div className="font-medium text-slate-900 dark:text-white">{item.name}</div>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">{item.note}</div>
                  </td>
                  <td className="py-3 pr-4 text-right font-semibold whitespace-nowrap">
                    {formatINR(item.claimed)}
                  </td>
                  <td className="py-3 pr-4 text-center whitespace-nowrap">
                    <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-700 dark:text-emerald-400">
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      {formatINR(item.allowed)}
                    </span>
                  </td>
                  <td className="py-3 text-center whitespace-nowrap">
                    {newOk ? (
                      <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-700 dark:text-emerald-400">
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        {formatINR(newItem.allowed)}
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-slate-400">
                        <XCircle className="w-3.5 h-3.5" /> N/A
                      </span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <DisclaimerNote text={data.disclaimer} />
    </div>
  );
}
