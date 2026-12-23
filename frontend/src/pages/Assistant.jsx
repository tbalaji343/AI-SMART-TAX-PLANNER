import { useCallback, useEffect, useRef, useState } from 'react';
import { Bot, Send, Sparkles, Trash2, User } from 'lucide-react';
import { api } from '../lib/api';
import { formatDateTime } from '../lib/format';
import { Badge, DisclaimerNote, ErrorBanner, LoadingState } from '../components/UI';

const QUICK_PROMPTS = [
  'Which tax regime is better for me?',
  'How can I reduce my income tax?',
  'What deductions can I claim?',
  'How much tax should I pay?',
  'How can I plan my investments?',
  'Show my FY 2026-27 tax slabs',
];

function renderSafeMarkdown(text) {
  if (!text) return null;
  const lines = text.split('\n');
  return lines.map((line, i) => {
    const trimmed = line.trim();
    if (!trimmed) return <div key={i} className="h-2" />;

    // Parse **bold** and *italic* safely without dangerouslySetInnerHTML
    const parseInline = (str) => {
      const parts = [];
      const regex = /(\*\*[^*]+\*\*|_[^_]+_|\*[^*]+\*)/g;
      let lastIndex = 0;
      let match;
      while ((match = regex.exec(str)) !== null) {
        if (match.index > lastIndex) {
          parts.push(str.slice(lastIndex, match.index));
        }
        const token = match[0];
        if (token.startsWith('**')) {
          parts.push(
            <strong key={match.index} className="font-bold">
              {token.slice(2, -2)}
            </strong>
          );
        } else {
          parts.push(
            <em key={match.index} className="italic opacity-90">
              {token.slice(1, -1)}
            </em>
          );
        }
        lastIndex = regex.lastIndex;
      }
      if (lastIndex < str.length) {
        parts.push(str.slice(lastIndex));
      }
      return parts;
    };

    if (trimmed.startsWith('- ') || /^\d+\.\s/.test(trimmed)) {
      return (
        <div key={i} className="flex items-start gap-2 pl-1">
          <span className="text-emerald-600 dark:text-emerald-400 mt-0.5 shrink-0">•</span>
          <span>{parseInline(trimmed.replace(/^-\s+/, ''))}</span>
        </div>
      );
    }

    return <p key={i}>{parseInline(line)}</p>;
  });
}

export default function Assistant() {
  const [messages, setMessages] = useState([]);
  const [status, setStatus] = useState(null);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  const bottomRef = useRef(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [st, hist] = await Promise.all([api.assistantStatus(), api.chatHistory()]);
      setStatus(st);
      setMessages(hist);
    } catch (err) {
      setError(err.message || 'Could not load AI Tax Assistant.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  const sendMessage = async (textOverride) => {
    const question = (textOverride ?? input).trim();
    if (!question || sending) return;
    setError('');
    setInput('');
    setSending(true);
    const optimisticId = `temp-${Date.now()}`;
    setMessages((prev) => [
      ...prev,
      { id: optimisticId, role: 'user', content: question, created_at: new Date().toISOString() },
    ]);
    try {
      const res = await api.sendChat({ message: question });
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== optimisticId),
        res.user_message,
        res.assistant_message,
      ]);
    } catch (err) {
      setMessages((prev) => prev.filter((m) => m.id !== optimisticId));
      setError(err.message || 'Failed to send message.');
    } finally {
      setSending(false);
    }
  };

  const handleClear = async () => {
    if (!window.confirm('Clear all chat history?')) return;
    try {
      await api.clearChat();
      setMessages([]);
    } catch (err) {
      setError(err.message || 'Failed to clear history.');
    }
  };

  if (loading) return <LoadingState message="Starting TaxPilot AI Assistant..." />;

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2">
            <Bot className="w-6 h-6 text-brand-700 dark:text-brand-400" />
            AI Tax Assistant (TaxPilot)
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Context-aware answers based on your saved income, deductions, and selected financial year.
          </p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          {status && (
            <Badge tone={status.live_llm ? 'green' : 'blue'}>
              <Sparkles className="w-3.5 h-3.5" />
              {status.label}
            </Badge>
          )}
          {messages.length > 0 && (
            <button type="button" onClick={handleClear} className="btn-secondary py-2 px-3 text-xs">
              <Trash2 className="w-3.5 h-3.5" /> Clear
            </button>
          )}
        </div>
      </div>

      <ErrorBanner message={error} />

      <div className="card flex flex-col h-[580px] overflow-hidden">
        {/* Chat Messages */}
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center gap-3 px-6">
              <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-brand-700 to-emerald-600 text-white flex items-center justify-center shadow-md">
                <Bot className="w-7 h-7" />
              </div>
              <h3 className="font-bold text-slate-900 dark:text-white">
                Ask TaxPilot AI anything about your taxes
              </h3>
              <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md">
                Try clicking one of the quick questions below to analyze your regime choice, deductions, or investment plan.
              </p>
            </div>
          ) : (
            messages.map((msg) => {
              const isUser = msg.role === 'user';
              return (
                <div
                  key={msg.id}
                  className={`flex items-start gap-3 ${isUser ? 'flex-row-reverse' : ''}`}
                >
                  <div
                    className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 ${
                      isUser
                        ? 'bg-brand-700 text-white'
                        : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                    }`}
                  >
                    {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                  </div>
                  <div
                    className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed space-y-1 ${
                      isUser
                        ? 'bg-brand-700 text-white rounded-tr-sm'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-100 rounded-tl-sm'
                    }`}
                  >
                    {renderSafeMarkdown(msg.content)}
                    <p
                      className={`text-[10px] pt-1 ${
                        isUser ? 'text-blue-200 text-right' : 'text-slate-400'
                      }`}
                    >
                      {formatDateTime(msg.created_at)}
                      {!isUser && msg.provider ? ` · ${msg.provider}` : ''}
                    </p>
                  </div>
                </div>
              );
            })
          )}

          {sending && (
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-xl bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 flex items-center justify-center">
                <Bot className="w-4 h-4" />
              </div>
              <div className="rounded-2xl bg-slate-100 dark:bg-slate-800 px-4 py-3 text-xs text-slate-500 animate-pulse">
                Analyzing your tax profile...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Quick Prompts */}
        <div className="px-4 py-2.5 border-t border-slate-100 dark:border-slate-800 bg-slate-50/80 dark:bg-slate-900/80 flex gap-2 overflow-x-auto">
          {QUICK_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => sendMessage(prompt)}
              disabled={sending}
              className="whitespace-nowrap rounded-full border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 hover:border-brand-400 hover:text-brand-700 dark:hover:text-brand-300 px-3 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-200 transition"
            >
              {prompt}
            </button>
          ))}
        </div>

        {/* Input Bar */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="p-3 border-t border-slate-200 dark:border-slate-800 flex items-center gap-2 bg-white dark:bg-slate-900"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about tax slabs, 80C/80D/NPS, HRA, or Old vs New regime..."
            className="input-field"
            maxLength={2000}
            disabled={sending}
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="btn-primary px-5 py-2.5 shrink-0"
          >
            <Send className="w-4 h-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </div>

      <DisclaimerNote
        text={
          status?.live_llm
            ? 'AI responses are grounded in your tax profile and provided for informational guidance only. Verify with a Chartered Accountant or incometax.gov.in before filing.'
            : 'Running in built-in TaxPilot rule-based advisory mode (no external API key configured). Set GEMINI_API_KEY or OPENAI_API_KEY in backend/.env to enable live LLM responses. Always verify tax advice with a qualified CA or incometax.gov.in.'
        }
      />
    </div>
  );
}
