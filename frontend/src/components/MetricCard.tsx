import React from 'react';
import { LucideIcon } from 'lucide-react';

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
  trend?: string;
  variant?: 'blue' | 'emerald' | 'amber' | 'purple' | 'rose';
  onClick?: () => void;
}

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  variant = 'blue',
  onClick
}) => {
  const variantStyles = {
    blue: 'bg-slate-900/80 border-sky-500/20 text-sky-400',
    emerald: 'bg-slate-900/80 border-emerald-500/20 text-emerald-400',
    amber: 'bg-slate-900/80 border-amber-500/20 text-amber-400',
    purple: 'bg-slate-900/80 border-purple-500/20 text-purple-400',
    rose: 'bg-slate-900/80 border-rose-500/20 text-rose-400'
  };

  const iconBgStyles = {
    blue: 'bg-sky-500/10 text-sky-400',
    emerald: 'bg-emerald-500/10 text-emerald-400',
    amber: 'bg-amber-500/10 text-amber-400',
    purple: 'bg-purple-500/10 text-purple-400',
    rose: 'bg-rose-500/10 text-rose-400'
  };

  return (
    <div
      onClick={onClick}
      className={`p-3.5 rounded-xl border backdrop-blur-sm transition-all hover:border-slate-600 ${
        onClick ? 'cursor-pointer hover:scale-[1.01]' : ''
      } ${variantStyles[variant]}`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-slate-400">{title}</span>
        <div className={`p-1.5 rounded-lg ${iconBgStyles[variant]}`}>
          <Icon className="w-4 h-4" />
        </div>
      </div>
      <div className="mt-1 flex items-baseline gap-2">
        <span className="text-lg sm:text-xl font-bold tracking-tight text-white">{value}</span>
        {trend && <span className="text-[11px] font-medium text-slate-400">{trend}</span>}
      </div>
      {subtitle && <p className="mt-0.5 text-[11px] text-slate-400 truncate">{subtitle}</p>}
    </div>
  );
};
