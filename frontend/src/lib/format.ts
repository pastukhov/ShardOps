import { Language } from "./i18n";

export function formatDateTime(value: string | null, language: Language, emptyLabel: string) {
  if (!value) {
    return emptyLabel;
  }
  const formatter = new Intl.DateTimeFormat(language === "ru" ? "ru-RU" : "en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
  });
  return formatter.format(new Date(value));
}

export function formatRelativePercent(value: number) {
  return `${Math.round(value)}%`;
}

export function titleCase(value: string) {
  return value.replace(/_/g, " ").replace(/\b\w/g, (match: string) => match.toUpperCase());
}
