import React from 'react';
import { Sparkles, TrendingUp, AlertTriangle, DollarSign } from 'lucide-react';

interface SuggestedQuestionsProps {
  onSelect: (question: string) => void;
  disabled?: boolean;
}

export const SuggestedQuestions: React.FC<SuggestedQuestionsProps> = ({ onSelect, disabled }) => {
  const categories = [
    {
      label: 'Pipeline Health',
      icon: TrendingUp,
      questions: [
        'How is our pipeline looking this quarter?',
        'Which sector has the largest pipeline?',
        'Which deals are most likely to close?'
      ]
    },
    {
      label: 'Financial & Revenue',
      icon: DollarSign,
      questions: [
        'How much revenue have we generated?',
        'Which sector generates the most revenue?',
        'What are the largest completed work orders?'
      ]
    },
    {
      label: 'Operational Risks & Delays',
      icon: AlertTriangle,
      questions: [
        'Are there delayed work orders?',
        'What is the status of our work orders?',
        'Which customers have the most active work?'
      ]
    }
  ];

  return (
    <div className="py-2 px-1">
      <div className="flex items-center gap-1.5 mb-2 text-xs font-semibold text-slate-400 uppercase tracking-wider">
        <Sparkles className="w-3.5 h-3.5 text-sky-400" />
        <span>Executive Quick Prompts</span>
      </div>
      <div className="flex flex-wrap gap-2">
        {categories.flatMap((cat) =>
          cat.questions.map((q, idx) => (
            <button
              key={`${cat.label}-${idx}`}
              disabled={disabled}
              onClick={() => onSelect(q)}
              className="group flex items-center gap-1.5 px-3 py-1.5 bg-slate-900/90 hover:bg-sky-950/60 border border-slate-800 hover:border-sky-500/40 text-slate-300 hover:text-sky-300 rounded-full text-xs font-medium transition-all shadow-sm disabled:opacity-50 disabled:cursor-not-allowed text-left"
            >
              <cat.icon className="w-3 h-3 text-slate-500 group-hover:text-sky-400 transition-colors" />
              <span>{q}</span>
            </button>
          ))
        )}
      </div>
    </div>
  );
};
