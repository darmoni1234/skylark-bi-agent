import React from 'react';
import { X, Sparkles, TrendingUp, AlertTriangle, DollarSign, CheckCircle2, ShieldAlert, FileText, Printer, Clock } from 'lucide-react';
import { ExecutiveSummary, DataSourcesInfo } from '../types';

interface LeadershipUpdateModalProps {
  isOpen: boolean;
  onClose: () => void;
  summary: ExecutiveSummary | null;
  sources: DataSourcesInfo | null;
  isLoading: boolean;
  onRefresh: () => void;
}

export const LeadershipUpdateModal: React.FC<LeadershipUpdateModalProps> = ({
  isOpen,
  onClose,
  summary,
  sources,
  isLoading,
  onRefresh
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-4xl max-h-[90vh] flex flex-col shadow-2xl overflow-hidden">
        {/* Modal Header */}
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between bg-slate-950/60">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-sky-500 to-blue-600 flex items-center justify-center text-white shadow-md shadow-sky-500/20">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white flex items-center gap-2">
                Executive Leadership Briefing
                <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-sky-500/10 text-sky-400 border border-sky-500/20">
                  Dynamic Real-Time
                </span>
              </h2>
              <p className="text-xs text-slate-400">
                Synthesized across Deals Funnel and Work Orders execution data
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={onRefresh}
              disabled={isLoading}
              className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg text-xs font-medium border border-slate-700 transition-colors disabled:opacity-50"
            >
              {isLoading ? 'Updating...' : 'Refresh'}
            </button>
            <button
              onClick={() => window.print()}
              className="p-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg border border-slate-700 transition-colors"
              title="Print Briefing"
            >
              <Printer className="w-4 h-4" />
            </button>
            <button
              onClick={onClose}
              className="p-1.5 hover:bg-slate-800 text-slate-400 hover:text-white rounded-lg transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto space-y-6 text-sm text-slate-300">
          {isLoading ? (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <div className="w-10 h-10 border-4 border-sky-500 border-t-transparent rounded-full animate-spin mb-4"></div>
              <p className="font-semibold text-white">Aggregating Board Analytics...</p>
              <p className="text-xs text-slate-400 mt-1">Calculating deterministic pipeline, billing, and delay matrices</p>
            </div>
          ) : !summary ? (
            <div className="text-center py-12">
              <p className="text-slate-400">No leadership summary available.</p>
            </div>
          ) : (
            <>
              {/* Top Banner KPI Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                <div className="p-3.5 bg-slate-950/60 border border-sky-500/20 rounded-xl">
                  <div className="text-xs text-slate-400 flex items-center justify-between">
                    <span>Total Active Pipeline</span>
                    <TrendingUp className="w-4 h-4 text-sky-400" />
                  </div>
                  <div className="text-xl font-bold text-white mt-1">{summary.pipeline.total_value_formatted}</div>
                  <div className="text-[11px] text-sky-400 mt-0.5">{summary.pipeline.weighted_value_formatted} weighted</div>
                </div>

                <div className="p-3.5 bg-slate-950/60 border border-emerald-500/20 rounded-xl">
                  <div className="text-xs text-slate-400 flex items-center justify-between">
                    <span>Recognized Billing</span>
                    <DollarSign className="w-4 h-4 text-emerald-400" />
                  </div>
                  <div className="text-xl font-bold text-white mt-1">{summary.revenue.billed_formatted}</div>
                  <div className="text-[11px] text-emerald-400 mt-0.5">{summary.revenue.collected_formatted} collected</div>
                </div>

                <div className="p-3.5 bg-slate-950/60 border border-purple-500/20 rounded-xl">
                  <div className="text-xs text-slate-400 flex items-center justify-between">
                    <span>Work Orders Status</span>
                    <CheckCircle2 className="w-4 h-4 text-purple-400" />
                  </div>
                  <div className="text-xl font-bold text-white mt-1">
                    {summary.operations.completed} / {summary.operations.total_work_orders}
                  </div>
                  <div className="text-[11px] text-purple-400 mt-0.5">{summary.operations.ongoing} currently ongoing</div>
                </div>

                <div className="p-3.5 bg-slate-950/60 border border-amber-500/20 rounded-xl">
                  <div className="text-xs text-slate-400 flex items-center justify-between">
                    <span>At-Risk / Delayed</span>
                    <AlertTriangle className="w-4 h-4 text-amber-400" />
                  </div>
                  <div className="text-xl font-bold text-white mt-1">{summary.operations.delayed_count} Projects</div>
                  <div className="text-[11px] text-amber-400 mt-0.5">Past estimated due date</div>
                </div>
              </div>

              {/* Strategic Key Insights */}
              <div className="bg-slate-950/50 border border-slate-800 rounded-xl p-4">
                <h3 className="text-sm font-semibold text-sky-400 flex items-center gap-2 mb-3">
                  <Sparkles className="w-4 h-4" />
                  Key Business Insights
                </h3>
                <ul className="space-y-2">
                  {summary.key_insights.map((insight, idx) => (
                    <li key={idx} className="flex items-start gap-2 text-xs sm:text-sm text-slate-200">
                      <span className="w-1.5 h-1.5 rounded-full bg-sky-400 mt-1.5 flex-shrink-0"></span>
                      <span>{insight}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Risks & Operational Radar */}
              {summary.risks.length > 0 && (
                <div className="bg-amber-950/20 border border-amber-500/30 rounded-xl p-4">
                  <h3 className="text-sm font-semibold text-amber-400 flex items-center gap-2 mb-3">
                    <ShieldAlert className="w-4 h-4" />
                    Identified Business Risks & Bottlenecks
                  </h3>
                  <ul className="space-y-2">
                    {summary.risks.map((risk, idx) => (
                      <li key={idx} className="flex items-start gap-2 text-xs sm:text-sm text-amber-200">
                        <AlertTriangle className="w-3.5 h-3.5 mt-0.5 text-amber-400 flex-shrink-0" />
                        <span>{risk}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* High-Value Pipeline & Delayed Orders 2-Column Split */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Top Opportunities */}
                <div className="bg-slate-950/40 border border-slate-800 rounded-xl p-4">
                  <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                    Top High-Value Opportunities
                  </h4>
                  <div className="space-y-2">
                    {summary.pipeline.top_deals.map((d, idx) => (
                      <div key={idx} className="p-2 bg-slate-900/80 rounded-lg border border-slate-800/80 flex items-center justify-between text-xs">
                        <div>
                          <p className="font-semibold text-white">{d.name}</p>
                          <p className="text-[11px] text-slate-400">{d.sector} • {d.stage}</p>
                        </div>
                        <div className="text-right">
                          <p className="font-bold text-sky-400">{d.value_formatted}</p>
                          <p className="text-[10px] text-slate-500">{d.probability} Prob</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Delayed Work Orders */}
                <div className="bg-slate-950/40 border border-slate-800 rounded-xl p-4">
                  <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2">
                    Overdue Work Orders (Action Required)
                  </h4>
                  {summary.operations.delayed_orders.length === 0 ? (
                    <p className="text-xs text-emerald-400 py-4">No active work orders are overdue.</p>
                  ) : (
                    <div className="space-y-2">
                      {summary.operations.delayed_orders.map((wo, idx) => (
                        <div key={idx} className="p-2 bg-slate-900/80 rounded-lg border border-slate-800/80 flex items-center justify-between text-xs">
                          <div>
                            <p className="font-semibold text-white">{wo.deal_name}</p>
                            <p className="text-[11px] text-slate-400">{wo.customer_code || 'Client'} • {wo.sector}</p>
                          </div>
                          <div className="text-right">
                            <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30">
                              {wo.days_delayed ? `${wo.days_delayed}d late` : 'Overdue'}
                            </span>
                            <p className="text-[10px] text-slate-500 mt-0.5">{wo.execution_status}</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Data Quality Notes */}
              {summary.data_quality_notes.length > 0 && (
                <div className="p-3 bg-slate-950/60 border border-slate-800 rounded-lg text-xs text-slate-400 flex items-start gap-2">
                  <FileText className="w-4 h-4 text-slate-500 mt-0.5 flex-shrink-0" />
                  <div>
                    <span className="font-semibold text-slate-300">Data Limitations & Audit Notes: </span>
                    {summary.data_quality_notes.join(' ')}
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-3 border-t border-slate-800 bg-slate-950/60 flex items-center justify-between text-xs text-slate-500">
          <span className="flex items-center gap-1">
            <Clock className="w-3.5 h-3.5" />
            Generated: {summary?.generated_at || 'Just now'}
          </span>
          {sources && (
            <span>
              Validated across {sources.deals_used} deals & {sources.work_orders_used} work orders ({sources.source_type})
            </span>
          )}
        </div>
      </div>
    </div>
  );
};
