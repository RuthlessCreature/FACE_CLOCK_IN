import { reactive } from "vue";
import translations from "./translations.json";

const STORAGE_KEY = "faceclock_locale";
const DEFAULT_LOCALE = "zh-CN";

function normalizeLocale(locale) {
  if (!locale) return DEFAULT_LOCALE;
  return Object.prototype.hasOwnProperty.call(translations, locale)
    ? locale
    : DEFAULT_LOCALE;
}

export const localeState = reactive({
  value: normalizeLocale(localStorage.getItem(STORAGE_KEY))
});

export const localeOptions = ["zh-CN", "zh-TW", "en", "ja", "ru", "es", "pt"].filter(
  (locale) => Object.prototype.hasOwnProperty.call(translations, locale)
);

export function setLocale(locale) {
  const normalized = normalizeLocale(locale);
  localeState.value = normalized;
  localStorage.setItem(STORAGE_KEY, normalized);
}

export function t(key, params = {}) {
  const localeMap = translations[localeState.value] || {};
  const fallbackMap = translations[DEFAULT_LOCALE] || {};
  let text = localeMap[key] ?? fallbackMap[key] ?? key;
  for (const [paramKey, value] of Object.entries(params)) {
    text = text.replaceAll(`{${paramKey}}`, String(value));
  }
  return text;
}
