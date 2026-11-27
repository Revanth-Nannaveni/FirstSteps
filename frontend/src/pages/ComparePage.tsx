import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { api } from "../api";
import { fmtFc, fmtInr } from "../format";
import { useLoad } from "../hooks";

/**
 * Latest costing of several styles side by side: similar or different products, within one customer
 * or across customers. Differences are against the first style chosen.
 */
export default function ComparePage() {
  const [params, setParams] = useSearchParams();
  const ids = useMemo(() => (params.get("ids") ?? "").split(",").map(Number).filter(Boolean), [params]);
  const styles = useLoad(() => api.styles(), []);
  const customers = useLoad(api.customers, []);
  const [customer, setCustomer] = useState(0);
  const [picked, setPicked] = useState<number[]>(ids);
  const result = useLoad(() => (ids.length >= 2 ? api.compare(ids) : Promise.resolve(null)), [ids.join(",")]);

  const toggle = (id: number) => setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id]));
  const choices = styles.data?.filter((s) => !customer || s.customer_id === customer) ?? [];
  const cols = result.data?.columns ?? [];
  const diff = (n: number, base: number) => {
    const d = n - base;
    if (Math.abs(d) < 0.005) return null;
    return <div className={`small ${d > 0 ? "delta-up" : "delta-down"}`}>{d > 0 ? "+" : ""}{fmtInr(d)}</div>;
  };

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Compare costings</h1>
          <div className="sub">
            Latest revision of each style side by side, for similar or different products within a customer or
            across customers. Differences are against the first column.
          </div>
        </div>
      </div>

      <div className="card">
        <div className="row">
          <h2 style={{ margin: 0 }}>Choose 2 to 8 styles</h2>
          <span className="spacer" />
          <select value={customer} onChange={(e) => setCustomer(Number(e.target.value))}>
            <option value={0}>All customers</option>
            {customers.data?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <button className="primary" disabled={picked.length < 2 || picked.length > 8}
                  onClick={() => setParams({ ids: picked.join(",") })}>Compare {picked.length || ""}</button>
        </div>
        <div className="pick-list">
          {choices.map((s) => (
            <label key={s.id} className="check">
              <input type="checkbox" checked={picked.includes(s.id)} onChange={() => toggle(s.id)} />
              <strong>{s.fsb_ref}</strong> <span className="muted">{s.customer.code} · {s.pack_description}</span>
            </label>
          ))}
          {styles.data && choices.length === 0 && <span className="muted">No styles.</span>}
        </div>
      </div>

      {result.error && <div className="error">{result.error}</div>}
      {cols.length > 0 && (
        <div className="card flush" style={{ overflowX: "auto" }}>
          <table className="compare">
            <thead>
              <tr>
                <th />
                {cols.map((c) => (
                  <th key={c.style.id} className="num">
                    <Link to={`/styles/${c.style.id}`}>{c.style.fsb_ref}</Link>
                    <div className="small muted" style={{ fontWeight: 400 }}>{c.style.customer.name} · {c.style.pack_description}</div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr><td className="muted">Block</td>{cols.map((c) => <td key={c.style.id} className="num">{c.style.block?.block_no ?? "–"}</td>)}</tr>
              <tr><td className="muted">Revision</td>{cols.map((c) => <td key={c.style.id} className="num">{c.revision ? `${c.revision} · ${c.status}` : "not costed"}</td>)}</tr>
              <tr><td className="muted">Fabric (kg)</td>{cols.map((c) => <td key={c.style.id} className="num">{c.fabric_kg.toFixed(3)}</td>)}</tr>
              <tr><td className="muted">SAM (min)</td>{cols.map((c) => <td key={c.style.id} className="num">{c.total_sam.toFixed(2)}</td>)}</tr>
              {result.data!.lines.map(([key, label, isTotal]) => (
                <tr key={key} className={key === "landed" ? "landed" : isTotal ? "total" : ""}>
                  <td>{label} <span className="muted small">(INR)</span></td>
                  {cols.map((c, i) => {
                    const v = c.amounts[key] ?? 0;
                    return <td key={c.style.id} className="num">{fmtInr(v)}{i > 0 && diff(v, cols[0].amounts[key] ?? 0)}</td>;
                  })}
                </tr>
              ))}
              <tr className="landed">
                <td>Landed price (customer currency)</td>
                {cols.map((c) => <td key={c.style.id} className="num">{c.landed_fc == null ? "–" : `${c.currency} ${fmtFc(c.landed_fc)}`}</td>)}
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
