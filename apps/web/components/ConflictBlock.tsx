"use client";

import { useTranslations } from "next-intl";
import type { Conflict } from "./types";

export function ConflictBlock({ conflicts }: { conflicts: Conflict[] }) {
  const t = useTranslations();
  if (!conflicts.length) return null;
  return (
    <section aria-label={t("conflict")} className="mt-3 rounded border border-amber-300 bg-amber-50 p-3">
      <h2 className="text-sm font-semibold">{t("conflict")}</h2>
      <ul className="mt-1 text-sm">
        {conflicts.map((c) => (
          <li key={c.conflict_id}>
            {c.predicate}: {c.left_handbook} = {c.left_value} vs {c.right_handbook} = {c.right_value}
          </li>
        ))}
      </ul>
    </section>
  );
}