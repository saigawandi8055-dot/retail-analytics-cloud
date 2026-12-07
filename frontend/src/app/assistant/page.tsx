"use client";

import { useEffect, useRef, useState } from "react";
import { AlertCircle, Bot, Database, Plus, Send, Sparkles } from "lucide-react";
import AppShell from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

const GENERAL_PROMPTS = [
  "Explain how K-Means clustering works in simple terms",
  "Write a Python function to compute moving average with edge-case handling",
  "Draft a concise Q4 retail retention strategy email",
];

const DATASET_PROMPTS = [
  "Which category generates the highest revenue?",
  "Which region has the highest profit?",
  "Which customers are at risk?",
];

export default function AIAssistantPage() {
  const [datasetId, setDatasetId] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [errorBanner, setErrorBanner] = useState("");
  const [aiStatus, setAiStatus] = useState<{
    general_ai_available: boolean;
    primary_provider: string | null;
    configured_providers: string[];
    usage?: { used_last_hour: number; limit_per_hour: number; remaining: number };
  } | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const refreshStatus = () => {
    apiFetch("/api/assistant/status")
      .then(setAiStatus)
      .catch(() =>
        setAiStatus({
          general_ai_available: false,
          primary_provider: null,
          configured_providers: [],
        })
      );
  };

  useEffect(() => {
    const id = localStorage.getItem("rac_active_dataset") || "";
    setDatasetId(id);
    refreshStatus();

    const handler = (e: any) => setDatasetId(e.detail);
    window.addEventListener("rac-dataset-changed", handler);
    return () => window.removeEventListener("rac-dataset-changed", handler);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const startNewChat = () => {
    setConversationId(null);
    setMessages([]);
    setErrorBanner("");
  };

  const sendQuestion = async (q: string) => {
    if (!q.trim() || loading) return;
    setErrorBanner("");
    setMessages((prev) => [...prev, { role: "user", content: q }]);
    setInput("");
    setLoading(true);
    try {
      const res = await apiFetch("/api/assistant/chat", {
        method: "POST",
        body: JSON.stringify({
          dataset_id: datasetId || null,
          question: q,
          conversation_id: conversationId,
        }),
      });
      setConversationId(res.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.answer,
          mode: res.mode,
          provider: res.provider,
          fallbackUsed: res.fallback_used,
          usedDataset: res.used_dataset_context,
          followUps: res.follow_up_questions,
        },
      ]);
      refreshStatus();
    } catch (err: any) {
      setErrorBanner(err.message || "Failed to reach AI Assistant.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell>
      <div className="max-w-4xl mx-auto space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-[#172554]">AI Assistant</h1>
            <p className="text-sm text-[#40577F]">
              General-purpose conversational AI with verified access to your active retail dataset.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {aiStatus && (
              <span
                className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold ${
                  aiStatus.general_ai_available
                    ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                    : "bg-amber-50 text-amber-800 border border-amber-200"
                }`}
              >
                <Sparkles className="w-3.5 h-3.5" />
                {aiStatus.general_ai_available
                  ? `AI Ready (${aiStatus.configured_providers.join(" → ")})`
                  : "No AI Provider Configured"}
              </span>
            )}
            {aiStatus?.usage && (
              <span className="text-xs text-slate-500 px-2 py-1 rounded bg-white border border-slate-200">
                {aiStatus.usage.remaining}/{aiStatus.usage.limit_per_hour} msgs left/hr
              </span>
            )}
            <button
              onClick={startNewChat}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-[#172554] hover:bg-slate-50"
            >
              <Plus className="w-3.5 h-3.5" /> New Chat
            </button>
          </div>
        </div>

        {errorBanner && (
          <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-sm text-rose-700 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorBanner}</span>
          </div>
        )}

        <div className="card-surface p-6 min-h-[460px] flex flex-col justify-between space-y-4">
          <div className="space-y-4 overflow-y-auto max-h-[500px] pr-1">
            {messages.length === 0 ? (
              <div className="text-center py-8 space-y-5">
                <Bot className="w-10 h-10 text-[#168C83] mx-auto" />
                <p className="text-sm text-slate-600 max-w-md mx-auto">
                  Ask any general question (coding, math, writing, strategy, concepts) or ask about
                  your uploaded retail dataset.
                </p>

                <div className="space-y-3">
                  <div className="flex flex-wrap justify-center gap-2">
                    {GENERAL_PROMPTS.map((q) => (
                      <button
                        key={q}
                        onClick={() => sendQuestion(q)}
                        className="px-3 py-1.5 rounded-full bg-[#E9EEF6] text-[#172554] text-xs font-medium hover:bg-slate-200"
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                  {datasetId && (
                    <div className="flex flex-wrap justify-center gap-2">
                      {DATASET_PROMPTS.map((q) => (
                        <button
                          key={q}
                          onClick={() => sendQuestion(q)}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-teal-50 border border-teal-200 text-[#168C83] text-xs font-medium hover:bg-teal-100"
                        >
                          <Database className="w-3 h-3" /> {q}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ) : (
              messages.map((m, idx) => (
                <div
                  key={idx}
                  className={`p-4 rounded-xl text-sm whitespace-pre-wrap ${
                    m.role === "user"
                      ? "bg-[#172554] text-white ml-auto max-w-[80%]"
                      : "bg-[#F7F8FC] border border-slate-200 text-slate-800 mr-auto max-w-[90%]"
                  }`}
                >
                  {m.content}
                  {m.mode && (
                    <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
                      <span>Provider/Mode: {m.provider || m.mode}</span>
                      {m.fallbackUsed && (
                        <span className="px-1.5 py-0.5 rounded bg-amber-50 text-amber-700 font-medium">
                          Fallback Used
                        </span>
                      )}
                      {m.usedDataset && (
                        <span className="px-1.5 py-0.5 rounded bg-teal-50 text-[#168C83] font-medium">
                          Dataset Context Used
                        </span>
                      )}
                    </div>
                  )}
                  {m.followUps && m.followUps.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {m.followUps.map((fq: string) => (
                        <button
                          key={fq}
                          onClick={() => sendQuestion(fq)}
                          className="px-2.5 py-1 rounded bg-white border border-slate-200 text-xs text-[#172554] hover:bg-slate-50"
                        >
                          {fq}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              ))
            )}
            {loading && <div className="text-xs text-slate-500">Generating response...</div>}
            <div ref={bottomRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendQuestion(input);
            }}
            className="flex gap-2 pt-2 border-t border-slate-200"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask anything — general questions, code, business strategy, or your dataset..."
              className="flex-1 border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#168C83]"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="px-4 py-2 rounded-lg bg-[#168C83] text-white text-sm font-semibold hover:bg-[#12736b] disabled:opacity-50 inline-flex items-center gap-1.5"
            >
              <Send className="w-4 h-4" /> Ask
            </button>
          </form>
        </div>
      </div>
    </AppShell>
  );
}
