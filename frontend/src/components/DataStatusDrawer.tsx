import React from 'react';
import { X, Activity, AlertTriangle, Database, ShieldCheck, RefreshCw, Layers } from 'lucide-react';
import { DataStatusResponse } from '../types';

interface DataStatusDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  status: DataStatusResponse | null;
  isLoading: boolean;
  onRefresh: () => void;
}

export const DataStatusDrawer: React.FC<DataStatusDrawerProps> = ({
  isOpen,
  onClose,
  status,
  isLoading,
  onRefresh
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="bg-slate-900 border-l border-slate-800 w-full max-w-md h-full flex flex-col shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between bg-slate-950/70">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-sky-500/10 border border-sky-500/20 flex items-center justify-center text-sky-400">
              <Activity className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-white">Board Health & Data Resilience</h2>
              <p className="text-[11px] text-slate-400">Monday.com connection & quality audit</p>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              onClick={onRefresh}
              disabled={isLoading}
              className="p-1.5 hover:bg-slate-800 text-slate-400 hover:text-white rounded-lg transition-colors"
              title="Refresh Data Status"
            >
              <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
            </button>
            <button
              onClick={onClose}
              className="p-1.5 hover:bg-slate-800 text-slate-400 hover:text-white rounded-lg transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Body */}
        <div className="p-5 overflow-y-auto space-y-5 text-xs text-slate-300">
          {/* Connection Status Card */}
          <div className="p-4 bg-slate-950/60 rounded-xl border border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-slate-200">Connection Mode:</span>
              <span className={`px-2 py-0.5 rounded-full font-bold uppercase text-[10px] ${
                status?.monday_connected
                  ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                  : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
              }`}>
                {status?.monday_connected ? 'Monday.com GraphQL Live' : 'Seed / Fallback Mode'}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-800/80">
              <div>
                <p className="text-[11px] text-slate-500">Deals Board ID</p>
                <p className="font-mono text-slate-300 truncate">{status?.deals_board_id || 'Embedded Seed'}</p>
              </div>
              <div>
                <p className="text-[11px] text-slate-500">Work Orders Board ID</p>
                <p className="font-mono text-slate-300 truncate">{status?.work_orders_board_id || 'Embedded Seed'}</p>
              </div>
            </div>
          </div>

          {/* Record Volumes */}
          <div className="grid grid-cols-2 gap-3">
            <div className="p-3.5 bg-slate-950/40 rounded-xl border border-slate-800">
              <div className="flex items-center gap-1.5 text-slate-400 mb-1">
                <Database className="w-3.5 h-3.5 text-sky-400" />
                <span>Deals Retrieved</span>
              </div>
              <p className="text-xl font-bold text-white">{status?.deals_count || 0}</p>
              <p className="text-[10px] text-slate-500 mt-0.5">Sales Funnel</p>
            </div>

            <div className="p-3.5 bg-slate-950/40 rounded-xl border border-slate-800">
              <div className="flex items-center gap-1.5 text-slate-400 mb-1">
                <Layers className="w-3.5 h-3.5 text-purple-400" />
                <span>Work Orders</span>
              </div>
              <p className="text-xl font-bold text-white">{status?.work_orders_count || 0}</p>
              <p className="text-[10px] text-slate-500 mt-0.5">Project Tracking</p>
            </div>
          </div>

          {/* Data Quality Report */}
          {status?.data_quality_report && (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-slate-200 flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-sky-400" />
                  Data Resilience & Quality Audit
                </h3>
                <span className="text-[10px] text-slate-400">
                  {status.data_quality_report.issues.length} audit rules triggered
                </span>
              </div>

              <div className="space-y-2">
                {status.data_quality_report.issues.map((issue, idx) => (
                  <div key={idx} className="p-3 bg-slate-950/50 border border-slate-800 rounded-lg space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-amber-400 flex items-center gap-1">
                        <AlertTriangle className="w-3 h-3" />
                        {issue.category}
                      </span>
                      <span className="bg-slate-800 px-1.5 py-0.2 rounded text-[10px] text-slate-300">
                        {issue.impacted_records_count} records
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-400">{issue.description}</p>
                    {issue.examples.length > 0 && (
                      <p className="text-[10px] text-slate-500 font-mono">
                        Examples: {issue.examples.join(', ')}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Dynamic Column Mappings Detected */}
          <div className="space-y-2">
            <h3 className="font-semibold text-slate-200">Dynamic Column Aliases</h3>
            <p className="text-[11px] text-slate-400 leading-relaxed">
              The resilience engine dynamically matched Monday.com headers (including variations like <em>&quot;Sector/service&quot;</em>, <em>&quot;Masked Deal value&quot;</em>, <em>&quot;Amount in Rupees (Excl of GST)&quot;</em>) without hardcoding fixed column IDs.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
