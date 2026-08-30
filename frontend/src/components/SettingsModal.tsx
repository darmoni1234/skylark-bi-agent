import React, { useState, useEffect } from 'react';
import { X, Key, Database, Cpu, Check, Save, RotateCcw } from 'lucide-react';
import { UserSettings } from '../types';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  settings: UserSettings;
  onSave: (newSettings: UserSettings) => void;
}

export const SettingsModal: React.FC<SettingsModalProps> = ({
  isOpen,
  onClose,
  settings,
  onSave
}) => {
  const [formData, setFormData] = useState<UserSettings>(settings);
  const [savedSuccess, setSavedSuccess] = useState(false);

  useEffect(() => {
    setFormData(settings);
  }, [settings, isOpen]);

  if (!isOpen) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave(formData);
    setSavedSuccess(true);
    setTimeout(() => {
      setSavedSuccess(false);
      onClose();
    }, 800);
  };

  const handleReset = () => {
    const empty: UserSettings = {
      mondayToken: '',
      dealsBoardId: '',
      workOrdersBoardId: '',
      openaiKey: ''
    };
    setFormData(empty);
    onSave(empty);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-lg shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between bg-slate-950/60">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-sky-500/10 border border-sky-500/20 flex items-center justify-center text-sky-400">
              <Key className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-white">Connection & Model Settings</h2>
              <p className="text-[11px] text-slate-400">Configure Monday.com API and AI model keys</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 hover:bg-slate-800 text-slate-400 hover:text-white rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Form Body */}
        <form onSubmit={handleSubmit} className="p-6 space-y-4 text-xs">
          <div className="p-3 bg-sky-950/30 border border-sky-500/20 rounded-xl text-sky-300">
            <p className="font-medium">💡 Environment Variable Priority:</p>
            <p className="text-[11px] text-slate-400 mt-0.5">
              If left blank, the backend automatically uses the credentials configured in <code className="text-sky-400 font-mono">.env</code>. You can override them here for live board testing.
            </p>
          </div>

          {/* Monday.com API Token */}
          <div className="space-y-1.5">
            <label className="font-semibold text-slate-300 flex items-center gap-1.5">
              <Key className="w-3.5 h-3.5 text-sky-400" />
              Monday.com Personal API Token
            </label>
            <input
              type="password"
              placeholder="e.g. eyJhbGciOiJIUzI1NiIsIn..."
              value={formData.mondayToken}
              onChange={(e) => setFormData({ ...formData, mondayToken: e.target.value })}
              className="w-full px-3 py-2 bg-slate-950 border border-slate-800 focus:border-sky-500 focus:ring-1 focus:ring-sky-500 rounded-lg text-slate-200 text-xs font-mono outline-none"
            />
          </div>

          {/* Deals Board ID */}
          <div className="space-y-1.5">
            <label className="font-semibold text-slate-300 flex items-center gap-1.5">
              <Database className="w-3.5 h-3.5 text-sky-400" />
              Deals Board ID
            </label>
            <input
              type="text"
              placeholder="e.g. 1827364509"
              value={formData.dealsBoardId}
              onChange={(e) => setFormData({ ...formData, dealsBoardId: e.target.value })}
              className="w-full px-3 py-2 bg-slate-950 border border-slate-800 focus:border-sky-500 focus:ring-1 focus:ring-sky-500 rounded-lg text-slate-200 text-xs font-mono outline-none"
            />
          </div>

          {/* Work Orders Board ID */}
          <div className="space-y-1.5">
            <label className="font-semibold text-slate-300 flex items-center gap-1.5">
              <Database className="w-3.5 h-3.5 text-purple-400" />
              Work Orders Board ID
            </label>
            <input
              type="text"
              placeholder="e.g. 1827364510"
              value={formData.workOrdersBoardId}
              onChange={(e) => setFormData({ ...formData, workOrdersBoardId: e.target.value })}
              className="w-full px-3 py-2 bg-slate-950 border border-slate-800 focus:border-sky-500 focus:ring-1 focus:ring-sky-500 rounded-lg text-slate-200 text-xs font-mono outline-none"
            />
          </div>

          {/* OpenAI API Key */}
          <div className="space-y-1.5 pt-2 border-t border-slate-800">
            <label className="font-semibold text-slate-300 flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5 text-emerald-400" />
              OpenAI API Key (Optional)
            </label>
            <input
              type="password"
              placeholder="sk-..."
              value={formData.openaiKey}
              onChange={(e) => setFormData({ ...formData, openaiKey: e.target.value })}
              className="w-full px-3 py-2 bg-slate-950 border border-slate-800 focus:border-sky-500 focus:ring-1 focus:ring-sky-500 rounded-lg text-slate-200 text-xs font-mono outline-none"
            />
            <p className="text-[10px] text-slate-500">
              Zero hallucination guarantee: If no key is provided, the deterministic executive analytics generator is used automatically.
            </p>
          </div>

          {/* Action Buttons */}
          <div className="flex items-center justify-between pt-4 border-t border-slate-800">
            <button
              type="button"
              onClick={handleReset}
              className="flex items-center gap-1.5 px-3 py-2 text-slate-400 hover:text-slate-200 transition-colors"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Reset Overrides</span>
            </button>

            <button
              type="submit"
              className="flex items-center gap-1.5 px-4 py-2 bg-sky-600 hover:bg-sky-500 text-white font-semibold rounded-lg shadow-md shadow-sky-600/20 transition-all hover:scale-[1.02]"
            >
              {savedSuccess ? (
                <>
                  <Check className="w-4 h-4 text-emerald-300" />
                  <span>Saved!</span>
                </>
              ) : (
                <>
                  <Save className="w-4 h-4" />
                  <span>Save Configuration</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
