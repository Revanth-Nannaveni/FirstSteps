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
import { Link, useNavigate, useParams } from "react-router-dom";

import {
  api, INQUIRY_STATUSES, STYLE_FLAGS, type CostingInput, type InquiryStatus, type SimilarProduct, type StyleUpdate,
} from "../api";
import BlockFinder from "../components/BlockFinder";
import CostingEditor, { EMPTY_INPUTS } from "../components/CostingEditor";
import Documents from "../components/Documents";
import FlowSteps from "../components/FlowSteps";
import PriceLog from "../components/PriceLog";
import ProductDataForm from "../components/ProductDataForm";
import SimilarProducts from "../components/SimilarProducts";
import { fmtDate } from "../format";
import { useLoad } from "../hooks";

type Tab = "product" | "similar" | "costing" | "log" | "documents";

/**
 * One inquiry through First Steps' costing flow: tech pack and product data, similar existing product, costing
 * sheet (old cost vs proposed new cost, priced from the masters), then confirm and save.
 */
export default function StylePage() {
  const id = Number(useParams().id);
  const navigate = useNavigate();
  const style = useLoad(() => api.style(id), [id]);
  const log = useLoad(() => api.priceLog(id), [id]);
  const docs = useLoad(() => api.documents(id), [id]);
  const [tab, setTab] = useState<Tab | null>(null);
  const [priceChanges, setPriceChanges] = useState<string[]>([]);
  const [basedOn, setBasedOn] = useState<string | null>(null);
  const [inputs, setInputs] = useState<CostingInput | null>(null);
  const [loadedFrom, setLoadedFrom] = useState<number | null>(null);
  const [finding, setFinding] = useState(false);
  const [preparing, setPreparing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Start the editor from the latest saved revision, or blank. Reset when moving to another style.
  useEffect(() => { setInputs(null); setLoadedFrom(null); setTab(null); setBasedOn(null); setPriceChanges([]); }, [id]);
  // New inquiries open on product data (the flow's first step); costed ones on the costing.
  useEffect(() => {
    if (tab == null && style.data && log.data) setTab(log.data.length ? "costing" : "product");
  }, [tab, style.data, log.data]);
  useEffect(() => {
    if (inputs || !log.data) return;
    const latest = log.data[0];
    setInputs(latest ? latest.inputs : EMPTY_INPUTS);
    setLoadedFrom(latest?.revision ?? null);
  }, [log.data, inputs]);

  async function update(changes: StyleUpdate) {
    try {
      style.setData(await api.updateStyle(id, changes));
      setError(null);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  /** "Similar product found": start this costing from its costing, brought up to today's master prices. */
  async function useAsBase(match: SimilarProduct) {
    try {
      const base = (await api.priceLog(match.style.id)).find((c) => c.revision === match.revision);
      if (!base) return;
      const repriced = await api.reprice(id, { ...base.inputs, terms: null, terms_id: null, quoted_price_fc: null });
      setInputs({ ...repriced.inputs, base_style_id: match.style.id, base_revision: base.revision });
      setPriceChanges(repriced.changes);
      setBasedOn(`${match.style.fsb_ref} rev ${base.revision}`);
      setLoadedFrom(null);
      setTab("costing");
    } catch (err) {
      setError((err as Error).message);
    }
  }

  /** "Continue as a new product": a costing sheet prepared from the product data and priced from the masters. */
  async function newProduct() {
    if (log.data?.length && !window.confirm("Start a new costing sheet from the product data and masters? Saved revisions are kept.")) return;
    setPreparing(true);
    try {
      const r = await api.newProductCosting(id);
      setInputs({
        ...r.inputs,
        fabric_wastage_pct: r.inputs.fabric_wastage_pct || EMPTY_INPUTS.fabric_wastage_pct,
        fabrics: r.inputs.fabrics.length ? r.inputs.fabrics : EMPTY_INPUTS.fabrics,
        sam: r.inputs.sam.length ? r.inputs.sam : EMPTY_INPUTS.sam,
      });
      setPriceChanges(r.changes);
      setBasedOn("new product");
      setLoadedFrom(null);
      setTab("costing");
      setError(null);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setPreparing(false);
    }
  }

  async function clone() {
    const name = window.prompt("Pack description for the variant (e.g. the new colour):", style.data?.pack_description);
    if (name == null) return;
    try {
      const variant = await api.cloneStyle(id, { pack_description: name });
      navigate(`/styles/${variant.id}`);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  if (style.error) return <div className="error">{style.error}</div>;
  if (!style.data || !inputs || !tab) return <div className="empty">Loading…</div>;
  const s = style.data;
  const ready = !!s.product_data && !s.product_draft && s.missing.length === 0;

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
        <div className="row">
          {s.cloned_from_id && <button onClick={() => navigate(`/compare?ids=${s.cloned_from_id},${s.id}`)}>Compare with original</button>}
          <button onClick={clone}>Clone as variant</button>
        </div>
      </div>
      {error && <div className="error">{error}</div>}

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

      <FlowSteps style={s} documents={docs.data} log={log.data} basedOn={basedOn} onStep={setTab} />

      <div className="tabs">
        <button className={tab === "product" ? "active" : ""} onClick={() => setTab("product")}>
          Product data{s.product_data && s.missing.length ? ` (${s.missing.length} missing)` : ""}
        </button>
        <button className={tab === "similar" ? "active" : ""} onClick={() => setTab("similar")}>Similar product</button>
        <button className={tab === "costing" ? "active" : ""} onClick={() => setTab("costing")}>Costing sheet</button>
        <button className={tab === "log" ? "active" : ""} onClick={() => setTab("log")}>
          Price log{log.data?.length ? ` (${log.data.length})` : ""}
        </button>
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
          {ready && (
            <div className="card row">
              <span>The product data is complete.</span>
              <span className="spacer" />
              <button className="primary" onClick={() => setTab("similar")}>Next: look for a similar product</button>
            </div>
          )}
        </>
      )}
      {tab === "similar" && (ready
        ? <SimilarProducts style={s} onUse={useAsBase} onNew={newProduct} preparing={preparing} />
        : (
          <div className="card">
            <h2>Similar existing products</h2>
            <p className="muted" style={{ marginBottom: 0 }}>
              {!s.product_data ? "Read the tech pack and save the product data first."
                : s.product_draft ? "Save the product data first: the latest analysis is still a draft."
                  : `Complete the missing product information first (${s.missing.length} missing), then save.`}{" "}
              <button className="link" onClick={() => setTab("product")}>Go to product data</button>
            </p>
          </div>
        ))}
      {tab === "costing" && (
        <>
          {loadedFrom != null && (
            <p className="muted small" style={{ marginTop: -6 }}>
              Started from revision {loadedFrom}. Saving creates a new revision; earlier ones are kept.
            </p>
          )}
          {basedOn === "new product" && (
            <p className="muted small" style={{ marginTop: -6 }}>
              New product: prepared from the product data and priced from the masters. Nothing is saved until you confirm.
            </p>
          )}
          <CostingEditor key={`${basedOn}-${loadedFrom}`} style={s} inputs={inputs} onChange={setInputs} priceChanges={priceChanges}
                         onSaved={() => { log.reload(); setTab("log"); }} />
        </>
      )}
      {tab === "log" && log.data && (
        <PriceLog style={s} log={log.data} onChanged={log.reload}
                  onOpen={(c) => { setInputs(c.inputs); setLoadedFrom(c.revision); setBasedOn(null); setPriceChanges([]); setTab("costing"); }} />
      )}
      {tab === "documents" && <Documents styleId={s.id} onChanged={docs.reload} />}
    </>
  );
}
