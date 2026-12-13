import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bot, ExternalLink, MessageCircle, Send, X } from 'lucide-react';
import api from '../services/api';
import { useApp } from '../context/AppContext';

export const FloatingChatbot: React.FC = () => {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState('');
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<{ role: 'user' | 'assistant'; content: string }[]>([
    {
      role: 'assistant',
      content:
        'Hi! I am TruthLens AI Assistant. Ask me about deepfake checks, scam indicators, content provenance, cyber laws, or reporting on 1930.',
    },
  ]);
  const { prefs } = useApp();
  const navigate = useNavigate();

  const sendQuick = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    const text = input.trim();
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: text }]);
    setLoading(true);
    try {
      const res = await api.post('/chat/message', {
        message: text,
        conversation_id: conversationId,
        language: prefs.language,
        external_ai_consent: prefs.external_ai_consent,
      });
      if (res.data.conversation_id) setConversationId(res.data.conversation_id);
      setMessages((prev) => [...prev, { role: 'assistant', content: res.data.reply.content }]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: 'Unable to reach TruthLens AI service right now. For urgent fraud, dial 1930 or visit cybercrime.gov.in.',
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed bottom-20 right-4 lg:bottom-5 lg:right-5 z-40">
      {open && (
        <div className="mb-3 w-80 sm:w-96 bg-white dark:bg-[#172033] rounded-2xl shadow-2xl border border-slate-200 dark:border-slate-700 overflow-hidden flex flex-col">
          <div className="bg-[#6366F1] text-white px-4 py-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Bot className="w-5 h-5" />
              <div>
                <p className="text-sm font-bold leading-tight">TruthLens AI Assistant</p>
                <p className="text-[11px] text-indigo-100">Evidence &amp; Cyber Law Explainer</p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={() => {
                  setOpen(false);
                  navigate('/ai-assistant');
                }}
                title="Open full AI Assistant"
                className="p-1.5 rounded-lg hover:bg-white/20"
              >
                <ExternalLink className="w-4 h-4" />
              </button>
              <button type="button" onClick={() => setOpen(false)} className="p-1.5 rounded-lg hover:bg-white/20">
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="h-72 overflow-y-auto p-3 space-y-2.5 text-sm bg-slate-50 dark:bg-[#080D19]">
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`p-2.5 rounded-xl whitespace-pre-wrap ${
                  m.role === 'user'
                    ? 'bg-[#6366F1] text-white ml-8'
                    : 'bg-white dark:bg-[#172033] text-slate-800 dark:text-slate-100 mr-6 border border-slate-200 dark:border-slate-700'
                }`}
              >
                {m.content}
              </div>
            ))}
            {loading && <p className="text-xs text-slate-400 px-2">TruthLens AI is analyzing...</p>}
          </div>

          <form onSubmit={sendQuick} className="p-2.5 bg-white dark:bg-[#172033] border-t border-slate-200 dark:border-slate-700 flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about fraud or deepfakes..."
              className="flex-1 text-sm px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-[#111827] focus:outline-none focus:ring-2 focus:ring-[#6366F1]"
            />
            <button
              type="submit"
              disabled={loading}
              className="px-3 py-2 rounded-xl bg-[#6366F1] hover:bg-indigo-600 text-white disabled:opacity-50"
              aria-label="Send message"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      )}

      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="w-14 h-14 rounded-full bg-[#6366F1] hover:bg-[#06B6D4] text-white shadow-xl flex items-center justify-center transition-all hover:scale-105"
        aria-label="Open TruthLens AI Assistant"
      >
        {open ? <X className="w-6 h-6" /> : <MessageCircle className="w-6 h-6" />}
      </button>
    </div>
  );
};
