"use client";

import { useLocale, useTranslations } from "next-intl";
import { useRouter } from "next/navigation";
import { useTransition } from "react";

export function LanguageSwitcher() {
  const locale = useLocale();
  const t = useTranslations();
  const router = useRouter();
  const [pending, startTransition] = useTransition();

  function change(next: string) {
    document.cookie = `dualis_locale=${next};path=/;max-age=31536000`;
    startTransition(() => router.refresh());
  }

  return (
    <div role="group" aria-label={t("language")} className="flex gap-1">
      <button
        type="button"
        onClick={() => change("en")}
        aria-pressed={locale === "en"}
        disabled={pending}
        className="rounded px-2 py-1 border"
      >
        {t("en")}
      </button>
      <button
        type="button"
        onClick={() => change("ru")}
        aria-pressed={locale === "ru"}
        disabled={pending}
        className="rounded px-2 py-1 border"
      >
        {t("ru")}
      </button>
    </div>
  );
}