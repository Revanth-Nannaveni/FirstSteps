import { Fragment, useState } from "react";
import { Link } from "react-router-dom";

import { api, type Garment, type SimilarProduct, type Style } from "../api";
import { fmtFc, fmtInr } from "../format";
import { useLoad } from "../hooks";

interface Props {
  style: Style;
  onUse: (match: SimilarProduct) => void;
  onNew: () => void;
  preparing?: boolean;
}

/** A criterion's field name as a label: "fabric_construction" -> "Fabric construction". */
export const criterionLabel = (key: string) =>
  key === "gsm" ? "GSM" : (key[0].toUpperCase() + key.slice(1).replace(/_/g, " ")).replace(/^Aop\b/, "AOP");

const show = (v: unknown) => (Array.isArray(v) ? v.join(", ") || "–" : v == null || v === "" ? "–" : String(v));

/**
 * "Look for similar product": the closest costed products by the matching criteria. One that reaches the minimum
 * match is offered as the base, with its details beside this product's and its existing cost; otherwise the
 * flow continues as a new product.
 */
export default function SimilarProducts({ style, onUse, onNew, preparing }: Props) {
  const found = useLoad(() => api.similar(style.id), [style.id, JSON.stringify(style.product_data)]);
  const settings = useLoad(api.matchingSettings, []);
  const [open, setOpen] = useState<number | null>(null);
  const similar = found.data?.filter((m) => m.similar) ?? [];
  const minimum = settings.data ? Math.round(settings.data.min_score * 100) : null;

  return (
    <section className="card">
      <div className="row">
        <h2 style={{ margin: 0 }}>Similar existing products</h2>
        <span className="spacer" />
        <button className={found.data && !similar.length ? "primary" : ""} disabled={preparing} onClick={onNew}>
          {preparing ? "Preparing…" : "Continue as a new product"}
        </button>
      </div>
      {settings.data && (
        <p className="muted small">
          Matched on {settings.data.pack_type ? "pack type and, per garment, " : "per garment "}
          {settings.data.criteria.map(criterionLabel).join(", ").toLowerCase()} (GSM ±{settings.data.gsm_tolerance}).
          Similar when at least {minimum}% match. <Link to="/masters/matching">Change the matching criteria</Link>
        </p>
      )}
      {found.error && <div className="error">{found.error}</div>}
      {found.data && (similar.length ? (
        <div className="notice">
          <strong>Similar product found.</strong> Use one as the base: its costing is brought up to today's master prices,
          and the costing sheet shows its cost beside the new one.
        </div>
      ) : (
        <div className="notice">
          <strong>No similar product found</strong>
          {found.data.length ? ` (the closest matches ${Math.round(found.data[0].score * 100)}%, below the ${minimum}% minimum)` : " (no costed product with product data yet)"}.
          Continue as a new product: the costing sheet is prepared from the product data and priced from the masters.
        </div>
      ))}
      {!!found.data?.length && (
        <table>
          <thead>
            <tr><th>Product</th><th className="num">Match</th><th>Differences</th><th className="num">Production cost (INR)</th><th className="num">Landed</th><th /></tr>
          </thead>
          <tbody>
            {found.data.map((m) => (
              <Fragment key={m.style.id}>
                <tr className={m.similar ? "" : "muted"}>
                  <td>
                    <Link to={`/styles/${m.style.id}`}><strong>{m.style.fsb_ref}</strong></Link>
                    <div className="small muted">{m.style.customer.name} · {m.style.pack_description}</div>
                  </td>
                  <td className="num">
                    <span className={`badge ${m.similar ? "approved" : m.score >= 0.5 ? "submitted" : "rejected"}`}>{Math.round(m.score * 100)}%</span>
                    {!m.similar && <div className="small muted">not similar</div>}
                  </td>
                  <td className="small">{m.differences.length ? m.differences.join("; ") : <span className="muted">none</span>}</td>
                  <td className="num">{m.production_cost == null ? "–" : fmtInr(m.production_cost)}</td>
                  <td className="num">{m.landed_fc == null ? "–" : `${m.style.customer.currency} ${fmtFc(m.landed_fc)}`}<div className="small muted">rev {m.revision}</div></td>
                  <td>
                    <div className="row" style={{ flexWrap: "nowrap" }}>
                      <button className="link" onClick={() => setOpen(open === m.style.id ? null : m.style.id)}>
                        {open === m.style.id ? "Hide details" : "Details"}
                      </button>
                      <button className={m.similar ? "primary" : ""} onClick={() => onUse(m)}>Use as base</button>
                    </div>
                  </td>
                </tr>
                {open === m.style.id && (
                  <tr><td colSpan={6}><SideBySide mine={style} theirs={m.style} criteria={settings.data?.criteria ?? []} /></td></tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

/** This product's garments beside the matched product's, criterion by criterion; differences highlighted. */
function SideBySide({ mine, theirs, criteria }: { mine: Style; theirs: Style; criteria: string[] }) {
  const a = mine.product_data, b = theirs.product_data;
  if (!a || !b) return null;
  const rows = Math.max(a.garments.length, b.garments.length);
  const key = (v: unknown) => show(v).toLowerCase().replace(/[^a-z0-9%]+/g, " ").trim();
  return (
    <div className="side-by-side">
      <table>
        <thead>
          <tr><th /><th>This product</th><th>{theirs.fsb_ref}</th></tr>
        </thead>
        <tbody>
          <tr className={key(a.pack_type) === key(b.pack_type) ? "" : "differs"}>
            <th>Pack type</th><td>{show(a.pack_type)}</td><td>{show(b.pack_type)}</td>
          </tr>
          {Array.from({ length: rows }, (_, i) => {
            const x: Partial<Garment> = a.garments[i] ?? {}, y: Partial<Garment> = b.garments[i] ?? {};
            return (
              <Fragment key={i}>
                <tr className="garment-row"><th colSpan={3}>{x.name || "–"} / {y.name || "–"}</th></tr>
                {criteria.map((c) => {
                  const k = c as keyof Garment;
                  return (
                    <tr key={c} className={key(x[k]) === key(y[k]) ? "" : "differs"}>
                      <th>{criterionLabel(c)}</th><td>{show(x[k])}</td><td>{show(y[k])}</td>
                    </tr>
                  );
                })}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
