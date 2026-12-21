// import { useEffect, useState } from "react";
// import { Link, useNavigate, useParams } from "react-router-dom";

// import {
//   api, INQUIRY_STATUSES, STYLE_FLAGS, type CostingInput, type InquiryStatus, type SimilarProduct, type StyleUpdate,
// } from "../api";
// import BlockFinder from "../components/BlockFinder";
// import CostingEditor, { EMPTY_INPUTS } from "../components/CostingEditor";
// import Documents from "../components/Documents";
// import FlowSteps from "../components/FlowSteps";
// import ProductDataForm from "../components/ProductDataForm";
// import SimilarProducts from "../components/SimilarProducts";
// import PriceLog from "../components/PriceLog";
// import { fmtDate } from "../format";
// import { useLoad } from "../hooks";

// type Tab = "product" | "costing" | "log" | "documents";

// export default function StylePage() {
//   const id = Number(useParams().id);
//   const navigate = useNavigate();
//   const style = useLoad(() => api.style(id), [id]);
//   const log = useLoad(() => api.priceLog(id), [id]);
//   const docs = useLoad(() => api.documents(id), [id]);
//   const [tab, setTab] = useState<Tab | null>(null);
//   const [priceChanges, setPriceChanges] = useState<string[]>([]);
//   const [basedOn, setBasedOn] = useState<string | null>(null);
//   const [inputs, setInputs] = useState<CostingInput | null>(null);
//   const [loadedFrom, setLoadedFrom] = useState<number | null>(null);
//   const [finding, setFinding] = useState(false);
//   const [error, setError] = useState<string | null>(null);

//   // Start the editor from the latest saved revision, or blank. Reset when moving to another style.
//   useEffect(() => { setInputs(null); setLoadedFrom(null); setTab(null); setBasedOn(null); setPriceChanges([]); }, [id]);
//   // New inquiries open on product data (the flow's first step); costed ones on the costing.
//   useEffect(() => {
//     if (tab == null && style.data && log.data) setTab(log.data.length || style.data.product_data ? "costing" : "product");
//   }, [tab, style.data, log.data]);
//   useEffect(() => {
//     if (inputs || !log.data) return;
//     const latest = log.data[0];
//     setInputs(latest ? latest.inputs : EMPTY_INPUTS);
//     setLoadedFrom(latest?.revision ?? null);
//   }, [log.data, inputs]);

//   async function update(changes: StyleUpdate) {
//     try {
//       style.setData(await api.updateStyle(id, changes));
//       setError(null);
//     } catch (err) {
//       setError((err as Error).message);
//     }
//   }

//   /** Start this costing from a similar product's costing, brought up to today's master prices. */
//   async function useAsBase(match: SimilarProduct) {
//     try {
//       const base = (await api.priceLog(match.style.id)).find((c) => c.revision === match.revision);
//       if (!base) return;
//       const repriced = await api.reprice(id, { ...base.inputs, terms: null, terms_id: null, quoted_price_fc: null });
//       setInputs({ ...repriced.inputs, base_style_id: match.style.id, base_revision: base.revision });
//       setPriceChanges(repriced.changes);
//       setBasedOn(`${match.style.fsb_ref} rev ${base.revision}`);
//       setLoadedFrom(null);
//       setTab("costing");
//     } catch (err) {
//       setError((err as Error).message);
//     }
//   }

//   async function clone() {
//     const name = window.prompt("Pack description for the variant (e.g. the new colour):", style.data?.pack_description);
//     if (name == null) return;
//     try {
//       const variant = await api.cloneStyle(id, { pack_description: name });
//       navigate(`/styles/${variant.id}`);
//     } catch (err) {
//       setError((err as Error).message);
//     }
//   }

//   if (style.error) return <div className="error">{style.error}</div>;
//   if (!style.data || !inputs || !tab) return <div className="empty">Loading…</div>;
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
//         <div className="row">
//           {s.cloned_from_id && <button onClick={() => navigate(`/compare?ids=${s.cloned_from_id},${s.id}`)}>Compare with original</button>}
//           <button onClick={clone}>Clone as variant</button>
//         </div>
//       </div>
//       {error && <div className="error">{error}</div>}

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

//       <FlowSteps style={s} documents={docs.data} log={log.data} basedOn={basedOn} onStep={setTab} />

//       <div className="tabs">
//         <button className={tab === "product" ? "active" : ""} onClick={() => setTab("product")}>
//           Product data{s.product_data && s.missing.length ? ` (${s.missing.length} missing)` : ""}
//         </button>
//         <button className={tab === "costing" ? "active" : ""} onClick={() => setTab("costing")}>Costing</button>
//         <button className={tab === "log" ? "active" : ""} onClick={() => setTab("log")}>
//           Price log{log.data?.length ? ` (${log.data.length})` : ""}
//         </button>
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
//           {s.product_data && (s.missing.length === 0
//             ? <SimilarProducts style={s} onUse={useAsBase} onNew={() => { setBasedOn("new product"); setTab("costing"); }} />
//             : <div className="card muted">Complete the missing product information to look for similar existing products.</div>)}
//         </>
//       )}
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
//       {tab === "documents" && <Documents styleId={s.id} onChanged={docs.reload} />}
//     </>
//   );
// }


import { useEffect, useState } from "react";
// import { Link, useNavigate, useParams } from "react-router-dom";
import { Link, useParams } from "react-router-dom";

// import {
//   api, INQUIRY_STATUSES, STYLE_FLAGS, type CostingInput, type InquiryStatus, type SimilarProduct, type StyleUpdate,
// } from "../api";
import { api } from "../api";
// import BlockFinder from "../components/BlockFinder";
// import CostingEditor, { EMPTY_INPUTS } from "../components/CostingEditor";
import Documents from "../components/Documents";
import FlowSteps from "../components/FlowSteps";
import ProductDataForm from "../components/ProductDataForm";
// import SimilarProducts from "../components/SimilarProducts";
// import PriceLog from "../components/PriceLog";
import { fmtDate } from "../format";
import { useLoad } from "../hooks";

// type Tab = "product" | "costing" | "log" | "documents";
type Tab = "product" | "documents";

export default function StylePage() {
  const id = Number(useParams().id);
  // const navigate = useNavigate();
  const style = useLoad(() => api.style(id), [id]);
  // const log = useLoad(() => api.priceLog(id), [id]);
  const docs = useLoad(() => api.documents(id), [id]);
  // const [tab, setTab] = useState<Tab | null>(null);
  const [tab, setTab] = useState<Tab>("product");
  // const [priceChanges, setPriceChanges] = useState<string[]>([]);
  // const [basedOn, setBasedOn] = useState<string | null>(null);
  // const [inputs, setInputs] = useState<CostingInput | null>(null);
  // const [loadedFrom, setLoadedFrom] = useState<number | null>(null);
  // const [finding, setFinding] = useState(false);
  // const [error, setError] = useState<string | null>(null);

  // Reset to the first tab when moving to another style.
  useEffect(() => { setTab("product"); }, [id]);
  // // Start the editor from the latest saved revision, or blank. Reset when moving to another style.
  // useEffect(() => { setInputs(null); setLoadedFrom(null); setTab(null); setBasedOn(null); setPriceChanges([]); }, [id]);
  // // New inquiries open on product data (the flow's first step); costed ones on the costing.
  // useEffect(() => {
  //   if (tab == null && style.data && log.data) setTab(log.data.length || style.data.product_data ? "costing" : "product");
  // }, [tab, style.data, log.data]);
  // useEffect(() => {
  //   if (inputs || !log.data) return;
  //   const latest = log.data[0];
  //   setInputs(latest ? latest.inputs : EMPTY_INPUTS);
  //   setLoadedFrom(latest?.revision ?? null);
  // }, [log.data, inputs]);

  // Switched off for now (first two steps only): update(), useAsBase() and clone().
  // async function update(changes: StyleUpdate) {
  //   try {
  //     style.setData(await api.updateStyle(id, changes));
  //     setError(null);
  //   } catch (err) {
  //     setError((err as Error).message);
  //   }
  // }

  // /** Start this costing from a similar product's costing, brought up to today's master prices. */
  // async function useAsBase(match: SimilarProduct) {
  //   try {
  //     const base = (await api.priceLog(match.style.id)).find((c) => c.revision === match.revision);
  //     if (!base) return;
  //     const repriced = await api.reprice(id, { ...base.inputs, terms: null, terms_id: null, quoted_price_fc: null });
  //     setInputs({ ...repriced.inputs, base_style_id: match.style.id, base_revision: base.revision });
  //     setPriceChanges(repriced.changes);
  //     setBasedOn(`${match.style.fsb_ref} rev ${base.revision}`);
  //     setLoadedFrom(null);
  //     setTab("costing");
  //   } catch (err) {
  //     setError((err as Error).message);
  //   }
  // }

  // async function clone() {
  //   const name = window.prompt("Pack description for the variant (e.g. the new colour):", style.data?.pack_description);
  //   if (name == null) return;
  //   try {
  //     const variant = await api.cloneStyle(id, { pack_description: name });
  //     navigate(`/styles/${variant.id}`);
  //   } catch (err) {
  //     setError((err as Error).message);
  //   }
  // }

  if (style.error) return <div className="error">{style.error}</div>;
  // if (!style.data || !inputs || !tab) return <div className="empty">Loading…</div>;
  if (!style.data) return <div className="empty">Loading…</div>;
  const s = style.data;

  return (
    <>
      <div className="page-head">
        <div>
          <div className="small"><Link to="/styles">Inquiries</Link> /</div>
          <h1>{s.fsb_ref} · {s.pack_description}</h1>
          <div className="sub">
            {s.customer.name} · {s.season}{s.department && ` · Dept ${s.department}`}{s.line && ` · ${s.line}`}{s.phase && ` · ${s.phase}`}
            {s.inquiry_date && ` · Inquiry ${fmtDate(s.inquiry_date)}`}
            {s.cloned_from_id && <> · variant of <Link to={`/styles/${s.cloned_from_id}`}>the original</Link></>}
          </div>
        </div>
      {/* Clone and compare: switched off for now.
        <div className="row">
          {s.cloned_from_id && <button onClick={() => navigate(`/compare?ids=${s.cloned_from_id},${s.id}`)}>Compare with original</button>}
          <button onClick={clone}>Clone as variant</button>
        </div>
      */}
      </div>
      {/* Error banner (only used by the switched-off actions):
      {error && <div className="error">{error}</div>}
      */}

      {/* Inquiry status, customer reference, block and enquiry-for: switched off for now.
      <div className="card style-meta">
        <label className="field">Inquiry status
          <select value={s.inquiry_status} onChange={(e) => update({ inquiry_status: e.target.value as InquiryStatus })}>
            {INQUIRY_STATUSES.map((st) => <option key={st} value={st}>{st[0].toUpperCase() + st.slice(1)}</option>)}
          </select>
        </label>
        <label className="field">Customer reference
          <input defaultValue={s.reference_no} key={s.reference_no}
                 onBlur={(e) => e.target.value !== s.reference_no && update({ reference_no: e.target.value })} />
        </label>
        <div className="field">Block
          <div className="row">
            {s.block ? <strong title={s.block.description}>{s.block.block_no}</strong> : <span className="muted">not chosen</span>}
            <button className="link" onClick={() => setFinding(true)}>{s.block ? "Change" : "Find block"}</button>
          </div>
        </div>
        <div className="field">Enquiry for
          <div className="row" style={{ gap: 14 }}>
            {STYLE_FLAGS.map(([k, label]) => (
              <label key={k} className="check">
                <input type="checkbox" checked={s[k]} onChange={(e) => update({ [k]: e.target.checked })} />
                {label}
              </label>
            ))}
          </div>
        </div>
      </div>
      {finding && <BlockFinder onClose={() => setFinding(false)} onPick={(b) => { update({ block_id: b.id }); setFinding(false); }} />}
      */}

      {/* All five flow steps:
      <FlowSteps style={s} documents={docs.data} log={log.data} basedOn={basedOn} onStep={setTab} />
      */}
      <FlowSteps style={s} documents={docs.data} onStep={setTab} />

      <div className="tabs">
        <button className={tab === "product" ? "active" : ""} onClick={() => setTab("product")}>
          Product data{s.product_data && s.missing.length ? ` (${s.missing.length} missing)` : ""}
        </button>
      {/* Costing and Price log tabs: switched off for now.
        <button className={tab === "costing" ? "active" : ""} onClick={() => setTab("costing")}>Costing</button>
        <button className={tab === "log" ? "active" : ""} onClick={() => setTab("log")}>
          Price log{log.data?.length ? ` (${log.data.length})` : ""}
        </button>
      */}
        <button className={tab === "documents" ? "active" : ""} onClick={() => setTab("documents")}>Documents</button>
      </div>

      {tab === "product" && (
        <>
          {s.product_data && s.missing.length > 0 && (
            <div className="notice">
              <strong>Missing product information:</strong> {s.missing.join("; ")}.
            </div>
          )}
          <ProductDataForm key={s.id} style={s} onSaved={(updated) => style.setData(updated)} onDocumentsChanged={docs.reload} />
      {/* Similar products (the next step): switched off for now.
          {s.product_data && (s.missing.length === 0
            ? <SimilarProducts style={s} onUse={useAsBase} onNew={() => { setBasedOn("new product"); setTab("costing"); }} />
            : <div className="card muted">Complete the missing product information to look for similar existing products.</div>)}
      */}
        </>
      )}
      {/* Costing and Price log panels: switched off for now.
      {tab === "costing" && (
        <>
          {loadedFrom != null && (
            <p className="muted small" style={{ marginTop: -6 }}>
              Started from revision {loadedFrom}. Saving creates a new revision; earlier ones are kept.
            </p>
          )}
          <CostingEditor style={s} inputs={inputs} onChange={setInputs} priceChanges={priceChanges}
                         onSaved={() => { log.reload(); setTab("log"); }} />
        </>
      )}
      {tab === "log" && log.data && (
        <PriceLog style={s} log={log.data} onChanged={log.reload}
                  onOpen={(c) => { setInputs(c.inputs); setLoadedFrom(c.revision); setTab("costing"); }} />
      )}
      */}
      {tab === "documents" && <Documents styleId={s.id} onChanged={docs.reload} />}
    </>
  );
}