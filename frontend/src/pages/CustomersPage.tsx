import { useState } from "react";

import { api, type Customer, type Terms } from "../api";
import NumInput from "../components/NumInput";
import { fmtDate } from "../format";
import { useLoad } from "../hooks";
import { useUser } from "../user";

const PCT_FIELDS: [keyof Terms, string][] = [
  ["overhead_pct", "Overheads"], ["profit_pct", "Profit"], ["freight_pct", "Freight"], ["commission_pct", "Commission"],
  ["trade_discount_pct", "Trade disc."], ["retro_discount_pct", "Retro disc."], ["admin_pct", "Admin"],
  ["handling_india_pct", "Handling IN"], ["overseas_handling_pct", "Overseas hdl."],
];

export default function CustomersPage() {
  const customers = useLoad(api.customers, []);
  const isAdmin = useUser().user.role === "admin";
  const [selected, setSelected] = useState<Customer | null>(null);
  const [newCustomer, setNewCustomer] = useState<Omit<Customer, "id"> | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function addCustomer(e: React.FormEvent) {
    e.preventDefault();
    try {
      const c = await api.createCustomer(newCustomer!);
      setNewCustomer(null);
      await customers.reload();
      setSelected(c);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Customers &amp; commercial terms</h1>
          <div className="sub">Overheads, profit, freight, commissions and discounts per customer, versioned.</div>
        </div>
        {!newCustomer && isAdmin && <button className="primary" onClick={() => setNewCustomer({ code: "", name: "", currency: "USD" })}>Add customer</button>}
      </div>

      {newCustomer && (
        <form className="card" onSubmit={addCustomer}>
          {error && <div className="error">{error}</div>}
          <div className="form-grid">
            <label className="field">Code<input required value={newCustomer.code} onChange={(e) => setNewCustomer({ ...newCustomer, code: e.target.value })} /></label>
            <label className="field">Name<input required value={newCustomer.name} onChange={(e) => setNewCustomer({ ...newCustomer, name: e.target.value })} /></label>
            <label className="field">Currency<input value={newCustomer.currency} onChange={(e) => setNewCustomer({ ...newCustomer, currency: e.target.value })} /></label>
          </div>
          <div className="row" style={{ marginTop: 12 }}>
            <button className="primary">Save</button>
            <button type="button" onClick={() => setNewCustomer(null)}>Cancel</button>
          </div>
        </form>
      )}

      <div className="card flush">
        <table>
          <thead><tr><th>Code</th><th>Customer</th><th>Currency</th></tr></thead>
          <tbody>
            {customers.data?.map((c) => (
              <tr key={c.id} className="clickable" onClick={() => setSelected(c)}
                  style={selected?.id === c.id ? { background: "var(--accent-soft)" } : undefined}>
                <td><strong>{c.code}</strong></td><td>{c.name}</td><td>{c.currency}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selected && <TermsPanel key={selected.id} customer={selected} />}
    </>
  );
}

function TermsPanel({ customer }: { customer: Customer }) {
  const terms = useLoad(() => api.terms(customer.id), [customer.id]);
  const isAdmin = useUser().user.role === "admin";
  const [form, setForm] = useState<Terms | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    try {
      await api.addTerms(customer.id, form!);
      setForm(null);
      terms.reload();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  const latest = terms.data?.[0];
  const blank: Terms = {
    basis: "markup", fx_rate: 88, overhead_pct: 0, profit_pct: 0, freight_pct: 0, commission_pct: 0,
    trade_discount_pct: 0, retro_discount_pct: 0, admin_pct: 0, handling_india_pct: 0, overseas_handling_pct: 0,
  };

  return (
    <div className="card">
      <div className="row">
        <h2>{customer.name} – commercial terms</h2>
        <span className="spacer" />
        {!form && isAdmin && <button className="primary" onClick={() => setForm(latest ? { ...latest, note: "" } : blank)}>New terms version</button>}
      </div>

      {form && (
        <form onSubmit={save} style={{ marginBottom: 16 }}>
          {error && <div className="error">{error}</div>}
          <div className="form-grid">
            <label className="field">Basis
              <select value={form.basis} onChange={(e) => setForm({ ...form, basis: e.target.value as Terms["basis"] })}>
                <option value="markup">Markup on cost</option>
                <option value="margin">Margin on price</option>
              </select>
            </label>
            <label className="field">FX (INR per {customer.currency})<NumInput value={form.fx_rate} onChange={(v) => setForm({ ...form, fx_rate: v })} /></label>
            {PCT_FIELDS.map(([k, label]) => (
              <label key={k} className="field">{label} %<NumInput value={form[k] as number} onChange={(v) => setForm({ ...form, [k]: v })} /></label>
            ))}
          </div>
          <label className="field" style={{ marginTop: 12 }}>Note<input value={form.note ?? ""} onChange={(e) => setForm({ ...form, note: e.target.value })} /></label>
          <div className="row" style={{ marginTop: 12 }}>
            <button className="primary">Save as new version</button>
            <button type="button" onClick={() => setForm(null)}>Cancel</button>
          </div>
        </form>
      )}

      {terms.data?.length === 0 && <div className="empty">No terms yet.</div>}
      {!!terms.data?.length && (
        <div style={{ overflowX: "auto" }}>
          <table>
            <thead>
              <tr>
                <th>Version</th><th>Effective</th><th>Basis</th><th className="num">FX</th>
                {PCT_FIELDS.map(([k, label]) => <th key={k} className="num">{label} %</th>)}
                <th>Note</th>
              </tr>
            </thead>
            <tbody>
              {terms.data.map((t, i) => (
                <tr key={t.id} className={i > 0 ? "zero" : ""}>
                  <td><strong>v{t.version}</strong>{i === 0 && <span className="badge approved" style={{ marginLeft: 6 }}>current</span>}</td>
                  <td>{fmtDate(t.effective_from)}</td>
                  <td><span className={`badge ${t.basis === "margin" ? "margin" : ""}`}>{t.basis}</span></td>
                  <td className="num">{t.fx_rate}</td>
                  {PCT_FIELDS.map(([k]) => <td key={k} className="num">{(t[k] as number) || ""}</td>)}
                  <td className="muted small">{t.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
