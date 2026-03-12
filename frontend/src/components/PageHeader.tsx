import { PropsWithChildren, ReactNode } from "react";

interface PageHeaderProps extends PropsWithChildren {
  eyebrow: string;
  title: string;
  description: string;
  actions?: ReactNode;
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
  children,
}: PageHeaderProps) {
  return (
    <section className="hero-card">
      <div className="hero-copy">
        <p className="eyebrow">{eyebrow}</p>
        <h2>{title}</h2>
        <p className="hero-description">{description}</p>
        {children}
      </div>
      {actions ? <div className="hero-actions">{actions}</div> : null}
    </section>
  );
}
