"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  Bot,
  Clock,
  Database,
  History,
  Plus,
  RefreshCw,
  RotateCcw,
  Send,
  Sparkles,
  WifiOff,
} from "lucide-react";
import AppShell from "@/components/AppShell";
import {
  authorizedRequest,
  apiFetch,
} from "@/lib/api";

const GENERAL_PROMPTS = [
  "What is data analytics?",
  "Write a Python program to sort a list",
  "What is the difference between SQL and NoSQL?",
  "Give me a business idea",
];

const DATASET_PROMPTS = [
  "What is the total revenue?",
  "Which product category generates the highest profit?",
  "Which region performs best?",
  "What recommendations can improve profitability?",
];

function FormattedMessage({ content }: { content: string }) {
  // Split fenced code blocks ```lang ... ```
  const segments = content.split(/(```[\s\S]*?```)/g);
  return (
    <div className="space-y-2 leading-relaxed">
      {segments.map((seg, idx) => {
        if (seg.startsWith("```") && seg.endsWith("```")) {
          const inner = seg.slice(3, -3);
          const firstNewline = inner.indexOf("\n");
          const lang = firstNewline > -1 ? inner.slice(0, firstNewline).trim() : "";
          const code = firstNewline > -1 ? inner.slice(firstNewline + 1) : inner;
          return (
            <div key={idx} className="rounded-lg overflow-hidden border border-slate-700 bg-slate-900 text-slate-100 text-xs my-2">
              {lang && (
                <div className="px-3 py-1 bg-slate-800 text-slate-300 font-mono text-[11px] border-b border-slate-700">
                  {lang}
                </div>
              )}
              <pre className="p-3 overflow-x-auto font-mono">
                <code>{code}</code>
              </pre>
            </div>
          );
        }
        return (
          <div key={idx} className="space-y-1.5">
            {seg.split("\n").map((line, lIdx) => {
              const trimmed = line.trim();
              if (!trimmed) return <div key={lIdx} className="h-1" />;
              // Inline bold **text** and inline code `code`
              const parts = line.split(/(\*\*.*?\*\*|`[^`]+`)/g).map((p, pIdx) => {
                if (p.startsWith("**") && p.endsWith("**")) {
                  return <strong key={pIdx} className="font-semibold">{p.slice(2, -2)}</strong>;
                }
                if (p.startsWith("`") && p.endsWith("`")) {
                  return (
                    <code key={pIdx} className="px-1 py-0.5 rounded bg-slate-200/70 text-[#172554] font-mono text-xs">
                      {p.slice(1, -1)}
                    </code>
                  );
                }
                return <React.Fragment key={pIdx}>{p}</React.Fragment>;
              });

              if (trimmed.startsWith("### ")) {
                return <h4 key={lIdx} className="font-bold text-[#172554] text-sm pt-1">{trimmed.slice(4)}</h4>;
              }
              if (trimmed.startsWith("## ")) {
                return <h3 key={lIdx} className="font-bold text-[#172554] text-base pt-1">{trimmed.slice(3)}</h3>;
              }
              if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
                return <div key={lIdx} className="pl-3 flex gap-2"><span>•</span><div>{parts.slice(0)}</div></div>;
              }
              return <p key={lIdx}>{parts}</p>;
            })}
          </div>
        );
      })}
    </div>
  );
}

export default function AIAssistantPage() {
  const [datasetId, setDatasetId] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [conversations, setConversations] = useState<any[]>([]);
  const [showHistory, setShowHistory] = useState(false);
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [statusLabel, setStatusLabel] = useState("Generating response...");
  const [demoMode, setDemoMode] = useState(false);
  const [errorBanner, setErrorBanner] = useState("");
  const [lastFailedQuestion, setLastFailedQuestion] = useState<string | null>(null);
  const [aiStatus, setAiStatus] = useState<{
    overall_status: "available" | "fallback_active" | "unavailable" | "unconfigured";
    general_ai_available: boolean;
    active_provider: string | null;
    active_model: string | null;
    primary_provider: string | null;
    configured_providers: string[];
    providers?: { name: string; status: string; error?: string }[];
    usage?: { used_last_hour: number; limit_per_hour: number; remaining: number };
  } | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const [connectionFailed, setConnectionFailed] = useState(false);
  const refreshStatus = (force = false) => {
    apiFetch(`/api/assistant/status${force ? "?force=true" : ""}`)
      .then(status => { setConnectionFailed(false); setAiStatus(status); })
      .catch(() => {
        setConnectionFailed(true);
        setAiStatus({
          overall_status: "unavailable",
          general_ai_available: false,
          active_provider: null,
          active_model: null,
          primary_provider: null,
          configured_providers: [],
        });
      });
  };

  const loadConversations = () => {
    apiFetch("/api/assistant/conversations")
      .then(setConversations)
      .catch(() => {});
  };

  useEffect(() => {
    const id = localStorage.getItem("rac_active_dataset") || "";
    setDatasetId(id);
    refreshStatus();
    loadConversations();

    const handler = (e: any) => {
      setDatasetId(e.detail);
      startNewChat();
    };
    window.addEventListener("rac-dataset-changed", handler);
    return () => window.removeEventListener("rac-dataset-changed", handler);
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  useEffect(() => {
    if (!aiStatus || aiStatus.general_ai_available || loading) return;
    const timer = window.setTimeout(() => {
      if (!document.hidden) refreshStatus();
    }, 60000);
    const resume = () => { if (!document.hidden) refreshStatus(); };
    document.addEventListener("visibilitychange", resume);
    return () => { clearTimeout(timer); document.removeEventListener("visibilitychange", resume); };
  }, [aiStatus, loading]);

  const startNewChat = () => {
    setConversationId(null);
    setMessages([]);
    setErrorBanner("");
    setLastFailedQuestion(null);
  };

  const openConversation = async (id: string) => {
    try {
      const data = await apiFetch(`/api/assistant/conversations/${id}`);
      setConversationId(data.id);
      setMessages(
        data.messages.map((m: any) => ({
          role: m.role,
          content: m.content,
          mode: m.metadata?.mode,
          provider: m.metadata?.provider,
          model: m.metadata?.model,
          fallbackUsed: m.metadata?.fallback_used,
          demoMode: m.metadata?.demo_mode,
          usedDataset: m.metadata?.used_dataset_context,
          followUps: m.metadata?.follow_up_questions,
          timings: m.metadata?.timings,
        }))
      );
      setShowHistory(false);
    } catch (err: any) {
      setErrorBanner(err.message || "Failed to load conversation.");
    }
  };

  const retryLiveAI = async () => {
    setErrorBanner("");
    try {
      const latest = await apiFetch("/api/assistant/status?force=true");
      setAiStatus(latest);
      if (latest.general_ai_available) {
        setDemoMode(false);
      } else {
        setErrorBanner(
          "Live AI providers are still unavailable. Staying in Offline Demo Mode."
        );
      }
    } catch {
      setErrorBanner("Could not reach backend to verify Live AI.");
    }
  };

  const sendQuestion = async (q: string, forceDemo?: boolean) => {
    const trimmed = q.trim();
    if (!trimmed || loading) return;
    if (trimmed.length > 4000) {
      setErrorBanner("Message exceeds the 4,000 character limit.");
      return;
    }

    const useDemo = forceDemo !== undefined ? forceDemo : demoMode;
    setErrorBanner("");
    setLastFailedQuestion(null);
    setStatusLabel(useDemo ? "Preparing Offline Demo response..." : "Connecting to AI...");
    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setInput("");
    setLoading(true);

    let streamedIndex: number | null = null;

    try {
      const res = await authorizedRequest("/api/assistant/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          dataset_id: datasetId || null,
          question: trimmed,
          conversation_id: conversationId,
          demo_mode: useDemo,
        }),
      });
      let completed = false;
      if (!res.ok || !res.body) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || "Failed to reach AI Assistant.");
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let accumulatedText = "";

      const ensureAssistantBubble = (meta?: any) => {
        setMessages((prev) => {
          if (streamedIndex !== null && prev[streamedIndex]) {
            const copy = [...prev];
            copy[streamedIndex] = {
              ...copy[streamedIndex],
              content: accumulatedText,
              ...(meta || {}),
            };
            return copy;
          }
          streamedIndex = prev.length;
          return [
            ...prev,
            {
              role: "assistant",
              content: accumulatedText,
              ...(meta || {}),
            },
          ];
        });
      };

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        // Normalize CRLF if present and process complete SSE frames
        buffer = buffer.replace(/\r\n/g, "\n");
        let sepIndex: number;
        while ((sepIndex = buffer.indexOf("\n\n")) !== -1) {
          const frame = buffer.slice(0, sepIndex);
          buffer = buffer.slice(sepIndex + 2);
          if (!frame.trim()) continue;

          let eventName = "message";
          const dataLines: string[] = [];
          for (const line of frame.split("\n")) {
            if (line.startsWith("event:")) {
              eventName = line.slice(6).trim();
            } else if (line.startsWith("data:")) {
              dataLines.push(line.slice(5).trim());
            }
          }
          if (dataLines.length === 0) continue;

          let data: any;
          try {
            data = JSON.parse(dataLines.join("\n"));
          } catch {
            continue;
          }

          if (eventName === "error") throw new Error(data.message || "Response interrupted. Please retry.");
          if (eventName === "status" && data.message) {
            setStatusLabel(data.message);
          } else if (eventName === "meta") {
            ensureAssistantBubble({
              mode: data.mode,
              provider: data.provider,
              model: data.model,
              fallbackUsed: data.fallback_used,
              demoMode: data.demo_mode,
              usedDataset: data.used_dataset_context,
            });
          } else if (eventName === "chunk" && data.text) {
            accumulatedText += data.text;
            ensureAssistantBubble();
          } else if (eventName === "done") {
            completed = true;
            setConversationId(data.conversation_id);
            ensureAssistantBubble({
              mode: data.mode,
              provider: data.provider,
              model: data.model,
              fallbackUsed: data.fallback_used,
              demoMode: data.demo_mode,
              usedDataset: data.used_dataset_context,
              followUps: data.follow_up_questions,
              timings: data.timings,
            });
            if (data.mode === "provider_unavailable" || data.mode === "no_provider_configured") {
              setLastFailedQuestion(trimmed);
            }
          }
        }
      }

      if (!completed || !accumulatedText.trim()) throw new Error("The answer was interrupted. Please retry.");
      refreshStatus();
      loadConversations();
    } catch (err: any) {
      setErrorBanner(err.message || "Failed to reach AI Assistant.");
      setLastFailedQuestion(trimmed);
    } finally {
      setLoading(false);
      setStatusLabel("Generating response...");
    }
  };

  const renderStatusBadge = () => {
    if (demoMode) {
      return (
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-900 border border-amber-300">
          <WifiOff className="w-3.5 h-3.5" />
          OFFLINE DEMO MODE
        </span>
      );
    }
    if (!aiStatus) return <span className="text-xs text-slate-600">Connecting to workspace…</span>;
    if (connectionFailed) return <span role="status" className="text-xs text-amber-800">Connection interrupted · Retry with refresh</span>;
    const st = aiStatus.overall_status;
    if (st === "available") {
      return (
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
          <Sparkles className="w-3.5 h-3.5" />
          Available: {aiStatus.active_provider} ({aiStatus.active_model})
        </span>
      );
    }
    if (st === "fallback_active") {
      return (
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200">
          <Sparkles className="w-3.5 h-3.5" />
          Fallback Active: {aiStatus.active_provider} ({aiStatus.active_model})
        </span>
      );
    }
    if (st === "unconfigured") {
      return (
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200">
          <AlertCircle className="w-3.5 h-3.5" />
          Unconfigured (No API Keys)
        </span>
      );
    }
    const errReason = aiStatus.providers?.find((p) => p.error)?.error;
    return (
      <span
        title={errReason || "Provider unavailable"}
        className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-rose-50 text-rose-700 border border-rose-200"
      >
        <AlertCircle className="w-3.5 h-3.5" />
        Unavailable{errReason ? `: ${errReason.slice(0, 48)}` : ""}
      </span>
    );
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
            {renderStatusBadge()}
            <button
              onClick={() => refreshStatus(true)}
              title="Refresh provider health"
              className="p-1.5 rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
            >
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
            {aiStatus?.usage && (
              <span className="text-xs text-slate-500 px-2.5 py-1 rounded bg-white border border-slate-200">
                {aiStatus.usage.remaining}/{aiStatus.usage.limit_per_hour} msgs left/hr
              </span>
            )}
            <button
              onClick={() => setDemoMode((v) => !v)}
              className={`inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border text-xs font-semibold ${
                demoMode
                  ? "border-amber-300 bg-amber-50 text-amber-900 hover:bg-amber-100"
                  : "border-slate-200 bg-white text-[#172554] hover:bg-slate-50"
              }`}
            >
              <WifiOff className="w-3.5 h-3.5" />
              {demoMode ? "Exit Demo Mode" : "Offline Demo"}
            </button>
            <button
              onClick={() => setShowHistory((v) => !v)}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-[#172554] hover:bg-slate-50"
            >
              <History className="w-3.5 h-3.5" /> History
            </button>
            <button
              onClick={startNewChat}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-[#172554] hover:bg-slate-50"
            >
              <Plus className="w-3.5 h-3.5" /> New Chat
            </button>
          </div>
        </div>

        {showHistory && (
          <div className="card-surface p-4 space-y-2">
            <p className="text-xs font-semibold uppercase text-slate-500">Recent Conversations</p>
            {conversations.length === 0 ? (
              <p className="text-xs text-slate-500">No saved conversations yet.</p>
            ) : (
              <div className="grid sm:grid-cols-2 gap-2 max-h-48 overflow-y-auto">
                {conversations.map((c) => (
                  <button
                    key={c.id}
                    onClick={() => openConversation(c.id)}
                    className={`text-left p-2.5 rounded-lg border text-xs truncate ${
                      c.id === conversationId
                        ? "border-[#168C83] bg-teal-50/50 text-[#172554] font-semibold"
                        : "border-slate-200 hover:bg-slate-50 text-slate-700"
                    }`}
                  >
                    {c.title}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {demoMode && (
          <div className="p-3 rounded-lg bg-amber-50 border border-amber-300 text-sm text-amber-900 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div className="flex items-center gap-2">
              <WifiOff className="w-4 h-4 shrink-0 text-amber-700" />
              <span>
                <strong>OFFLINE DEMO MODE:</strong> Responses use prepared general demos and real
                local dataset calculations (not Live Gemini AI).
              </span>
            </div>
            <button
              onClick={retryLiveAI}
              className="inline-flex items-center gap-1 px-3 py-1 rounded bg-white border border-amber-300 text-xs font-semibold text-amber-900 hover:bg-amber-100 shrink-0"
            >
              <RefreshCw className="w-3 h-3" /> Retry Live AI
            </button>
          </div>
        )}

        <div className="flex flex-wrap items-center gap-3 text-sm text-[#40577F]">
          <a className="underline" href="/#preview">Explore the instant sample</a>
          {!aiStatus && <span>The cloud service may take a minute or two to start.</span>}
          {datasetId && <button className="rounded-lg border px-3 py-2 text-[#172554]" disabled={loading} onClick={async () => {
            setLoading(true);
            setStatusLabel("Calculating from sales records…");
            setErrorBanner("");
            try {
              const {kpis, row_count} = await apiFetch(`/api/analytics/${datasetId}/overview`);
              const amount = (n:number|null) => n == null ? "Not mapped" : n.toLocaleString("en-US",{maximumFractionDigits:2});
              const content = [`**Dataset snapshot · ${row_count} rows**`, `Revenue: ${amount(kpis.total_revenue)}`, `Profit: ${amount(kpis.total_profit)}`, `Orders: ${amount(kpis.total_orders)}`, `Customers: ${amount(kpis.total_customers)}`, "Calculated directly from the active dataset. No AI request was used."].join("\n");
              setMessages(prev => [...prev,{role:"assistant",content}]);
            } catch {
              setErrorBanner("Could not load the active dataset. Check your workspace or open the instant sample.");
            } finally { setLoading(false); }
          }}>Calculate store totals without AI</button>}
        </div>
        {errorBanner && (
          <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-sm text-rose-700 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{errorBanner}</span>
            </div>
            <div className="flex items-center gap-2">
              {lastFailedQuestion && (
                <button
                  onClick={() => sendQuestion(lastFailedQuestion)}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-white border border-rose-200 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                >
                  <RotateCcw className="w-3 h-3" /> Retry
                </button>
              )}
              {!demoMode && (
                <button
                  onClick={() => {
                    setDemoMode(true);
                    setErrorBanner("");
                    if (lastFailedQuestion) {
                      sendQuestion(lastFailedQuestion, true);
                    }
                  }}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-amber-50 border border-amber-300 text-xs font-semibold text-amber-900 hover:bg-amber-100"
                >
                  <WifiOff className="w-3 h-3" /> Use Offline Demo Mode
                </button>
              )}
            </div>
          </div>
        )}

        <div className="card-surface p-6 min-h-[480px] flex flex-col justify-between space-y-4">
          <div className="space-y-4 overflow-y-auto max-h-[520px] pr-1">
            {messages.length === 0 ? (
              <div className="text-center py-8 space-y-5">
                <Bot className="w-10 h-10 text-[#168C83] mx-auto" />
                <p className="text-sm text-slate-600 max-w-md mx-auto">
                  {datasetId ? "Ask about this dataset or choose a calculation below." : "Upload sales data to ask about your store, or try the interactive sample."}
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
                  className={`p-4 rounded-xl text-sm ${
                    m.role === "user"
                      ? "bg-[#172554] text-white ml-auto max-w-[82%] whitespace-pre-wrap"
                      : "bg-[#F7F8FC] border border-slate-200 text-slate-800 mr-auto max-w-[92%]"
                  }`}
                >
                  {m.role === "user" ? m.content : <FormattedMessage content={m.content} />}
                  {m.mode && (
                    <div className="mt-2.5 pt-2 border-t border-slate-200/70 flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
                      <span>
                        Provider: {m.provider ? `${m.provider}${m.model ? ` (${m.model})` : ""}` : m.mode}
                      </span>
                      {m.demoMode && (
                        <span className="px-1.5 py-0.5 rounded bg-amber-100 text-amber-900 font-semibold">
                          OFFLINE DEMO MODE
                        </span>
                      )}
                      {m.fallbackUsed && (
                        <span className="px-1.5 py-0.5 rounded bg-amber-50 text-amber-700 font-medium">
                          Fallback Active
                        </span>
                      )}
                      {m.usedDataset && (
                        <span className="px-1.5 py-0.5 rounded bg-teal-50 text-[#168C83] font-medium">
                          Dataset Context Used
                        </span>
                      )}
                      {m.timings?.total_ms != null && (
                        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
                          <Clock className="w-2.5 h-2.5" />
                          {m.timings.ttft_ms != null
                            ? `TTFT ${(m.timings.ttft_ms / 1000).toFixed(2)}s · `
                            : ""}
                          Total {(m.timings.total_ms / 1000).toFixed(2)}s
                        </span>
                      )}
                      {(m.mode === "provider_unavailable" || m.mode === "no_provider_configured") && !demoMode && (
                        <button
                          onClick={() => setDemoMode(true)}
                          className="px-2 py-0.5 rounded bg-amber-50 border border-amber-300 text-amber-900 font-semibold hover:bg-amber-100"
                        >
                          Switch to Offline Demo Mode
                        </button>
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
            {loading && (
              <div className="flex items-center gap-2 text-xs text-slate-500">
                <span className="w-2 h-2 rounded-full bg-[#168C83] animate-pulse" />
                <span>{statusLabel}</span>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendQuestion(input);
            }}
            className="flex items-end gap-2 pt-2 border-t border-slate-200"
          >
            <textarea
              rows={2}
              maxLength={4000}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  sendQuestion(input);
                }
              }}
              placeholder="Ask anything (Enter to send, Shift+Enter for new line)..."
              className="flex-1 border border-slate-300 rounded-lg px-3 py-2 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-[#168C83]"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="px-4 py-2.5 rounded-lg bg-[#168C83] text-white text-sm font-semibold hover:bg-[#12736b] disabled:opacity-50 inline-flex items-center gap-1.5 shrink-0"
            >
              <Send className="w-4 h-4" /> Ask
            </button>
          </form>
        </div>
      </div>
    </AppShell>
  );
}
