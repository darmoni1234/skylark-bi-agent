import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { User, Bot, AlertCircle, Database, HelpCircle, Copy, Check } from 'lucide-react';
import { ChatMessage } from '../types';

interface MessageBubbleProps {
  message: ChatMessage;
  onSendClarification?: (text: string) => void;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message, onSendClarification }) => {
  const isUser = message.sender === 'user';
  const [copied, setCopied] = React.useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className={`flex gap-3 my-4 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {/* Bot Icon */}
      {!isUser && (
        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-sky-500 to-blue-600 flex-shrink-0 flex items-center justify-center text-white shadow-md shadow-sky-500/20">
          <Bot className="w-4 h-4" />
        </div>
      )}

      {/* Content Container */}
      <div className={`max-w-[90%] sm:max-w-[80%] rounded-2xl p-4 transition-all shadow-sm ${
        isUser
          ? 'bg-sky-600 text-white rounded-br-none'
          : 'bg-slate-900 border border-slate-800 text-slate-200 rounded-bl-none'
      }`}>
        {/* User Content */}
        {isUser ? (
          <p className="text-sm leading-relaxed whitespace-pre-wrap font-medium">{message.content}</p>
        ) : (
          <div>
            {/* Loading Skeleton */}
            {message.isLoading ? (
              <div className="flex items-center gap-2 py-2 text-sky-400 text-sm">
                <div className="flex gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-sky-400 animate-bounce"></span>
                  <span className="w-2 h-2 rounded-full bg-sky-400 animate-bounce [animation-delay:0.2s]"></span>
                  <span className="w-2 h-2 rounded-full bg-sky-400 animate-bounce [animation-delay:0.4s]"></span>
                </div>
                <span className="text-xs text-slate-400">Fetching board data & computing deterministic analytics...</span>
              </div>
            ) : message.error ? (
              <div className="flex items-start gap-2 p-3 bg-red-950/40 border border-red-800/50 rounded-lg text-red-300 text-sm">
                <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                <div>
                  <p className="font-semibold">Analysis Failed</p>
                  <p className="text-xs mt-0.5 text-red-300">{message.error}</p>
                </div>
              </div>
            ) : (
              <div>
                {/* Assistant Markdown Body */}
                <div className="prose prose-invert max-w-none text-sm leading-relaxed text-slate-200">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {message.content}
                  </ReactMarkdown>
                </div>

                {/* Clarifying Question Options Pill Bar */}
                {message.responseMeta?.clarification && onSendClarification && (
                  <div className="mt-3 pt-3 border-t border-slate-800/80">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-400 mb-2">
                      <HelpCircle className="w-3.5 h-3.5" />
                      <span>Refine your query:</span>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <button
                        onClick={() => onSendClarification('Show overall pipeline')}
                        className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-sky-300 border border-slate-700 rounded-md text-xs font-medium transition-colors"
                      >
                        Overall Pipeline
                      </button>
                      <button
                        onClick={() => onSendClarification('How is our Mining sector pipeline?')}
                        className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-sky-300 border border-slate-700 rounded-md text-xs font-medium transition-colors"
                      >
                        Mining Sector
                      </button>
                      <button
                        onClick={() => onSendClarification('How is our Renewables sector pipeline?')}
                        className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-sky-300 border border-slate-700 rounded-md text-xs font-medium transition-colors"
                      >
                        Renewables Sector
                      </button>
                      <button
                        onClick={() => onSendClarification('How is our pipeline looking this quarter?')}
                        className="px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-sky-300 border border-slate-700 rounded-md text-xs font-medium transition-colors"
                      >
                        This Quarter Only
                      </button>
                    </div>
                  </div>
                )}

                {/* Metadata & Footer (Sources & Audit info) */}
                {message.responseMeta && (
                  <div className="mt-3 pt-3 border-t border-slate-800/60 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                    <div className="flex items-center gap-3 flex-wrap">
                      <span className="flex items-center gap-1">
                        <Database className="w-3 h-3 text-sky-500" />
                        <span>Sources: <strong>{message.responseMeta.sources.deals_used}</strong> deals, <strong>{message.responseMeta.sources.work_orders_used}</strong> work orders</span>
                      </span>
                      <span className="bg-slate-800/80 px-1.5 py-0.5 rounded text-[10px] uppercase font-mono text-slate-400">
                        {message.responseMeta.sources.source_type}
                      </span>
                    </div>

                    <button
                      onClick={handleCopy}
                      className="flex items-center gap-1 hover:text-slate-300 transition-colors"
                      title="Copy response"
                    >
                      {copied ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                      <span>{copied ? 'Copied' : 'Copy'}</span>
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* User Icon */}
      {isUser && (
        <div className="w-8 h-8 rounded-lg bg-slate-800 border border-slate-700 flex-shrink-0 flex items-center justify-center text-slate-300">
          <User className="w-4 h-4" />
        </div>
      )}
    </div>
  );
};
