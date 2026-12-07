"use client";

import { useEffect, useState } from "react";
import { Bot, Send } from "lucide-react";
import AppShell from "@/components/AppShell";
import EmptyState from "@/components/EmptyState";
import { apiFetch } from "@/lib/api";

const SUGGESTED_QUESTIONS = [
  "Which category generates the highest revenue?",
  "Which region has the highest profit?",
  "What are the top-performing products?",
  "Which customers are at risk?",
];

export default function AIAssistantPage() {
  const [datasetId, setDatasetId] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const id = localStorage.getItem("rac_active_dataset") || "";
    setDatasetId(id);
    const handler = (e: any) => {
      setDatasetId(e.detail);
      setMessages([]);
      setConversationId(null);
    };
    window.addEventListener("rac-dataset-changed", handler);
    return () => window.removeEventListener("rac-dataset-changed", handler);
  }, []);

  const sendQuestion = async (q: string) => {
    if (!q.trim() || !datasetId || loading) return;
    setMessages((prev) => [...prev, { role: "user", content: q }]);
    setInput("");
    setLoading(true);
    try {
      const res = await apiFetch("/api/assistant/chat", {
        method: "POST",
        body: JSON.stringify({
          dataset_id: datasetId,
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
          followUps: res.follow_up_questions,
        },
      ]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `Error: ${err.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell>
      {!datasetId ? (
        <EmptyState />
      ) : (
        <div className="max-w-4xl mx-auto space-y-5">
          <div>
            <h1 className="text-2xl font-bold text-[#172554]">AI Analytics Assistant</h1>
            <p className="text-sm text-[#40577F]">
              Answers are grounded in verified backend statistics (works with or without an LLM API key).
            </p>
          </div>

          <div className="card-surface p-6 min-h-[420px] flex flex-col justify-between space-y-4">
            <div className="space-y-4 overflow-y-auto max-h-[460px] pr-1">
              {messages.length === 0 ? (
                <div className="text-center py-10 space-y-4">
                  <Bot className="w-10 h-10 text-[#168C83] mx-auto" />
                  <p className="text-sm text-slate-600">
                    Ask a question about your active dataset, or pick a prompt below:
                  </p>
                  <div className="flex flex-wrap justify-center gap-2">
                    {SUGGESTED_QUESTIONS.map((q) => (
                      <button
                        key={q}
                        onClick={() => sendQuestion(q)}
                        className="px-3 py-1.5 rounded-full bg-[#E9EEF6] text-[#172554] text-xs font-medium hover:bg-slate-200"
                      >
                        {q}
                      </button>
                    ))}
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
                      <div className="mt-2 text-[11px] text-slate-400">
                        Engine: {m.mode}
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
              {loading && <div className="text-xs text-slate-500">Analyzing verified dataset metrics...</div>}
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
                placeholder="Ask about revenue, profit, regions, products, or at-risk customers..."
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
      )}
    </AppShell>
  );
}
