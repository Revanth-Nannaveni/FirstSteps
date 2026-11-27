import { Fragment, useState } from "react";

import { api, type CpmRate, type CurrencyRate, type FabricProcess, type ShadeRate, type Trim, type Versioned, type YarnPrice } from "../api";
import NumInput from "../components/NumInput";
import { fmtDate } from "../format";
import { useLoad } from "../hooks";
import { useUser } from "../user";

interface Field<T> {
  key: keyof T & string;
  label: string;
  kind?: "text" | "number" | "select";
  options?: string[];
  /** Part of the identity: a new row with the same key values becomes a new version. */
  isKey?: boolean;
}

interface Props<T extends Versioned> {
  title: string;
  description: string;
  path: string;
  fields: Field<T>[];
  blank: Partial<T>;
}

/** Append-only price master: list latest versions, add a price (new version), view history. */
function VersionedMaster<T extends Versioned>({ title, description, path, fields, blank }: Props<T>) {
  const rows = useLoad(() => api.masterList<T>(path), [path]);
  const [form, setForm] = useState<Partial<T> | null>(null);
  const [history, setHistory] = useState<{ id: number; rows: T[] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState("");
  const isAdmin = useUser().user.role === "admin";

  const editing = form && fields.some((f) => f.isKey && rows.data?.some((r) => fields.filter((k) => k.isKey).every((k) => r[k.key] === form[k.key])));

  async function save(e: React.FormEvent) {
    e.preventDefault();
    try {
      await api.masterCreate<T>(path, form);
      setForm(null);
      setError(null);
      setHistory(null);
      rows.reload();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function showHistory(id: number) {
    setHistory(history?.id === id ? null : { id, rows: await api.masterHistory<T>(path, id) });
  }

  const visible = rows.data?.filter((r) =>
    !filter || fields.some((f) => String(r[f.key]).toLowerCase().includes(filter.toLowerCase())));

  return (
    <>
      <div className="page-head">
        <div><h1>{title}</h1><div className="sub">{description}</div></div>
        {!form && isAdmin && <button className="primary" onClick={() => setForm({ ...blank })}>Add</button>}
      </div>

      {form && (
        <form className="card" onSubmit={save}>
          <h2>{editing ? "New price version" : "Add"}</h2>
          {error && <div className="error">{error}</div>}
          <div className="form-grid">
            {fields.map((f) => (
              <label key={f.key} className="field">{f.label}
                {f.kind === "number" ? (
                  <NumInput value={form[f.key] as number} onChange={(v) => setForm({ ...form, [f.key]: v })} />
                ) : f.kind === "select" ? (
                  <select value={String(form[f.key] ?? "")} onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}>
                    {f.options!.map((o) => <option key={o}>{o}</option>)}
                  </select>
                ) : (
                  <input value={String(form[f.key] ?? "")} required={f.isKey}
                         onChange={(e) => setForm({ ...form, [f.key]: e.target.value })} />
                )}
              </label>
            ))}
            <label className="field">Effective from
              <input type="date" value={String(form.effective_from ?? "")} onChange={(e) => setForm({ ...form, effective_from: e.target.value || undefined })} />
            </label>
          </div>
          <label className="field" style={{ marginTop: 12 }}>Note
            <input value={form.note ?? ""} onChange={(e) => setForm({ ...form, note: e.target.value })} placeholder="Reason for change, source…" />
          </label>
          <div className="row" style={{ marginTop: 14 }}>
            <button className="primary" type="submit">Save</button>
            <button type="button" onClick={() => setForm(null)}>Cancel</button>
            {editing && <span className="muted small">An entry with this key exists; saving adds a new version and keeps the old one.</span>}
          </div>
        </form>
      )}

      <div className="card flush">
        <div className="row" style={{ padding: 10 }}>
          <input placeholder="Filter…" value={filter} onChange={(e) => setFilter(e.target.value)} style={{ width: 240 }} />
        </div>
        {rows.error && <div className="error">{rows.error}</div>}
        {visible?.length === 0 && <div className="empty">Nothing here yet.</div>}
        {!!visible?.length && (
          <table>
            <thead>
              <tr>
                {fields.map((f) => <th key={f.key} className={f.kind === "number" ? "num" : ""}>{f.label}</th>)}
                <th className="num">Version</th><th>Effective</th><th>Note</th><th />
              </tr>
            </thead>
            <tbody>
              {visible.map((r) => (
                <Fragment key={r.id}>
                  <tr>
                    {fields.map((f) => <td key={f.key} className={f.kind === "number" ? "num" : ""}>{String(r[f.key])}</td>)}
                    <td className="num">v{r.version}</td>
                    <td>{fmtDate(r.effective_from)}</td>
                    <td className="muted small">{r.note}</td>
                    <td className="row" style={{ flexWrap: "nowrap" }}>
                      {isAdmin && <button className="link" onClick={() => setForm({ ...r, effective_from: undefined, note: "" } as Partial<T>)}>New price</button>}
                      {r.version > 1 && <button className="link" onClick={() => showHistory(r.id)}>History</button>}
                    </td>
                  </tr>
                  {history?.id === r.id && history.rows.map((h) => (
                    <tr key={`h${h.id}`} className="zero">
                      {fields.map((f) => <td key={f.key} className={`muted ${f.kind === "number" ? "num" : ""}`}>{String(h[f.key])}</td>)}
                      <td className="num muted">v{h.version}</td>
                      <td className="muted">{fmtDate(h.effective_from)}</td>
                      <td className="muted small">{h.note}</td>
                      <td />
                    </tr>
                  ))}
                </Fragment>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}

export const YarnPricesPage = () => (
  <VersionedMaster<YarnPrice>
    title="Yarn prices" path="/yarn-prices"
    description="Prices by yarn and season. Market revisions add a new version; each costing records the version it used."
    blank={{ code: "", description: "", season: "AW-26", price_per_kg: 0 }}
    fields={[
      { key: "code", label: "Yarn code", isKey: true },
      { key: "description", label: "Description" },
      { key: "season", label: "Season", isKey: true },
      { key: "price_per_kg", label: "Price / kg (INR)", kind: "number" },
    ]}
  />
);

export const FabricProcessesPage = () => (
  <VersionedMaster<FabricProcess>
    title="Fabric processes" path="/fabric-processes"
    description="Standard processing rates. Loss % lives on the process templates; costings can override a rate per fabric."
    blank={{ code: "", short_code: "", name: "", rate_per_kg: 0 }}
    fields={[
      { key: "code", label: "Code", isKey: true },
      { key: "short_code", label: "Short" },
      { key: "name", label: "Process" },
      { key: "rate_per_kg", label: "Rate / kg (INR)", kind: "number" },
    ]}
  />
);

export const TrimsPage = () => (
  <VersionedMaster<Trim>
    title="Trims" path="/trims"
    description="Sewing and packing trims price list."
    blank={{ code: "", category: "sewing", group: "", description: "", uom: "Pcs", rate: 0, wastage_pct: 0 }}
    fields={[
      { key: "code", label: "Code", isKey: true },
      { key: "category", label: "Category", kind: "select", options: ["sewing", "packing"] },
      { key: "group", label: "Group" },
      { key: "description", label: "Description" },
      { key: "uom", label: "UOM" },
      { key: "rate", label: "Rate (INR)", kind: "number" },
      { key: "wastage_pct", label: "Wastage %", kind: "number" },
    ]}
  />
);

export const CpmPage = () => (
  <VersionedMaster<CpmRate>
    title="Cost per minute" path="/cpm-rates"
    description="Factory CPM by product category at the applicable efficiency level. CMT = SAM × CPM."
    blank={{ product_category: "", efficiency_pct: 0, cpm: 0 }}
    fields={[
      { key: "product_category", label: "Product category", isKey: true },
      { key: "efficiency_pct", label: "Efficiency %", kind: "number" },
      { key: "cpm", label: "CPM (INR/min)", kind: "number" },
    ]}
  />
);

export const ShadeRatesPage = () => (
  <VersionedMaster<ShadeRate>
    title="Shade rates" path="/shade-rates"
    description="Treatment cost per kg added to the base fabric rate: bleaching for white, dyeing by shade depth for colours."
    blank={{ code: "", treatment: "dyeing", shade: "", rate_per_kg: 0 }}
    fields={[
      { key: "code", label: "Code", isKey: true },
      { key: "treatment", label: "Treatment", kind: "select", options: ["bleaching", "dyeing"] },
      { key: "shade", label: "Shade" },
      { key: "rate_per_kg", label: "Rate / kg (INR)", kind: "number" },
    ]}
  />
);

export const CurrencyRatesPage = () => (
  <VersionedMaster<CurrencyRate>
    title="Currency rates" path="/currency-rates"
    description="INR value of each currency per season, used to show and export cost sheets in other currencies."
    blank={{ code: "", season: "AW-26", inr_per_unit: 0 }}
    fields={[
      { key: "code", label: "Currency", isKey: true },
      { key: "season", label: "Season", isKey: true },
      { key: "inr_per_unit", label: "INR per unit", kind: "number" },
    ]}
  />
);
