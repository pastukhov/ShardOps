const dateTimeFormatter = new Intl.DateTimeFormat("en-GB", {
  dateStyle: "medium",
  timeStyle: "short",
});

export function formatDateTime(value: string | null) {
  if (!value) {
    return "No signal";
  }
  return dateTimeFormatter.format(new Date(value));
}

export function formatRelativePercent(value: number) {
  return `${Math.round(value)}%`;
}

export function titleCase(value: string) {
  return value.replace(/_/g, " ").replace(/\b\w/g, (match: string) => match.toUpperCase());
}
