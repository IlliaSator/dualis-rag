"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { CitationList } from "./CitationList";
import { ConflictBlock } from "./ConflictBlock";
import { LanguageSwitcher } from "./LanguageSwitcher";
import type { QueryResponse } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

function Message({ data }: { data: QueryResponse }) {
  const t = useTranslations();
  const conflicts = (data.trace?.conflicts as never) ?? [];
  return (
    <article className="mb-4 rounded border p-3">
      <p className="whitespace-pre-wrap">{data.answer}</p>
      {data.decision.conflict_ids.length > 0 && (
        <p className="mt-1 text-sm text-amber-700">{t("conflict")}</p>
      )}
      <ConflictBlock conflicts={Array.isArray(conflicts) ? conflicts : []} />
      <CitationList citations={data.citations} />
    </article>
  );
}

export function Chat() {
  const t = useTranslations();
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<QueryResponse[]>([]);
  const [loading, setLoading] = useState(false);

  async function send() {
    if (!input.trim()) return;
    setLoading(true);
    try {
      const resp = await fetch(`${API_BASE}/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: input }),
      });
      const data = (await resp.json()) as QueryResponse;
      setMessages((prev) => [...prev, data]);
      setInput("");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <header className="mb-6 flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold">{t("title")}</h1>
          <p className="text-neutral-600">{t("subtitle")}</p>
        </div>
        <LanguageSwitcher />
      </header>

      <div aria-live="polite">
        {messages.map((m, i) => (
          <Message key={i} data={m} />
        ))}
      </div>

      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          void send();
        }}
      >
        <input
          aria-label={t("placeholder")}
          className="flex-1 rounded border p-2"
          placeholder={t("placeholder")}
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button className="rounded bg-neutral-900 px-4 text-white" disabled={loading}>
          {loading ? t("thinking") : t("send")}
        </button>
      </form>
    </div>
  );
}