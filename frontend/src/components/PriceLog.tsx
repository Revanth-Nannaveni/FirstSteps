import { Fragment, useState } from "react";
import { Link } from "react-router-dom";

import { api, type Costing, type CostingStatus, type CurrencyRate, type Style } from "../api";
import { fmtDate, fmtFc, fmtInr } from "../format";
import { useLoad } from "../hooks";
import { useUser } from "../user";

interface Props {
  style: Style;
  log: Costing[];
  onChanged: () => void;
  onOpen: (costing: Costing) => void;
}

/**
 * Every saved costing revision with the change in landed price against the previous one,
 * and the maker-checker steps: submit, then approve or reject, then release.
 */
export default function PriceLog({ style, log, onChanged, onOpen }: Props) {
  const { user } = useUser();
  const [rejecting, setRejecting] = useState<{ revision: number; reason: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const currencies = useLoad(() => api.masterList<CurrencyRate>("/currency-rates"), []);
  const [exportIn, setExportIn] = useState("");
  const currencyCodes = [...new Set(currencies.data?.map((c) => c.code))].filter((c) => c !== style.customer.currency && c !== "INR");

  if (log.length === 0) return <div className="card empty">No saved revisions yet. Save one from the Costing tab.</div>;

  const isChecker = user.role === "checker" || user.role === "admin";

  async function setStatus(c: Costing, status: Exclude<CostingStatus, "draft">, note = "") {
    try {
      await api.setStatus(style.id, c.revision, status, note);
      setRejecting(null);
      setError(null);
      onChanged();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function exportExcel(c: Costing) {
    try {
      await api.exportCosting(style.id, c.revision, exportIn);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  function actions(c: Costing) {
    const ownCosting = c.created_by?.id === user.id;
    return (
      <>
        <button className="link" onClick={() => onOpen(c)}>Open</button>
        <button className="link" onClick={() => exportExcel(c)}>Excel</button>
        <Link className="link-btn" to={`/styles/${style.id}/print/${c.revision}${exportIn ? `?currency=${exportIn}` : ""}`} target="_blank">PDF</Link>
        {c.status === "draft" && <button className="link" onClick={() => setStatus(c, "submitted")}>Submit</button>}
        {c.status === "submitted" && isChecker && !ownCosting && (
          <>
            <button className="link" onClick={() => setStatus(c, "approved")}>Approve</button>
            <button className="link danger" onClick={() => setRejecting({ revision: c.revision, reason: "" })}>Reject</button>
          </>
        )}
        {c.status === "submitted" && isChecker && ownCosting && <span className="muted small">Needs another checker</span>}
        {c.status === "approved" && isChecker && <button className="link" onClick={() => setStatus(c, "released")}>Release</button>}
      </>
    );
  }

  return (
    <div className="card flush">
      {error && <div className="error">{error}</div>}
      {currencyCodes.length > 0 && (
        <div className="row small muted" style={{ padding: "10px 10px 0" }}>
          Excel and PDF cost sheets also in
          <select value={exportIn} onChange={(e) => setExportIn(e.target.value)}>
            <option value="">–</option>
            {currencyCodes.map((c) => <option key={c}>{c}</option>)}
          </select>
        </div>
      )}
      <table>
        <thead>
          <tr>
            <th>Rev</th><th>Date</th><th>Status</th><th className="num">Production cost (INR)</th>
            <th className="num">FOB ({style.customer.currency})</th><th className="num">Landed ({style.customer.currency})</th>
            <th className="num">Change</th><th>Note</th><th>Made by</th><th>Checked by</th><th />
          </tr>
        </thead>
        <tbody>
          {log.map((c, i) => {
            const prev = log[i + 1];
            const delta = prev ? c.landed_fc - prev.landed_fc : null;
            const production = c.result.lines.find((l) => l.key === "production_cost")?.amount ?? 0;
            return (
              <Fragment key={c.id}>
                <tr>
                  <td><strong>{c.revision}</strong></td>
                  <td>{fmtDate(c.created_at)}</td>
                  <td><span className={`badge ${c.status}`}>{c.status}</span></td>
                  <td className="num">{fmtInr(production)}</td>
                  <td className="num">{fmtFc(c.result.fob_fc)}</td>
                  <td className="num"><strong>{fmtFc(c.landed_fc)}</strong></td>
                  <td className={`num ${delta == null || Math.abs(delta) < 0.0005 ? "muted" : delta > 0 ? "delta-up" : "delta-down"}`}>
                    {delta == null ? "–" : `${delta > 0 ? "+" : ""}${fmtFc(delta)}`}
                  </td>
                  <td>
                    {c.note}
                    {c.change_reason && <div className="small"><span className="muted">Cost changed:</span> {c.change_reason}</div>}
                  </td>
                  <td>{c.created_by?.name ?? <span className="muted">–</span>}</td>
                  <td>
                    {c.reviewed_by ? (
                      <>
                        {c.reviewed_by.name} <span className="muted small">{fmtDate(c.reviewed_at ?? undefined)}</span>
                        {c.review_note && <div className="small muted">“{c.review_note}”</div>}
                      </>
                    ) : <span className="muted">–</span>}
                  </td>
                  <td className="row" style={{ justifyContent: "flex-end", flexWrap: "nowrap" }}>{actions(c)}</td>
                </tr>
                {rejecting?.revision === c.revision && (
                  <tr>
                    <td colSpan={11}>
                      <form className="row" onSubmit={(e) => { e.preventDefault(); setStatus(c, "rejected", rejecting.reason); }}>
                        <input autoFocus required placeholder="Reason for rejecting (the maker sees this)" style={{ flex: 1 }}
                               value={rejecting.reason} onChange={(e) => setRejecting({ ...rejecting, reason: e.target.value })} />
                        <button className="primary" type="submit">Reject revision {c.revision}</button>
                        <button type="button" onClick={() => setRejecting(null)}>Cancel</button>
                      </form>
                    </td>
                  </tr>
                )}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
