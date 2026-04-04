import { NavLink, Outlet } from "react-router-dom";

import { Language, useI18n } from "../../lib/i18n";

export function AppShell() {
  const { language, setLanguage, t } = useI18n();
  const navItems = [
    { to: "/", label: t("nav.goals"), end: true },
    { to: "/tasks", label: t("nav.tasks") },
    { to: "/agents", label: t("nav.agents") },
    { to: "/repositories", label: t("nav.repositories") },
    { to: "/approvals", label: t("nav.approvals") },
  ];

  return (
    <div className="app-shell">
      <div className="background-grid" />
      <header className="topbar">
        <div>
          <p className="eyebrow">{t("shell.eyebrow")}</p>
          <h1>{t("shell.title")}</h1>
        </div>
        <div className="stacked-actions">
          <label className="search-field">
            <span>{t("shell.language")}</span>
            <select value={language} onChange={(event) => setLanguage(event.target.value as Language)}>
              <option value="en">{t("languages.en")}</option>
              <option value="ru">{t("languages.ru")}</option>
            </select>
          </label>
          <nav className="topnav" aria-label="Primary">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  isActive ? "topnav-link topnav-link-active" : "topnav-link"
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>
      <main className="page-frame">
        <Outlet />
      </main>
    </div>
  );
}
