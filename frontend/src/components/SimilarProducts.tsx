import { Link } from "react-router-dom";

import { api, type SimilarProduct, type Style } from "../api";
import { fmtFc, fmtInr } from "../format";
import { useLoad } from "../hooks";

interface Props {
  style: Style;
  onUse: (match: SimilarProduct) => void;
  onNew: () => void;
}

/** "Similar product found?": the closest existing costed products, with their existing cost. */
export default function SimilarProducts({ style, onUse, onNew }: Props) {
  const found = useLoad(() => api.similar(style.id), [style.id, JSON.stringify(style.product_data)]);

  return (
    <section className="card">
      <div className="row">
        <h2 style={{ margin: 0 }}>Similar existing products</h2>
        <span className="spacer" />
        <button onClick={onNew}>Continue as a new product</button>
      </div>
      <p className="muted small">
        Matched on pack type and, per garment, product, fabric construction, composition, GSM (±10), classification,
        shade, embellishment, neck and opening. Pick one to start from its costing at today's prices.
      </p>
      {found.error && <div className="error">{found.error}</div>}
      {found.data?.length === 0 && <div className="empty">No costed product with product data yet. Continue as a new product.</div>}
      {!!found.data?.length && (
        <table>
          <thead>
            <tr><th>Product</th><th className="num">Match</th><th>Differences</th><th className="num">Production cost (INR)</th><th className="num">Landed</th><th /></tr>
          </thead>
          <tbody>
            {found.data.map((m) => (
              <tr key={m.style.id}>
                <td>
                  <Link to={`/styles/${m.style.id}`}><strong>{m.style.fsb_ref}</strong></Link>
                  <div className="small muted">{m.style.customer.name} · {m.style.pack_description}</div>
                </td>
                <td className="num">
                  <span className={`badge ${m.score >= 0.85 ? "approved" : m.score >= 0.5 ? "submitted" : "rejected"}`}>{Math.round(m.score * 100)}%</span>
                </td>
                <td className="small">{m.differences.length ? m.differences.join("; ") : <span className="muted">none</span>}</td>
                <td className="num">{m.production_cost == null ? "–" : fmtInr(m.production_cost)}</td>
                <td className="num">{m.landed_fc == null ? "–" : `${m.style.customer.currency} ${fmtFc(m.landed_fc)}`}<div className="small muted">rev {m.revision}</div></td>
                <td><button className="primary" onClick={() => onUse(m)}>Use as base</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
