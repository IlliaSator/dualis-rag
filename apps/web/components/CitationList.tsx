"use client";

import { useTranslations } from "next-intl";
import type { Citation } from "./types";

export function CitationList({ citations }: { citations: Citation[] }) {
  const t = useTranslations();
  if (!citations.length) return null;
  return (
    <section aria-label={t("citations")} className="mt-3">
      <h2 className="text-sm font-semibold">{t("citations")}</h2>
      <ol className="mt-1 list-decimal pl-5 text-sm">
        {citations.map((c) => (
          <li key={c.citation_id} className="mb-2">
            <a className="underline" href={c.source_uri}>
              {c.doc_id} · {c.section_path.join(" / ")}
            </a>
            <blockquote className="border-l-2 pl-2 text-neutral-600">{c.quote}</blockquote>
          </li>
        ))}
      </ol>
    </section>
  );
}