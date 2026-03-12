import { NavLink, Outlet } from "react-router-dom";

const navItems = [
  { to: "/", label: "Goals", end: true },
  { to: "/approvals", label: "Approvals" },
];

export function AppShell() {
  return (
    <div className="app-shell">
      <div className="background-grid" />
      <header className="topbar">
        <div>
          <p className="eyebrow">Operator Console</p>
          <h1>Task Agent Control Room</h1>
        </div>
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
      </header>
      <main className="page-frame">
        <Outlet />
      </main>
    </div>
  );
}
