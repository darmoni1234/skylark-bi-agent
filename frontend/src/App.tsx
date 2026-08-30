import React, { useState, useEffect } from 'react';
import { Header } from './components/Header';
import { ChatInterface } from './components/ChatInterface';
import { LeadershipUpdateModal } from './components/LeadershipUpdateModal';
import { DataStatusDrawer } from './components/DataStatusDrawer';
import { SettingsModal } from './components/SettingsModal';
import { MetricCard } from './components/MetricCard';
import { TrendingUp, DollarSign, CheckCircle2, AlertTriangle } from 'lucide-react';
import {
  ChatMessage, DataStatusResponse, ExecutiveSummary,
  DataSourcesInfo, UserSettings
} from './types';
import { sendChatMessage, getLeadershipUpdate, getDataStatus } from './services/api';

export const App: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [dataStatus, setDataStatus] = useState<DataStatusResponse | null>(null);
  const [isDataStatusLoading, setIsDataStatusLoading] = useState<boolean>(false);
  
  const [leadershipSummary, setLeadershipSummary] = useState<ExecutiveSummary | null>(null);
  const [leadershipSources, setLeadershipSources] = useState<DataSourcesInfo | null>(null);
  const [isLeadershipLoading, setIsLeadershipLoading] = useState<boolean>(false);
  const [isLeadershipModalOpen, setIsLeadershipModalOpen] = useState<boolean>(false);

  const [isDataStatusOpen, setIsDataStatusOpen] = useState<boolean>(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState<boolean>(false);

  const [settings, setSettings] = useState<UserSettings>(() => {
    const saved = localStorage.getItem('skylark_bi_settings');
    if (saved) {
      try {
        return JSON.parse(saved);
      } catch (e) {
        // ignore
      }
    }
    return {
      mondayToken: '',
      dealsBoardId: '',
      workOrdersBoardId: '',
      openaiKey: ''
    };
  });

  // Initial welcome message
  useEffect(() => {
    const initialWelcome: ChatMessage = {
      id: 'welcome-msg',
      sender: 'agent',
      content: `👋 **Welcome to the Skylark Drones Business Intelligence Agent.**

I can provide instant, deterministic insights across your **Deals Funnel** and **Work Orders** boards.

**What you can ask:**
- 📊 **Pipeline:** *"How is our pipeline looking this quarter?"* or *"Which sector has the largest pipeline?"*
- 💰 **Financials:** *"How much revenue have we generated?"* or *"What are our largest completed work orders?"*
- ⚠️ **Operations:** *"Are there any delayed work orders?"* or *"Which projects are at risk?"*
- 📋 **Executive Briefing:** *"Give me a leadership update."*

Select any suggested prompt below or type your custom query.`,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };
    setMessages([initialWelcome]);
  }, []);

  // Fetch data status on mount or settings change
  const refreshDataStatus = async () => {
    setIsDataStatusLoading(true);
    try {
      const res = await getDataStatus(settings);
      setDataStatus(res);
    } catch (e) {
      console.error('Error fetching data status:', e);
    } finally {
      setIsDataStatusLoading(false);
    }
  };

  useEffect(() => {
    refreshDataStatus();
  }, [settings]);

  // Load leadership update
  const handleOpenLeadership = async () => {
    setIsLeadershipModalOpen(true);
    if (!leadershipSummary) {
      await refreshLeadershipUpdate();
    }
  };

  const refreshLeadershipUpdate = async () => {
    setIsLeadershipLoading(true);
    try {
      const res = await getLeadershipUpdate(settings);
      setLeadershipSummary(res.summary);
      setLeadershipSources(res.sources);
    } catch (e) {
      console.error('Error fetching leadership update:', e);
    } finally {
      setIsLeadershipLoading(false);
    }
  };

  // Handle message submission
  const handleSendMessage = async (text: string) => {
    if (!text.trim() || isLoading) return;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      sender: 'user',
      content: text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    const botLoadingMsg: ChatMessage = {
      id: `bot-loading-${Date.now()}`,
      sender: 'agent',
      content: '',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      isLoading: true
    };

    setMessages((prev) => [...prev, userMsg, botLoadingMsg]);
    setIsLoading(true);

    try {
      const res = await sendChatMessage(text, settings);

      const botFinalMsg: ChatMessage = {
        id: `bot-${Date.now()}`,
        sender: 'agent',
        content: res.answer,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        responseMeta: res
      };

      setMessages((prev) => prev.slice(0, -1).concat(botFinalMsg));
    } catch (err: any) {
      const botErrorMsg: ChatMessage = {
        id: `bot-err-${Date.now()}`,
        sender: 'agent',
        content: '',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        error: err?.message || 'An unexpected error occurred while communicating with the analytics engine.'
      };
      setMessages((prev) => prev.slice(0, -1).concat(botErrorMsg));
    } finally {
      setIsLoading(false);
    }
  };

  const handleSaveSettings = (newSettings: UserSettings) => {
    setSettings(newSettings);
    localStorage.setItem('skylark_bi_settings', JSON.stringify(newSettings));
  };

  const handleClearChat = () => {
    if (window.confirm('Clear current conversation history?')) {
      const welcome = messages[0];
      setMessages(welcome ? [welcome] : []);
    }
  };

  return (
    <div className="flex flex-col h-screen bg-slate-950 text-slate-100 antialiased overflow-hidden">
      {/* Header Bar */}
      <Header
        onOpenLeadership={handleOpenLeadership}
        onOpenDataStatus={() => setIsDataStatusOpen(true)}
        onOpenSettings={() => setIsSettingsOpen(true)}
        dataStatus={dataStatus}
      />

      {/* Metric Quick-Bar */}
      <div className="bg-slate-900/40 border-b border-slate-800/80 px-4 py-2.5 sm:px-6">
        <div className="max-w-7xl mx-auto grid grid-cols-2 sm:grid-cols-4 gap-3">
          <MetricCard
            title="Total Active Deals"
            value={dataStatus?.deals_count || 33}
            subtitle="Sales Funnel"
            icon={TrendingUp}
            variant="blue"
            onClick={() => handleSendMessage("How is our pipeline looking?")}
          />
          <MetricCard
            title="Recognized Operations"
            value={dataStatus?.work_orders_count || 15}
            subtitle="Work Orders"
            icon={CheckCircle2}
            variant="emerald"
            onClick={() => handleSendMessage("What is the status of our work orders?")}
          />
          <MetricCard
            title="Top Sector"
            value="Mining & Energy"
            subtitle="Combined Volume"
            icon={DollarSign}
            variant="purple"
            onClick={() => handleSendMessage("Which sector has the largest pipeline?")}
          />
          <MetricCard
            title="Operational Radar"
            value="Active Monitoring"
            subtitle="Delay Detection"
            icon={AlertTriangle}
            variant="amber"
            onClick={() => handleSendMessage("Are there delayed work orders?")}
          />
        </div>
      </div>

      {/* Main Chat Interface */}
      <main className="flex-1 flex flex-col overflow-hidden relative">
        <ChatInterface
          messages={messages}
          onSendMessage={handleSendMessage}
          onClearChat={handleClearChat}
          isLoading={isLoading}
          settings={settings}
        />
      </main>

      {/* Leadership Update Modal */}
      <LeadershipUpdateModal
        isOpen={isLeadershipModalOpen}
        onClose={() => setIsLeadershipModalOpen(false)}
        summary={leadershipSummary}
        sources={leadershipSources}
        isLoading={isLeadershipLoading}
        onRefresh={refreshLeadershipUpdate}
      />

      {/* Data Health & Status Drawer */}
      <DataStatusDrawer
        isOpen={isDataStatusOpen}
        onClose={() => setIsDataStatusOpen(false)}
        status={dataStatus}
        isLoading={isDataStatusLoading}
        onRefresh={refreshDataStatus}
      />

      {/* Settings / Credentials Modal */}
      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        settings={settings}
        onSave={handleSaveSettings}
      />
    </div>
  );
};
