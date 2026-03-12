interface StatusPillProps {
  value: string;
}

export function StatusPill({ value }: StatusPillProps) {
  return <span className={`status-pill status-${value}`}>{value.replace(/_/g, " ")}</span>;
}
