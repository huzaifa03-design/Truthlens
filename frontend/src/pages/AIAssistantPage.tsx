import React, { useEffect, useState } from 'react';
import { Bot, ExternalLink, Mic, MicOff, Send, Trash2, Volume2 } from 'lucide-react';
import api from '../services/api';
import { useApp } from '../context/AppContext';
import type { ChatMessage } from '../types';

export const AIAssistantPage: React.FC = () => {
  const { prefs, updatePrefs, pendingChatContext, setPendingChatContext, speakText } = useApp();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);
  const [suggested, setSuggested] = useState<string[]>([
    'How do I report a UPI scam on 1930?',
    'What is Section 66D of the IT Act, 2000?',
    'How do I spot a fake Digital Arrest video call?',
    'What should I do if I shared an OTP by mistake?',
  ]);

  useEffect(() => {
    api
      .get<ChatMessage[]>('/chat/history')
      .then((r) => setMessages(r.data))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (pendingChatContext) {
      setInput(
        `Please explain why this ${pendingChatContext.modality.toUpperCase()} scan was marked "${pendingChatContext.risk_level}" (${pendingChatContext.fraud_category}), what precautions I should take, and which Indian cyber laws apply.`
      );
    }
  }, [pendingChatContext]);

  const sendMessage = async (msgText?: string) => {
    const text = (msgText ?? input).trim();
    if (!text || loading) return;
    if (!msgText) setInput('');
    setLoading(true);

    const optimisticUser: ChatMessage = {
      id: Date.now(),
      role: 'user',
      content: text,
      citations: [],
      mode_used: 'user_input',
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);

    try {
      const res = await api.post('/chat/message', {
        message: text,
        conversation_id: conversationId,
        language: prefs.language,
        detection_context: pendingChatContext,
        external_ai_consent: prefs.external_ai_consent,
      });
      setConversationId(res.data.conversation_id);
      setMessages((prev) => [...prev, res.data.reply]);
      if (res.data.suggested_questions?.length) {
        setSuggested(res.data.suggested_questions);
      }
      setPendingChatContext(null);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          role: 'assistant',
          content: 'Unable to reach SafeNet AI Assistant right now. For urgent cyber fraud, dial 1930.',
          citations: [],
          mode_used: 'error',
          created_at: new Date().toISOString(),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const clearHistory = async () => {
    await api.delete('/chat/history').catch(() => {});
    setMessages([]);
    setConversationId(null);
  };

  const startVoiceInput = () => {
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) {
      alert('Speech-to-text is not supported in this browser.');
      return;
    }
    const rec = new SpeechRec();
    rec.lang = prefs.language === 'hi' ? 'hi-IN' : prefs.language === 'kn' ? 'kn-IN' : 'en-IN';
    setListening(true);
    rec.onresult = (evt: any) => {
      const transcript = evt.results?.[0]?.[0]?.transcript;
      if (transcript) setInput(transcript);
      setListening(false);
    };
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    rec.start();
  };

  return (
    <div className="max-w-5xl mx-auto space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white flex items-center gap-2.5">
            <Bot className="w-7 h-7 text-[#5636B8]" />
            SafeNet AI Cybersecurity Assistant
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
            Grounded in verified India Code, RBI, CERT-In, MeitY, and NCRP documentation. Never share real OTPs, PINs, or passwords.
          </p>
        </div>
        <button
          type="button"
          onClick={clearHistory}
          className="px-3.5 py-2 rounded-xl border border-purple-200 dark:border-slate-700 text-xs font-semibold hover:bg-red-50 hover:text-red-600 inline-flex items-center gap-1.5"
        >
          <Trash2 className="w-4 h-4" />
          Clear History
        </button>
      </div>

      {/* Consent Notice */}
      <div className="p-3.5 rounded-2xl bg-white dark:bg-[#17192E] border border-purple-100 dark:border-slate-800 flex flex-wrap items-center justify-between gap-3 text-xs">
        <label className="flex items-center gap-2 font-medium text-slate-700 dark:text-slate-200">
          <input
            type="checkbox"
            checked={prefs.external_ai_consent}
            onChange={(e) => updatePrefs({ external_ai_consent: e.target.checked })}
          />
          Allow external LLM response synthesis (when API key configured). If unchecked or no key is set, SafeNet uses local Knowledge-Base FAQ Retrieval Mode.
        </label>
      </div>

      {pendingChatContext && (
        <div className="p-3.5 rounded-xl bg-purple-50 dark:bg-purple-950/40 border border-purple-200 dark:border-purple-800 text-xs flex items-center justify-between gap-3">
          <span>
            <strong>Attached Scan Context:</strong> {pendingChatContext.modality.toUpperCase()} · {pendingChatContext.risk_level} ({pendingChatContext.fraud_category})
          </span>
          <button type="button" onClick={() => setPendingChatContext(null)} className="text-red-600 font-semibold">
            Detach
          </button>
        </div>
      )}

      {/* Chat Area */}
      <div className="safenet-card bg-white dark:bg-[#17192E] rounded-2xl shadow-card border border-purple-100 dark:border-slate-800 flex flex-col h-[520px]">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 && (
            <div className="text-center py-12 space-y-3">
              <Bot className="w-12 h-12 text-[#5636B8] mx-auto opacity-80" />
              <p className="font-bold text-slate-800 dark:text-white">Ask SafeNet AI Assistant</p>
              <p className="text-xs text-slate-500 max-w-md mx-auto">
                Ask about phishing links, UPI/OTP scams, Indian cyber laws, deepfakes, or how to report fraud.
              </p>
            </div>
          )}

          {messages.map((m) => (
            <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[85%] rounded-2xl p-4 text-sm space-y-2 ${
                  m.role === 'user'
                    ? 'bg-[#5636B8] text-white'
                    : 'bg-[#F8F7FF] dark:bg-slate-800 text-slate-800 dark:text-slate-100 border border-purple-100 dark:border-slate-700'
                }`}
              >
                <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>
                {m.role === 'assistant' && (
                  <div className="pt-2 border-t border-purple-100 dark:border-slate-700 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                    <span>Mode: {m.mode_used}</span>
                    <button
                      type="button"
                      onClick={() => speakText(m.content)}
                      className="inline-flex items-center gap-1 text-[#5636B8] dark:text-purple-300 font-semibold"
                    >
                      <Volume2 className="w-3.5 h-3.5" /> Listen
                    </button>
                  </div>
                )}
                {m.citations?.length > 0 && (
                  <div className="pt-1 space-y-1">
                    <p className="text-[11px] font-bold text-[#5636B8] dark:text-purple-300">Verified Sources:</p>
                    {m.citations.map((c, idx) => (
                      <a
                        key={idx}
                        href={c.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="block text-[11px] text-slate-600 dark:text-slate-300 hover:text-[#5636B8] truncate"
                      >
                        • {c.title} ({c.organization}) <ExternalLink className="inline w-3 h-3" />
                      </a>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {loading && <p className="text-xs text-slate-500">Retrieving verified guidance...</p>}
        </div>

        {/* Suggested Prompts */}
        <div className="px-4 py-2 border-t border-purple-100 dark:border-slate-800 flex flex-wrap gap-2">
          {suggested.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => sendMessage(q)}
              className="text-xs px-3 py-1.5 rounded-full bg-purple-50 dark:bg-slate-800 text-[#5636B8] dark:text-purple-300 hover:bg-purple-100"
            >
              {q}
            </button>
          ))}
        </div>

        {/* Input Bar */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="p-3 border-t border-purple-100 dark:border-slate-800 flex gap-2"
        >
          <button
            type="button"
            onClick={startVoiceInput}
            className={`p-3 rounded-xl border ${
              listening ? 'bg-red-100 border-red-300 text-red-600' : 'border-purple-200 dark:border-slate-700'
            }`}
            title="Voice input"
          >
            {listening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
          </button>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about scams, cyber laws, or reporting steps..."
            className="flex-1 px-4 py-2.5 rounded-xl border border-purple-200 dark:border-slate-700 bg-[#F8F7FF] dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-[#5636B8]"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-5 py-2.5 rounded-xl bg-[#5636B8] hover:bg-[#7655D6] text-white font-semibold inline-flex items-center gap-1.5 disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
            Send
          </button>
        </form>
      </div>
    </div>
  );
};
