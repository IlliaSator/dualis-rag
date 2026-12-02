import { cookies } from "next/headers";
import { getRequestConfig } from "next-intl/server";

export default getRequestConfig(async () => {
  const store = await cookies();
  const locale = store.get("dualis_locale")?.value === "ru" ? "ru" : "en";
  const messages = (await import(`./locales/${locale}.json`)).default;
  return { locale, messages };
});