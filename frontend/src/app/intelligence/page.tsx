"use client";

import { useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Badge, Card } from "@/components/ui";
import { apiRequest, apiStream, ApiError } from "@/lib/api-client";
import type { ConversationSummary, MessageItem } from "@/lib/types";

export default function IntelligencePage() {
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MessageItem[]>([]);
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function ensureConversation(): Promise<string> {
    if (conversationId) return conversationId;
    const convo = await apiRequest<ConversationSummary>("/conversations", { method: "POST" });
    setConversationId(convo.id);
    return convo.id;
  }

  async function handleSend() {
    if (!input.trim() || isStreaming) return;
    setError(null);
    const text = input;
    setInput("");
    setMessages((prev) => [
      ...prev,
      { id: `local-${Date.now()}`, role: "user", content: text, tool_calls: null, citations: null, created_at: "" },
    ]);
    setIsStreaming(true);

    try {
      const id = await ensureConversation();
      let assistantText = "";
      const assistantId = `assistant-${Date.now()}`;
      setMessages((prev) => [
        ...prev,
        { id: assistantId, role: "assistant", content: "", tool_calls: null, citations: null, created_at: "" },
      ]);

      await apiStream(`/conversations/${id}/messages`, { content: text }, (chunk) => {
        assistantText += chunk;
        setMessages((prev) =>
          prev.map((m) => (m.id === assistantId ? { ...m, content: assistantText } : m))
        );
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The assistant could not respond. Check ANTHROPIC_API_KEY is configured on the server.");
    } finally {
      setIsStreaming(false);
    }
  }

  return (
    <AppShell title="AEGIS Intelligence">
      <div className="mx-auto flex h-[calc(100vh-140px)] max-w-3xl flex-col">
        <div className="mb-3 flex items-center justify-between">
          <Badge>Claude-powered — grounded in real company data via server-side tools</Badge>
        </div>
        <div className="flex-1 space-y-4 overflow-y-auto aegis-scrollbar rounded-lg border border-surface-border bg-surface-card p-4">
          {messages.length === 0 && (
            <div className="text-sm text-ink-muted">
              Ask about revenue, budget variance, open risks, or search corporate documents. Every answer is
              grounded in tool calls against real records — see the tool registry in API_SPECIFICATION.md.
            </div>
          )}
          {messages.map((m) => (
            <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[80%] rounded-lg px-3 py-2 text-sm ${
                  m.role === "user" ? "bg-accent-blue text-white" : "bg-surface-raised text-ink-primary"
                }`}
              >
                {m.content || (isStreaming && m.role === "assistant" ? "…" : "")}
              </div>
            </div>
          ))}
          <div ref={bottomRef} />
        </div>
        {error && <Card className="mt-3 border-state-danger/40 text-sm text-state-danger">{error}</Card>}
        <div className="mt-3 flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Ask AEGIS Intelligence…"
            className="flex-1 rounded-md border border-surface-border bg-surface-raised px-3 py-2 text-sm text-ink-primary outline-none focus:border-accent-blue"
          />
          <button
            onClick={handleSend}
            disabled={isStreaming}
            className="rounded-md bg-accent-blue px-4 py-2 text-sm font-medium text-white disabled:opacity-60"
          >
            {isStreaming ? "Thinking…" : "Send"}
          </button>
        </div>
      </div>
    </AppShell>
  );
}
