import { useEffect, useMemo, useState } from "react";
import { NavLink, Navigate, Route, Routes } from "react-router-dom";

import { api, session, type User } from "./api";
import BlocksPage from "./pages/BlocksPage";
import ComparePage from "./pages/ComparePage";
import CustomersPage from "./pages/CustomersPage";
import {
  CpmPage, CurrencyRatesPage, FabricProcessesPage, ShadeRatesPage, TrimsPage, YarnPricesPage,
} from "./pages/MastersPage";
import MatchingPage from "./pages/MatchingPage";
import PrintPage from "./pages/PrintPage";
import SignInPage from "./pages/SignInPage";
import StylePage from "./pages/StylePage";
import StylesPage from "./pages/StylesPage";
import TemplatesPage from "./pages/TemplatesPage";
import UsersPage from "./pages/UsersPage";
import { ROLE_LABEL, UserContext } from "./user";

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [checking, setChecking] = useState(true);

  // Carry on with a session that is still valid, and drop back to sign-in if the backend stops recognising the user.
  useEffect(() => {
    session.onSignedOut(() => setUser(null));
    api.me().then(setUser).catch(() => setUser(null)).finally(() => setChecking(false));
  }, []);

  const context = useMemo(() => user && {
    user,
    signOut: () => { api.logout().catch(() => { /* it also ends by itself */ }); setUser(null); },
  }, [user]);

  if (checking) return <div className="empty">Loading…</div>;
  if (!context) return <SignInPage onSignedIn={setUser} />;

  return (
    <UserContext.Provider value={context}>
      <div className="app">
        {/* <aside className="sidebar"> */}
        <aside className="sidebar fixed left-0 top-0 h-screen w-[250px] overflow-hidden z-50">
          <div className="brand">First Steps<small>Pre-costing</small></div>
          <nav className="nav-group">
            <div className="nav-label">Costing</div>
            <NavLink to="/styles">Inquiries</NavLink>
            <NavLink to="/compare">Compare</NavLink>
          </nav>
          <nav className="nav-group">
            <div className="nav-label">Master data</div>
            <NavLink to="/masters/matching">Matching criteria</NavLink>
            <NavLink to="/masters/blocks">Block master</NavLink>
            <NavLink to="/masters/customers">Customers &amp; terms</NavLink>
            <NavLink to="/masters/yarn">Yarn prices</NavLink>
            <NavLink to="/masters/processes">Fabric processes</NavLink>
            <NavLink to="/masters/templates">Process templates</NavLink>
            <NavLink to="/masters/trims">Trims</NavLink>
            <NavLink to="/masters/cpm">Cost per minute</NavLink>
            <NavLink to="/masters/shades">Shade rates</NavLink>
            <NavLink to="/masters/currencies">Currency rates</NavLink>
          </nav>
          {context.user.role === "admin" && (
            <nav className="nav-group">
              <div className="nav-label">Admin</div>
              <NavLink to="/admin/users">Users &amp; access</NavLink>
            </nav>
          )}
          <div className="user-card">
            <strong>{context.user.name}</strong>
            <span className="small">{ROLE_LABEL[context.user.role]} · {context.user.email ?? context.user.username}</span>
            <button className="link" onClick={context.signOut}>Sign out</button>
          </div>
        </aside>
        {/* <main className="main"> */}
        <main className="main ml-[250px] h-screen overflow-y-auto">
          <Routes>
            <Route path="/" element={<Navigate to="/styles" replace />} />
            <Route path="/styles" element={<StylesPage />} />
            <Route path="/styles/:id" element={<StylePage />} />
            <Route path="/styles/:id/print/:revision" element={<PrintPage />} />
            <Route path="/compare" element={<ComparePage />} />
            <Route path="/masters/blocks" element={<BlocksPage />} />
            <Route path="/masters/shades" element={<ShadeRatesPage />} />
            <Route path="/masters/currencies" element={<CurrencyRatesPage />} />
            <Route path="/masters/customers" element={<CustomersPage />} />
            <Route path="/masters/yarn" element={<YarnPricesPage />} />
            <Route path="/masters/processes" element={<FabricProcessesPage />} />
            <Route path="/masters/templates" element={<TemplatesPage />} />
            <Route path="/masters/trims" element={<TrimsPage />} />
            <Route path="/masters/cpm" element={<CpmPage />} />
            <Route path="/masters/matching" element={<MatchingPage />} />
            {context.user.role === "admin" && <Route path="/admin/users" element={<UsersPage />} />}
            <Route path="*" element={<Navigate to="/styles" replace />} />
          </Routes>
        </main>
      </div>
    </UserContext.Provider>
  );
}
