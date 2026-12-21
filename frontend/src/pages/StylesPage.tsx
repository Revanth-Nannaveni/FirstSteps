// import { useEffect, useState } from "react";
// // import { Link, useNavigate, useParams } from "react-router-dom";
// import { Link, useParams } from "react-router-dom";

// // import {
// //   api, INQUIRY_STATUSES, STYLE_FLAGS, type CostingInput, type InquiryStatus, type SimilarProduct, type StyleUpdate,
// // } from "../api";
// import { api } from "../api";
// // import BlockFinder from "../components/BlockFinder";
// // import CostingEditor, { EMPTY_INPUTS } from "../components/CostingEditor";
// import Documents from "../components/Documents";
// import FlowSteps from "../components/FlowSteps";
// import ProductDataForm from "../components/ProductDataForm";
// // import SimilarProducts from "../components/SimilarProducts";
// // import PriceLog from "../components/PriceLog";
// import { fmtDate } from "../format";
// import { useLoad } from "../hooks";

// // type Tab = "product" | "costing" | "log" | "documents";
// type Tab = "product" | "documents";

// export default function StylePage() {
//   const id = Number(useParams().id);
//   // const navigate = useNavigate();
//   const style = useLoad(() => api.style(id), [id]);
//   // const log = useLoad(() => api.priceLog(id), [id]);
//   const docs = useLoad(() => api.documents(id), [id]);
//   // const [tab, setTab] = useState<Tab | null>(null);
//   const [tab, setTab] = useState<Tab>("product");
//   // const [priceChanges, setPriceChanges] = useState<string[]>([]);
//   // const [basedOn, setBasedOn] = useState<string | null>(null);
//   // const [inputs, setInputs] = useState<CostingInput | null>(null);
//   // const [loadedFrom, setLoadedFrom] = useState<number | null>(null);
//   // const [finding, setFinding] = useState(false);
//   // const [error, setError] = useState<string | null>(null);

//   // Reset to the first tab when moving to another style.
//   useEffect(() => { setTab("product"); }, [id]);
//   // // Start the editor from the latest saved revision, or blank. Reset when moving to another style.
//   // useEffect(() => { setInputs(null); setLoadedFrom(null); setTab(null); setBasedOn(null); setPriceChanges([]); }, [id]);
//   // // New inquiries open on product data (the flow's first step); costed ones on the costing.
//   // useEffect(() => {
//   //   if (tab == null && style.data && log.data) setTab(log.data.length || style.data.product_data ? "costing" : "product");
//   // }, [tab, style.data, log.data]);
//   // useEffect(() => {
//   //   if (inputs || !log.data) return;
//   //   const latest = log.data[0];
//   //   setInputs(latest ? latest.inputs : EMPTY_INPUTS);
//   //   setLoadedFrom(latest?.revision ?? null);
//   // }, [log.data, inputs]);

//   // Switched off for now (first two steps only): update(), useAsBase() and clone().
//   // async function update(changes: StyleUpdate) {
//   //   try {
//   //     style.setData(await api.updateStyle(id, changes));
//   //     setError(null);
//   //   } catch (err) {
//   //     setError((err as Error).message);
//   //   }
//   // }

//   // /** Start this costing from a similar product's costing, brought up to today's master prices. */
//   // async function useAsBase(match: SimilarProduct) {
//   //   try {
//   //     const base = (await api.priceLog(match.style.id)).find((c) => c.revision === match.revision);
//   //     if (!base) return;
//   //     const repriced = await api.reprice(id, { ...base.inputs, terms: null, terms_id: null, quoted_price_fc: null });
//   //     setInputs({ ...repriced.inputs, base_style_id: match.style.id, base_revision: base.revision });
//   //     setPriceChanges(repriced.changes);
//   //     setBasedOn(`${match.style.fsb_ref} rev ${base.revision}`);
//   //     setLoadedFrom(null);
//   //     setTab("costing");
//   //   } catch (err) {
//   //     setError((err as Error).message);
//   //   }
//   // }

//   // async function clone() {
//   //   const name = window.prompt("Pack description for the variant (e.g. the new colour):", style.data?.pack_description);
//   //   if (name == null) return;
//   //   try {
//   //     const variant = await api.cloneStyle(id, { pack_description: name });
//   //     navigate(`/styles/${variant.id}`);
//   //   } catch (err) {
//   //     setError((err as Error).message);
//   //   }
//   // }

//   if (style.error) return <div className="error">{style.error}</div>;
//   // if (!style.data || !inputs || !tab) return <div className="empty">Loading…</div>;
//   if (!style.data) return <div className="empty">Loading…</div>;
//   const s = style.data;

//   return (
//     <>
//       <div className="page-head">
//         <div>
//           <div className="small"><Link to="/styles">Inquiries</Link> /</div>
//           <h1>{s.fsb_ref} · {s.pack_description}</h1>
//           <div className="sub">
//             {s.customer.name} · {s.season}{s.department && ` · Dept ${s.department}`}{s.line && ` · ${s.line}`}{s.phase && ` · ${s.phase}`}
//             {s.inquiry_date && ` · Inquiry ${fmtDate(s.inquiry_date)}`}
//             {s.cloned_from_id && <> · variant of <Link to={`/styles/${s.cloned_from_id}`}>the original</Link></>}
//           </div>
//         </div>
//       {/* Clone and compare: switched off for now.
//         <div className="row">
//           {s.cloned_from_id && <button onClick={() => navigate(`/compare?ids=${s.cloned_from_id},${s.id}`)}>Compare with original</button>}
//           <button onClick={clone}>Clone as variant</button>
//         </div>
//       */}
//       </div>
//       {/* Error banner (only used by the switched-off actions):
//       {error && <div className="error">{error}</div>}
//       */}

//       {/* Inquiry status, customer reference, block and enquiry-for: switched off for now.
//       <div className="card style-meta">
//         <label className="field">Inquiry status
//           <select value={s.inquiry_status} onChange={(e) => update({ inquiry_status: e.target.value as InquiryStatus })}>
//             {INQUIRY_STATUSES.map((st) => <option key={st} value={st}>{st[0].toUpperCase() + st.slice(1)}</option>)}
//           </select>
//         </label>
//         <label className="field">Customer reference
//           <input defaultValue={s.reference_no} key={s.reference_no}
//                  onBlur={(e) => e.target.value !== s.reference_no && update({ reference_no: e.target.value })} />
//         </label>
//         <div className="field">Block
//           <div className="row">
//             {s.block ? <strong title={s.block.description}>{s.block.block_no}</strong> : <span className="muted">not chosen</span>}
//             <button className="link" onClick={() => setFinding(true)}>{s.block ? "Change" : "Find block"}</button>
//           </div>
//         </div>
//         <div className="field">Enquiry for
//           <div className="row" style={{ gap: 14 }}>
//             {STYLE_FLAGS.map(([k, label]) => (
//               <label key={k} className="check">
//                 <input type="checkbox" checked={s[k]} onChange={(e) => update({ [k]: e.target.checked })} />
//                 {label}
//               </label>
//             ))}
//           </div>
//         </div>
//       </div>
//       {finding && <BlockFinder onClose={() => setFinding(false)} onPick={(b) => { update({ block_id: b.id }); setFinding(false); }} />}
//       */}

//       {/* All five flow steps:
//       <FlowSteps style={s} documents={docs.data} log={log.data} basedOn={basedOn} onStep={setTab} />
//       */}
//       <FlowSteps style={s} documents={docs.data} onStep={setTab} />

//       <div className="tabs">
//         <button className={tab === "product" ? "active" : ""} onClick={() => setTab("product")}>
//           Product data{s.product_data && s.missing.length ? ` (${s.missing.length} missing)` : ""}
//         </button>
//       {/* Costing and Price log tabs: switched off for now.
//         <button className={tab === "costing" ? "active" : ""} onClick={() => setTab("costing")}>Costing</button>
//         <button className={tab === "log" ? "active" : ""} onClick={() => setTab("log")}>
//           Price log{log.data?.length ? ` (${log.data.length})` : ""}
//         </button>
//       */}
//         <button className={tab === "documents" ? "active" : ""} onClick={() => setTab("documents")}>Documents</button>
//       </div>

//       {tab === "product" && (
//         <>
//           {s.product_data && s.missing.length > 0 && (
//             <div className="notice">
//               <strong>Missing product information:</strong> {s.missing.join("; ")}.
//             </div>
//           )}
//           <ProductDataForm key={s.id} style={s} onSaved={(updated) => style.setData(updated)} />
//       {/* Similar products (the next step): switched off for now.
//           {s.product_data && (s.missing.length === 0
//             ? <SimilarProducts style={s} onUse={useAsBase} onNew={() => { setBasedOn("new product"); setTab("costing"); }} />
//             : <div className="card muted">Complete the missing product information to look for similar existing products.</div>)}
//       */}
//         </>
//       )}
//       {/* Costing and Price log panels: switched off for now.
//       {tab === "costing" && (
//         <>
//           {loadedFrom != null && (
//             <p className="muted small" style={{ marginTop: -6 }}>
//               Started from revision {loadedFrom}. Saving creates a new revision; earlier ones are kept.
//             </p>
//           )}
//           <CostingEditor style={s} inputs={inputs} onChange={setInputs} priceChanges={priceChanges}
//                          onSaved={() => { log.reload(); setTab("log"); }} />
//         </>
//       )}
//       {tab === "log" && log.data && (
//         <PriceLog style={s} log={log.data} onChanged={log.reload}
//                   onOpen={(c) => { setInputs(c.inputs); setLoadedFrom(c.revision); setTab("costing"); }} />
//       )}
//       */}
//       {tab === "documents" && <Documents styleId={s.id} onChanged={docs.reload} />}
//     </>
//   );
// }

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
  const [search, setSearch] = useState("");
  const [season, setSeason] = useState("");
  const [customerId, setCustomerId] = useState(0);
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

  const seasons = [...new Set((styles.data ?? []).map((s) => s.season).filter(Boolean))].sort().reverse();
  const words = search.toLowerCase().split(/\s+/).filter(Boolean);
  const shown = (styles.data ?? []).filter((s) => {
    if (season && s.season !== season) return false;
    if (customerId && s.customer_id !== customerId) return false;
    const text = [s.fsb_ref, s.pack_description, s.reference_no, s.customer.name, s.season, s.department, s.line, s.phase,
                  s.block?.block_no, s.product_data?.style_no].join(" ").toLowerCase();
    return words.every((w) => text.includes(w));
  });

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
            <label className="field"><span>Customer<span className="req">*</span></span>
              <select value={form.customer_id} onChange={(e) => set("customer_id", e.target.value)}>
                {customers.data?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </label>
            <label className="field">Inquiry date<input type="date" value={form.inquiry_date ?? ""} onChange={(e) => set("inquiry_date", e.target.value)} /></label>
            <label className="field">Customer reference<input value={form.reference_no} onChange={(e) => set("reference_no", e.target.value)} /></label>
            <label className="field"><span>Season<span className="req">*</span></span><input value={form.season} onChange={(e) => set("season", e.target.value)} required /></label>
            <label className="field">Department<input value={form.department} onChange={(e) => set("department", e.target.value)} /></label>
            <label className="field">Line<input value={form.line} onChange={(e) => set("line", e.target.value)} /></label>
            <label className="field">Phase<input value={form.phase} onChange={(e) => set("phase", e.target.value)} /></label>
          </div>
          <label className="field" style={{ marginTop: 12 }}><span>Pack description<span className="req">*</span></span>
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
        <div className="row inquiry-filters">
          <input type="search" value={search} placeholder="Search FSB ref, description, customer ref, style no…"
                 onChange={(e) => setSearch(e.target.value)} />
          <select value={season} onChange={(e) => setSeason(e.target.value)} aria-label="Season">
            <option value="">All seasons</option>
            {seasons.map((s) => <option key={s}>{s}</option>)}
          </select>
          <select value={customerId} onChange={(e) => setCustomerId(Number(e.target.value))} aria-label="Customer">
            <option value={0}>All customers</option>
            {customers.data?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <span className="small muted">Status</span>
          {["", ...INQUIRY_STATUSES].map((s) => (
            <button key={s || "all"} className={status === s ? "primary" : ""} onClick={() => setStatus(s)}>
              {s ? s[0].toUpperCase() + s.slice(1) : "All"}
            </button>
          ))}
          {(search || season || customerId > 0) && (
            <button className="link" onClick={() => { setSearch(""); setSeason(""); setCustomerId(0); }}>Clear filters</button>
          )}
        </div>
        {styles.error && <div className="error">{styles.error}</div>}
        {styles.data?.length === 0 && <div className="empty">No inquiries here yet.</div>}
        {!!styles.data?.length && !shown.length && <div className="empty">No inquiries match the search and filters.</div>}
        {!!shown.length && (
          <table>
            <thead>
              <tr>
                <th>FSB ref</th><th>Inquiry date</th><th>Customer</th><th>Customer ref</th><th>Pack description</th>
                <th>Block</th><th>Season</th><th>Enquiry for</th><th>Status</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((s) => (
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