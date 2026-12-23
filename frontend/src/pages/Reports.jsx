import { useCallback, useEffect, useState } from 'react';
import { Download, FilePlus2, FileText, Printer, Trash2 } from 'lucide-react';
import { api } from '../lib/api';
import { formatDateTime, formatINR } from '../lib/format';
import {
  Badge,
  DisclaimerNote,
  ErrorBanner,
  LoadingState,
  SuccessBanner,
} from '../components/UI';

export default function Reports() {
  const [reports, setReports] = useState([]);
  const [dashboard, setDashboard] = useState(null);
  const [title, setTitle] = useState('Annual Tax Planning Report (FY 2026-27)');
  const [fy, setFy] = useState('2026-27');
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [downloadingId, setDownloadingId] = useState(null);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [reps, dash] = await Promise.all([api.listReports(), api.getDashboard()]);
      setReports(reps);
      setDashboard(dash.calculation);
      setFy(dash.profile.financial_year);
      setTitle(`Annual Tax Planning Report (FY ${dash.profile.financial_year})`);
    } catch (err) {
      setError(err.message || 'Could not load tax reports.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleGenerate = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setGenerating(true);
    try {
      const created = await api.generateReport({
        financial_year: fy,
        title: title.trim() || `Tax Planning Report (FY ${fy})`,
      });
      setReports((prev) => [created, ...prev]);
      setSuccess(`Generated "${created.title}"! Click Download PDF to save it.`);
    } catch (err) {
      setError(err.message || 'Failed to generate PDF report.');
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async (report) => {
    setError('');
    setDownloadingId(report.id);
    try {
      const blob = await api.downloadReportBlob(report.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${report.title.replace(/[^A-Za-z0-9_-]+/g, '_')}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message || 'Could not download PDF.');
    } finally {
      setDownloadingId(null);
    }
  };

  const handleDelete = async (reportId) => {
    if (!window.confirm('Delete this saved tax report?')) return;
    setError('');
    try {
      await api.deleteReport(reportId);
      setReports((prev) => prev.filter((r) => r.id !== reportId));
      setSuccess('Report deleted.');
    } catch (err) {
      setError(err.message || 'Failed to delete report.');
    }
  };

  if (loading) return <LoadingState message="Loading your tax reports..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
            <FileText className="w-6 h-6 text-brand-700 dark:text-brand-400" />
            Tax Reports &amp; PDF Export
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Generate polished PDF reports with charts, income &amp; deduction breakdowns, and regime comparisons.
          </p>
        </div>
        <button
          type="button"
          onClick={() => window.print()}
          className="no-print btn-secondary text-xs"
        >
          <Printer className="w-3.5 h-3.5" /> Print Summary
        </button>
      </div>

      <ErrorBanner message={error} />
      <SuccessBanner message={success} />

      {/* Generator Card */}
      <form onSubmit={handleGenerate} className="no-print card p-6 space-y-4">
        <h3 className="font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <FilePlus2 className="w-4 h-4 text-emerald-600" /> Generate New PDF Tax Report
        </h3>
        <div className="grid sm:grid-cols-12 gap-4 items-end">
          <div className="sm:col-span-6">
            <label className="label-text">Report Title</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={180}
              className="input-field"
              placeholder="e.g., Annual Tax Planning Report"
            />
          </div>
          <div className="sm:col-span-3">
            <label className="label-text">Financial Year</label>
            <select
              value={fy}
              onChange={(e) => {
                setFy(e.target.value);
                setTitle(`Annual Tax Planning Report (FY ${e.target.value})`);
              }}
              className="input-field"
            >
              <option value="2026-27">FY 2026-27</option>
              <option value="2025-26">FY 2025-26</option>
              <option value="2024-25">FY 2024-25</option>
            </select>
          </div>
          <div className="sm:col-span-3">
            <button type="submit" disabled={generating} className="w-full btn-emerald">
              <FilePlus2 className="w-4 h-4" />
              {generating ? 'Generating...' : 'Generate PDF'}
            </button>
          </div>
        </div>
      </form>

      {/* Current Live Summary Preview */}
      {dashboard && (
        <div className="card p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="font-bold text-slate-900 dark:text-white">
              Live Summary Preview ({dashboard.fy_label})
            </h3>
            <Badge tone="green">
              {dashboard.recommended_regime.toUpperCase()} Regime saves {formatINR(dashboard.estimated_savings)}
            </Badge>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {[
              ['Gross Income', formatINR(dashboard.old_regime.gross_total_unadjusted)],
              ['Old Regime Tax', formatINR(dashboard.old_regime.total_tax)],
              ['New Regime Tax', formatINR(dashboard.new_regime.total_tax)],
              ['Old Deductions & Exemptions', formatINR(dashboard.old_regime.total_exemptions_and_deductions)],
            ].map(([lbl, val]) => (
              <div
                key={lbl}
                className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50 p-3.5"
              >
                <p className="text-[11px] font-semibold uppercase text-slate-500">{lbl}</p>
                <p className="text-lg font-extrabold text-slate-900 dark:text-white mt-1">{val}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Saved Reports List */}
      <div className="card p-6 space-y-4">
        <h3 className="font-bold text-slate-900 dark:text-white">
          Saved PDF Reports ({reports.length})
        </h3>
        {reports.length > 0 ? (
          <div className="space-y-3">
            {reports.map((rep) => (
              <div
                key={rep.id}
                className="rounded-xl border border-slate-200 dark:border-slate-800 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:border-brand-200 dark:hover:border-brand-800 transition"
              >
                <div className="flex items-start gap-3">
                  <div className="w-10 h-10 rounded-xl bg-brand-50 dark:bg-brand-950/60 text-brand-700 dark:text-brand-300 flex items-center justify-center shrink-0">
                    <FileText className="w-5 h-5" />
                  </div>
                  <div>
                    <h4 className="font-bold text-slate-900 dark:text-white text-sm">{rep.title}</h4>
                    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500 mt-1">
                      <span>FY {rep.financial_year} (AY {rep.assessment_year})</span>
                      <span>·</span>
                      <span>{formatDateTime(rep.created_at)}</span>
                      {rep.summary?.gross_income !== undefined && (
                        <>
                          <span>·</span>
                          <span>Income: {formatINR(rep.summary.gross_income)}</span>
                        </>
                      )}
                      {rep.summary?.recommended_regime && (
                        <Badge tone="green">
                          {rep.summary.recommended_regime.toUpperCase()} Best · Save{' '}
                          {formatINR(rep.summary.estimated_savings)}
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>
                <div className="no-print flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={() => handleDownload(rep)}
                    disabled={downloadingId === rep.id}
                    className="btn-primary py-2 px-3.5 text-xs"
                  >
                    <Download className="w-3.5 h-3.5" />
                    {downloadingId === rep.id ? 'Downloading...' : 'Download PDF'}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(rep.id)}
                    className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-rose-50 hover:text-rose-700 hover:border-rose-200 dark:hover:bg-rose-950/40 dark:hover:text-rose-300 transition"
                    title="Delete report"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-slate-500 py-8 text-center">
            No saved PDF reports yet. Generate your first report above!
          </p>
        )}
      </div>

      <DisclaimerNote />
    </div>
  );
}
