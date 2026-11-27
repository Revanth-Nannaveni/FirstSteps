import { useParams, useSearchParams } from "react-router-dom";

import { api, type CurrencyRate } from "../api";
import { displayRate } from "../components/CostingEditor";
import CostSheet from "../components/CostSheet";
import { fmtDate, fmtInr } from "../format";
import { useLoad } from "../hooks";

/** Printable cost sheet for one revision; the browser's print dialog saves it as PDF. */
export default function PrintPage() {
  const params = useParams();
  const id = Number(params.id), revision = Number(params.revision);
  const currency = useSearchParams()[0].get("currency") ?? "";
  const style = useLoad(() => api.style(id), [id]);
  const log = useLoad(() => api.priceLog(id), [id]);
  const currencies = useLoad(() => api.masterList<CurrencyRate>("/currency-rates"), []);
  const costing = log.data?.find((c) => c.revision === revision);
  const ready = !!(style.data && costing && currencies.data);

  if (style.error || log.error) return <div className="error">{style.error ?? log.error}</div>;
  if (!ready) return <div className="empty">{log.data && !costing ? `Revision ${revision} not found.` : "Loading…"}</div>;
  const s = style.data!, c = costing!;

  return (
    <div className="print-sheet">
      <div className="row no-print" style={{ marginBottom: 16 }}>
        <button className="primary" onClick={() => window.print()}>Print / save as PDF</button>
      </div>
      <h1>{s.fsb_ref} · {s.pack_description}</h1>
      <table className="print-meta">
        <tbody>
          <tr><th>Customer</th><td>{s.customer.name}</td><th>Customer reference</th><td>{s.reference_no || "–"}</td></tr>
          <tr><th>Season / phase</th><td>{s.season} {s.phase}</td><th>Department</th><td>{s.department || "–"}</td></tr>
          <tr><th>Block</th><td>{s.block?.block_no ?? "–"}</td><th>Revision</th><td>{c.revision} ({c.status})</td></tr>
          <tr><th>Made by</th><td>{c.created_by?.name ?? "–"}</td><th>Checked by</th><td>{c.reviewed_by?.name ?? "–"}</td></tr>
          <tr><th>Date</th><td>{fmtDate(c.created_at)}</td><th>Note</th><td>{c.note || "–"}</td></tr>
        </tbody>
      </table>

      <h3>Fabric</h3>
      <table>
        <thead><tr><th>Fabric</th><th className="num">kg</th><th className="num">Rate / kg</th><th className="num">Amount (INR)</th></tr></thead>
        <tbody>
          {c.inputs.fabrics.map((f, i) => {
            const rate = c.result.fabric_rates?.[i]?.rate_per_kg ?? f.rate_per_kg;
            return <tr key={i}><td>{f.description}{f.shade_code && ` (${f.shade_code.toLowerCase()})`}</td><td className="num">{f.consumption_kg}</td><td className="num">{fmtInr(rate)}</td><td className="num">{fmtInr(f.consumption_kg * rate)}</td></tr>;
          })}
        </tbody>
      </table>
      {!!c.inputs.operations?.length && (
        <>
          <h3>Operations</h3>
          <table>
            <thead><tr><th>Operation</th><th className="num">Std minutes</th><th className="num">Cost (INR)</th></tr></thead>
            <tbody>
              {c.inputs.operations.map((op, i) => (
                <tr key={i}><td>{op.operation}</td><td className="num">{op.standard_minutes}</td><td className="num">{fmtInr(op.cost ?? op.standard_minutes * c.inputs.cpm)}</td></tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      <h3>Cost sheet</h3>
      <CostSheet result={c.result} currency={s.customer.currency} display={currency ? displayRate(currencies.data, currency, s.season) : null} />
    </div>
  );
}
