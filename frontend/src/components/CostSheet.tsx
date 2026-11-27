import type { CostingResult } from "../api";
import { fmtFc, fmtInr, fmtPct } from "../format";

/** A third currency to show the sheet in, at the currency master's INR rate. */
export interface DisplayCurrency { code: string; inrPerUnit: number }

interface Props {
  result: CostingResult;
  currency: string;
  display?: DisplayCurrency | null;
  /** The existing product's costing, shown as old cost beside the proposed new cost. */
  previous?: { label: string; result: CostingResult } | null;
}

export default function CostSheet({ result, currency, display, previous }: Props) {
  const old = previous ? Object.fromEntries(previous.result.lines.map((l) => [l.key, l.amount])) : null;
  const extra = display && display.code !== "INR" && display.code !== currency ? display : null;
  return (
    <>
      <div className="headline">
        <div className="metric">
          <div className="label">FOB ({currency})</div>
          <div className="value">{fmtFc(result.fob_fc)}</div>
        </div>
        <div className="metric accent">
          <div className="label">Landed ({currency})</div>
          <div className="value">{fmtFc(result.landed_fc)}</div>
        </div>
      </div>
      {previous && (
        <div className="old-new">
          <div><span className="label">Old cost ({previous.label})</span><strong>{currency} {fmtFc(previous.result.landed_fc)}</strong></div>
          <div><span className="label">Proposed new cost</span><strong>{currency} {fmtFc(result.landed_fc)}</strong></div>
          <div className={result.landed_fc > previous.result.landed_fc ? "delta-up" : "delta-down"}>
            <span className="label">Change</span>
            <strong>{result.landed_fc >= previous.result.landed_fc ? "+" : ""}{fmtFc(result.landed_fc - previous.result.landed_fc)}</strong>
          </div>
        </div>
      )}
      <div className="row small muted" style={{ marginBottom: 8 }}>
        <span className={`badge ${result.basis === "margin" ? "margin" : ""}`}>{result.basis}</span>
        <span>FX {result.fx_rate} · SAM {result.total_sam.toFixed(2)} min</span>
        {extra && <span>· {extra.code} at {extra.inrPerUnit} INR</span>}
      </div>
      <table className="sheet">
        <thead>
          <tr>
            <th>Line</th><th className="num">%</th>{old && <th className="num">Old INR</th>}<th className="num">INR</th><th className="num">{currency}</th>
            {extra && <th className="num">{extra.code}</th>}
          </tr>
        </thead>
        <tbody>
          {result.lines.map((l) => (
            <tr key={l.key} className={l.key === "landed" ? "landed" : l.is_total ? "total" : Math.abs(l.amount) < 1e-9 ? "zero" : ""}>
              <td>{l.label}</td>
              <td className="num">{fmtPct(l.pct)}</td>
              {old && <td className="num muted">{l.key in old ? fmtInr(old[l.key]) : "–"}</td>}
              <td className="num">{fmtInr(l.amount)}</td>
              <td className="num">{fmtFc(l.amount_fc)}</td>
              {extra && <td className="num">{fmtFc(l.amount / extra.inrPerUnit)}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
