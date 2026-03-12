import { PropsWithChildren } from "react";

interface StatePanelProps extends PropsWithChildren {
  title: string;
  description?: string;
}

export function StatePanel({ title, description, children }: StatePanelProps) {
  return (
    <section className="state-panel">
      <div className="state-panel-copy">
        <h2>{title}</h2>
        {description ? <p>{description}</p> : null}
      </div>
      <div>{children}</div>
    </section>
  );
}
