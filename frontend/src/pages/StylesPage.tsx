import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { api, INQUIRY_STATUSES, STYLE_FLAGS, type Block, type StyleIn } from "../api";
import BlockFinder from "../components/BlockFinder";
import { fmtDate } from "../format";
import { useLoad } from "../hooks";

const today = () => new Date().toISOString().slice(0, 10);

const EMPTY: StyleIn = {
  customer_id: 0, season: "AW-26", department: "", line: "", phase: "", pack_description: "",
  costing_enquiry: true, submission_3d: false, sample_development: false,
  inquiry_date: null, reference_no: "", inquiry_status: "draft", block_id: null,
};

/** Costing inquiries: one per style, with its FSB reference, customer reference, block and status. */
export default function StylesPage() {
  const navigate = useNavigate();
  const [status, setStatus] = useState("");
  const styles = useLoad(() => api.styles(status), [status]);
  const customers = useLoad(api.customers, []);
  const [form, setForm] = useState<StyleIn | null>(null);
  const [block, setBlock] = useState<Block | null>(null);
  const [finding, setFinding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const set = (k: keyof StyleIn, v: string) => setForm((f) => f && { ...f, [k]: k === "customer_id" ? Number(v) : v });

  async function create(e: React.FormEvent) {
    e.preventDefault();
    if (!form) return;
    try {
      const style = await api.createStyle({ ...form, block_id: block?.id ?? null });
      navigate(`/styles/${style.id}`);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Inquiries</h1>
          <div className="sub">Each costing inquiry is a style with a unique FSB reference. Open one to cost it.</div>
        </div>
        {!form && (
          <button className="primary" onClick={() => { setBlock(null); setForm({ ...EMPTY, inquiry_date: today(), customer_id: customers.data?.[0]?.id ?? 0 }); }}>
            New inquiry
          </button>
        )}
      </div>

      {form && (
        <form className="card" onSubmit={create}>
          <h2>New inquiry</h2>
          {error && <div className="error">{error}</div>}
          <div className="form-grid">
            <label className="field">Customer
              <select value={form.customer_id} onChange={(e) => set("customer_id", e.target.value)}>
                {customers.data?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </label>
            <label className="field">Inquiry date<input type="date" value={form.inquiry_date ?? ""} onChange={(e) => set("inquiry_date", e.target.value)} /></label>
            <label className="field">Customer reference<input value={form.reference_no} onChange={(e) => set("reference_no", e.target.value)} /></label>
            <label className="field">Season<input value={form.season} onChange={(e) => set("season", e.target.value)} required /></label>
            <label className="field">Department<input value={form.department} onChange={(e) => set("department", e.target.value)} /></label>
            <label className="field">Line<input value={form.line} onChange={(e) => set("line", e.target.value)} /></label>
            <label className="field">Phase<input value={form.phase} onChange={(e) => set("phase", e.target.value)} /></label>
          </div>
          <label className="field" style={{ marginTop: 12 }}>Pack description
            <input value={form.pack_description} onChange={(e) => set("pack_description", e.target.value)} required
                   placeholder="e.g. 4PCS GULLI GIFTSET STRIPE" />
          </label>
          <div className="row" style={{ marginTop: 12 }}>
            <span className="small muted">Block:</span>
            {block ? <strong>{block.block_no} · {block.description}</strong> : <span className="muted small">not chosen</span>}
            <button type="button" className="link" onClick={() => setFinding(true)}>{block ? "Change" : "Find block"}</button>
          </div>
          <fieldset className="checks" style={{ marginTop: 12 }}>
            <legend>Enquiry for</legend>
            {STYLE_FLAGS.map(([k, label]) => (
              <label key={k} className="check">
                <input type="checkbox" checked={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.checked })} />
                {label}
              </label>
            ))}
          </fieldset>
          <div className="row" style={{ marginTop: 14 }}>
            <button className="primary" type="submit">Create inquiry</button>
            <button type="button" onClick={() => setForm(null)}>Cancel</button>
          </div>
        </form>
      )}
      {finding && <BlockFinder onClose={() => setFinding(false)} onPick={(b) => { setBlock(b); setFinding(false); }} />}

      <div className="card flush">
        <div className="row" style={{ padding: 10 }}>
          <span className="small muted">Status</span>
          {["", ...INQUIRY_STATUSES].map((s) => (
            <button key={s || "all"} className={status === s ? "primary" : ""} onClick={() => setStatus(s)}>
              {s ? s[0].toUpperCase() + s.slice(1) : "All"}
            </button>
          ))}
        </div>
        {styles.error && <div className="error">{styles.error}</div>}
        {styles.data?.length === 0 && <div className="empty">No inquiries here yet.</div>}
        {!!styles.data?.length && (
          <table>
            <thead>
              <tr>
                <th>FSB ref</th><th>Inquiry date</th><th>Customer</th><th>Customer ref</th><th>Pack description</th>
                <th>Block</th><th>Season</th><th>Enquiry for</th><th>Status</th>
              </tr>
            </thead>
            <tbody>
              {styles.data.map((s) => (
                <tr key={s.id} className="clickable" onClick={() => navigate(`/styles/${s.id}`)}>
                  <td><strong>{s.fsb_ref}</strong></td>
                  <td>{fmtDate(s.inquiry_date ?? s.created_at)}</td>
                  <td>{s.customer.name}</td>
                  <td>{s.reference_no}</td>
                  <td>{s.pack_description}{s.cloned_from_id && <span className="muted small"> (variant)</span>}</td>
                  <td>{s.block?.block_no ?? <span className="muted">–</span>}</td>
                  <td>{s.season}</td>
                  <td><div className="flags">
                    {STYLE_FLAGS.filter(([k]) => s[k]).map(([k, label]) => <span key={k} className="badge flag">{label}</span>)}
                  </div></td>
                  <td><span className={`badge inquiry-${s.inquiry_status}`}>{s.inquiry_status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
