import React from 'react';
import { Bot, Sparkles, Activity, Settings as SettingsIcon } from 'lucide-react';
import { DataStatusResponse } from '../types';

interface HeaderProps {
  onOpenLeadership: () => void;
  onOpenDataStatus: () => void;
  onOpenSettings: () => void;
  dataStatus: DataStatusResponse | null;
}

export const Header: React.FC<HeaderProps> = ({
  onOpenLeadership,
  onOpenDataStatus,
  onOpenSettings,
  dataStatus
}) => {
  const isConnected = dataStatus?.monday_connected;

  return (
    <header className="bg-slate-900/90 backdrop-blur-md border-b border-slate-800 sticky top-0 z-30 px-4 py-3 sm:px-6">
      <div className="max-w-7xl mx-auto flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        {/* Brand & Title */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-sky-600 to-blue-500 flex items-center justify-center shadow-lg shadow-sky-500/20 text-white font-bold">
            <Bot className="w-6 h-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight text-white flex items-center gap-2">
                Skylark BI Agent
                <span className="text-[10px] uppercase font-semibold px-2 py-0.5 rounded-full bg-sky-500/10 text-sky-400 border border-sky-500/20">
                  v1.0 Executive
                </span>
              </h1>
            </div>
            <p className="text-xs text-slate-400">
              Ask questions about your pipeline, revenue, and operations.
            </p>
          </div>
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-2 flex-wrap">
          {/* Monday.com Live Status Badge */}
          <button
            onClick={onOpenDataStatus}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition-all ${
              isConnected
                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/20'
                : 'bg-amber-500/10 border-amber-500/30 text-amber-400 hover:bg-amber-500/20'
            }`}
            title="View Data Health & Monday.com Connection"
          >
            <Activity className="w-3.5 h-3.5 animate-pulse" />
            <span>{isConnected ? 'Monday.com Connected' : 'Sample / Fallback Data'}</span>
            {dataStatus && (
              <span className="bg-slate-800 text-slate-300 px-1.5 py-0.2 rounded text-[10px]">
                {dataStatus.deals_count + dataStatus.work_orders_count} recs
              </span>
            )}
          </button>

          {/* Quick Leadership Update Button */}
          <button
            onClick={onOpenLeadership}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-gradient-to-r from-sky-500 to-blue-600 hover:from-sky-400 hover:to-blue-500 text-white rounded-lg text-xs font-semibold shadow-md shadow-sky-500/15 transition-all hover:scale-[1.02]"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Leadership Update</span>
          </button>

          {/* Settings / Credentials */}
          <button
            onClick={onOpenSettings}
            className="p-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-white rounded-lg border border-slate-700 transition-colors"
            title="Configure API Keys & Monday.com Boards"
          >
            <SettingsIcon className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
};
