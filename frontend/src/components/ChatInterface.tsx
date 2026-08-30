import React, { useState, useRef, useEffect } from 'react';
import { Send, Trash2, ArrowDown } from 'lucide-react';
import { ChatMessage, UserSettings } from '../types';
import { MessageBubble } from './MessageBubble';
import { SuggestedQuestions } from './SuggestedQuestions';

interface ChatInterfaceProps {
  messages: ChatMessage[];
  onSendMessage: (text: string) => void;
  onClearChat: () => void;
  isLoading: boolean;
  settings: UserSettings;
}

export const ChatInterface: React.FC<ChatInterfaceProps> = ({
  messages,
  onSendMessage,
  onClearChat,
  isLoading,
}) => {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [showScrollBottom, setShowScrollBottom] = useState(false);
  const chatContainerRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleScroll = () => {
    if (chatContainerRef.current) {
      const { scrollTop, scrollHeight, clientHeight } = chatContainerRef.current;
      const isNearBottom = scrollHeight - scrollTop - clientHeight < 100;
      setShowScrollBottom(!isNearBottom);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;
    onSendMessage(input);
    setInput('');
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full max-w-5xl w-full mx-auto overflow-hidden">
      {/* Top Toolbar */}
      <div className="px-4 py-2 border-b border-slate-800/60 flex items-center justify-between text-xs text-slate-400">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
          <span className="font-medium text-slate-300">Deterministic Analytics Router Active</span>
        </div>
        {messages.length > 1 && (
          <button
            onClick={onClearChat}
            className="flex items-center gap-1 hover:text-red-400 transition-colors text-slate-500 text-xs"
          >
            <Trash2 className="w-3.5 h-3.5" />
            <span>Clear History</span>
          </button>
        )}
      </div>

      {/* Messages Scroll Area */}
      <div
        ref={chatContainerRef}
        onScroll={handleScroll}
        className="flex-1 overflow-y-auto px-4 py-4 space-y-2"
      >
        {messages.map((msg) => (
          <MessageBubble
            key={msg.id}
            message={msg}
            onSendClarification={(refinement) => onSendMessage(refinement)}
          />
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Scroll to Bottom Button */}
      {showScrollBottom && (
        <button
          onClick={scrollToBottom}
          className="absolute bottom-28 right-8 p-2 bg-sky-600 hover:bg-sky-500 text-white rounded-full shadow-lg border border-sky-400/40 transition-all hover:scale-110"
        >
          <ArrowDown className="w-4 h-4" />
        </button>
      )}

      {/* Suggested Questions Section */}
      <div className="px-4 bg-slate-950/40 border-t border-slate-800/50">
        <SuggestedQuestions
          onSelect={(q) => onSendMessage(q)}
          disabled={isLoading}
        />
      </div>

      {/* Message Input Box */}
      <div className="p-4 bg-slate-900/90 border-t border-slate-800">
        <form onSubmit={handleSubmit} className="relative flex items-end gap-2">
          <textarea
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about pipeline value, delays, revenue, or specific sectors..."
            disabled={isLoading}
            className="w-full pl-4 pr-12 py-3 bg-slate-950 border border-slate-700/80 focus:border-sky-500 focus:ring-1 focus:ring-sky-500 rounded-xl text-sm text-slate-100 placeholder-slate-500 outline-none resize-none min-h-[48px] max-h-32 transition-all shadow-inner"
          />
          <button
            type="submit"
            disabled={!input.trim() || isLoading}
            className="absolute right-2 bottom-2 p-2 bg-gradient-to-r from-sky-500 to-blue-600 hover:from-sky-400 hover:to-blue-500 text-white rounded-lg shadow-md disabled:opacity-40 disabled:cursor-not-allowed transition-all hover:scale-105 flex items-center justify-center"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
        <p className="mt-1.5 text-[11px] text-center text-slate-500">
          Answers are strictly generated using verified mathematical analytics from Monday.com with zero hallucinations.
        </p>
      </div>
    </div>
  );
};
