// import { useState } from "react";

// import {
//   api, BLANK_GARMENT, type Garment, type ProductData, type ProductDataOptions, type Style, type TechPackExtract,
// } from "../api";
// import { useLoad } from "../hooks";
// import NumInput from "./NumInput";

// type TextKey = { [K in keyof Garment]: Garment[K] extends string ? K : never }[keyof Garment];
// type NumKey = { [K in keyof Garment]: Garment[K] extends number | null ? K : never }[keyof Garment];
// type ListKey = { [K in keyof Garment]: Garment[K] extends string[] ? K : never }[keyof Garment];

// const AOP = "AOP (All Over Print)";
// /** What "Upload and read" accepts; the server converts each into something the AI can read. */
// const TECH_PACK_TYPES = ".pdf,.ai,.png,.jpg,.jpeg,.webp,.gif,.tif,.tiff,.bmp,.xlsx,.xlsm,.csv,.txt,.pptx,.docx,.zip";
// const YARN_DYED = ["Yarn Dyed Stripe", "Yarn Dyed Check"];

// interface Props {
//   style: Style;
//   onSaved: (style: Style) => void;
// }

// /**
//  * Tech pack analysis following First Steps' checklist: the pack, then per garment its product, fabric,
//  * printing, finish, construction, embellishment and trims. Lists what is still missing before matching.
//  */
// export default function ProductDataForm({ style, onSaved }: Props) {
//   const options = useLoad(api.productDataOptions, []);
//   const [data, setData] = useState<ProductData>(style.product_data ?? { pack_type: "", garments: [{ ...BLANK_GARMENT, name: "G1" }] });
//   const [open, setOpen] = useState(0);
//   const [saving, setSaving] = useState(false);
//   const [error, setError] = useState<string | null>(null);
//   const [reading, setReading] = useState(false);
//   const [read, setRead] = useState<TechPackExtract | null>(null);
//   const opts: ProductDataOptions = options.data ?? {};

//   /** Upload a tech pack (optional) and let AI read the product data from the style's tech pack files. */
//   async function readTechPack(file?: File) {
//     setReading(true);
//     setError(null);
//     try {
//       if (file) await api.uploadDocument(style.id, file, "techpack");
//       const result = await api.extract(style.id);
//       setRead(result);
//       setData({ ...result.product_data, garments: result.product_data.garments.length ? result.product_data.garments : data.garments });
//       setOpen(0);
//     } catch (e) {
//       setError((e as Error).message);
//     } finally {
//       setReading(false);
//     }
//   }

//   const setGarment = (i: number, patch: Partial<Garment>) =>
//     setData({ ...data, garments: data.garments.map((g, j) => (j === i ? { ...g, ...patch } : g)) });

//   async function save() {
//     setSaving(true);
//     try {
//       onSaved(await api.updateStyle(style.id, { product_data: data }));
//       setError(null);
//     } catch (e) {
//       setError((e as Error).message);
//     } finally {
//       setSaving(false);
//     }
//   }

//   return (
//     <div>
//       {error && <div className="error">{error}</div>}
//       <section className="card ai-read">
//         <div className="row">
//           <div>
//             <h2 style={{ margin: 0 }}>Read from tech pack</h2>
//             <div className="small muted">
//               AI reads the pack, garments, fabrics, prints and embroidery from the uploaded tech pack, designs and artwork:
//               PDF, Illustrator, images (incl. TIFF), Excel line sheets, PowerPoint, Word or a zip of these.
//               Check the result, fill what is missing, then save.
//             </div>
//           </div>
//           <span className="spacer" />
//           <label className="button-like">
//             Upload and read
//             <input type="file" accept={TECH_PACK_TYPES} hidden disabled={reading}
//                    onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) readTechPack(f); }} />
//           </label>
//           <button className="primary" disabled={reading} onClick={() => readTechPack()}>
//             {reading ? "Reading…" : "Read uploaded tech pack"}
//           </button>
//         </div>
//         {/* {read && (
//           <div style={{ marginTop: 12 }}>
//             <div className="notice">
//               Read {read.product_data.garments.length} garment(s) and {read.product_data.fabric_lines?.length ?? 0} fabric line(s)
//               {read.customer && ` for ${read.customer}`}{read.pack_description && ` (${read.pack_description})`}. Nothing is saved until you
//               save the product data.
//               {read.uncertain.length > 0 && <div className="small" style={{ marginTop: 4 }}>Please check: {read.uncertain.join("; ")}.</div>}
//               {!!read.sources?.length && (
//                 <details className="small" style={{ marginTop: 4 }}>
//                   <summary>Files read ({read.sources.length})</summary>
//                   <ul style={{ margin: "4px 0 0", paddingLeft: 18 }}>{read.sources.map((s) => <li key={s}>{s}</li>)}</ul>
//                 </details>
//               )}
//             </div>
//           </div>
//         )} */}
//       </section>

//       <PackageConfiguration data={data} highlight={!!read} onOpen={setOpen} />

//       <section className="card">
//         <h2>Tech pack details</h2>
//         <div className="form-grid">
//           <label className="field">Pack type
//             <select value={data.pack_type} onChange={(e) => setData({ ...data, pack_type: e.target.value })}>
//               <option value="">Choose…</option>
//               {opts.pack_type?.map((o) => <option key={o}>{o}</option>)}
//             </select>
//           </label>
//           <label className="field">Customer style no.<input value={data.style_no ?? ""} onChange={(e) => setData({ ...data, style_no: e.target.value })} /></label>
//           <label className="field">Customer season<input value={data.customer_season ?? ""} onChange={(e) => setData({ ...data, customer_season: e.target.value })} /></label>
//           <label className="field">Country of origin<input value={data.country_of_origin ?? ""} onChange={(e) => setData({ ...data, country_of_origin: e.target.value })} /></label>
//         </div>
//         {!!data.fabric_lines?.length && (
//           <>
//             <h3 className="section">Fabric lines from the tech pack</h3>
//             <div style={{ overflowX: "auto" }}>
//               <table>
//                 <thead>
//                   <tr><th>Garment</th><th>Part</th><th>Fabric</th><th>Composition</th><th>Construction</th><th className="num">GSM</th><th>Colour</th><th>Print</th></tr>
//                 </thead>
//                 <tbody>
//                   {data.fabric_lines.map((l, i) => (
//                     <tr key={i} title={l.line_text}>
//                       <td>{l.garment}</td><td>{l.part}</td><td>{l.fabric_code}</td><td>{l.composition}</td><td>{l.construction}</td>
//                       <td className="num">{l.gsm ?? ""}</td><td>{l.colour_code} {l.colour_name}</td>
//                       <td>{[l.print_reference, l.print_technique].filter(Boolean).join(" · ")}</td>
//                     </tr>
//                   ))}
//                 </tbody>
//               </table>
//             </div>
//           </>
//         )}
//         <div className="row garment-tabs">
//           {data.garments.map((g, i) => (
//             <button key={i} className={open === i ? "primary" : ""} onClick={() => setOpen(i)}>
//               {g.name || `Garment ${i + 1}`}{g.product_category && ` · ${g.product_category}`}
//             </button>
//           ))}
//           <button className="link" onClick={() => {
//             setData({ ...data, garments: [...data.garments, { ...BLANK_GARMENT, name: `G${data.garments.length + 1}` }] });
//             setOpen(data.garments.length);
//           }}>+ Add garment</button>
//         </div>
//       </section>

//       {data.garments[open] && (
//         <GarmentForm key={open} garment={data.garments[open]} opts={opts} onChange={(patch) => setGarment(open, patch)}
//                      onRemove={data.garments.length > 1 ? () => {
//                        setData({ ...data, garments: data.garments.filter((_, j) => j !== open) });
//                        setOpen(0);
//                      } : undefined} />
//       )}

//       <div className="row" style={{ marginBottom: 16 }}>
//         <button className="primary" disabled={saving} onClick={save}>Save product data</button>
//         {/* <span className="muted small">Saving checks what is still missing and finds similar existing products.</span> */}
//         <span className="muted small">Saving checks what is still missing.</span>
//       </div>
//     </div>
//   );
// }

// /**
//  * The package classification at a glance (checklist A–C): the pack type, then per garment its product category
//  * and fabric (composition, construction, GSM), with the fabric as the tech pack writes it ("as specified").
//  * Read-only: values are edited in the garment form.
//  */
// function PackageConfiguration({ data, highlight, onOpen }: {
//   data: ProductData; highlight: boolean; onOpen: (i: number) => void;
// }) {
//   /** A classification shown as text; a blank is marked so the gap stands out. */
//   const value = (v: string | number | null | undefined) =>
//     v === "" || v == null ? <span className="unset">Not stated</span> : <strong>{v}</strong>;
//   /** The tech pack's own fabric wording for a garment, from its fabric lines. */
//   const asSpecified = (name: string) => {
//     const seen = new Set<string>();
//     for (const l of data.fabric_lines ?? []) {
//       if (l.garment !== name) continue;
//       seen.add([l.composition, l.construction, l.gsm && `${l.gsm} GSM`].filter(Boolean).join(", "));
//     }
//     return [...seen].filter(Boolean).join("; ");
//   };
//   const aop = data.garments.map((g, i) => ({ g, i })).filter(({ g }) => g.fabric_classification === AOP || g.fabric_classification === "Printed Rib");

//   return (
//     <section className={`card package-config ${highlight ? "ai-read" : ""}`}>
//       <div className="row">
//         <h2 style={{ margin: 0 }}>Package configuration</h2>
//         <span className="spacer" />
//         {highlight && <span className="badge flag">Read by AI. Check before saving</span>}
//       </div>
//       <div className="small muted" style={{ marginTop: 4 }}>
//         A summary of the classification. Change any value in the garment's details below.
//       </div>

//       <h3 className="section">A. Pack type</h3>
//       <div>
//         {value(data.pack_type)}
//         <span className="muted"> · {data.garments.length} garment{data.garments.length === 1 ? "" : "s"} in the pack</span>
//       </div>

//       <h3 className="section">B. Product identification and C. Fabric analysis</h3>
//       <div style={{ overflowX: "auto" }}>
//         <table>
//           <thead>
//             <tr>
//               <th>Garment</th><th>B. Product category</th><th>Fabric composition</th><th>Construction</th>
//               <th className="num">GSM</th><th>As specified in the tech pack</th>
//             </tr>
//           </thead>
//           <tbody>
//             {data.garments.map((g, i) => (
//               <tr key={i}>
//                 <td><button className="link" onClick={() => onOpen(i)} title="Open this garment's details">{g.name || `Garment ${i + 1}`}</button></td>
//                 <td>{value(g.product_category)}</td>
//                 <td>{value(g.fabric_composition)}</td>
//                 <td>{value(g.fabric_construction)}</td>
//                 <td className="num">{value(g.gsm)}</td>
//                 <td className="small muted">{asSpecified(g.name) || "–"}</td>
//               </tr>
//             ))}
//           </tbody>
//         </table>
//       </div>

//       <h3 className="section">Design: plain, pattern or embroidery</h3>
//       <div style={{ overflowX: "auto" }}>
//         <table>
//           <thead>
//             <tr>
//               <th>Garment</th><th>Design</th><th>Fabric classification</th><th>Shade</th><th>Embellishments</th>
//             </tr>
//           </thead>
//           <tbody>
//             {data.garments.map((g, i) => (
//               <tr key={i}>
//                 <td><button className="link" onClick={() => onOpen(i)}>{g.name || `Garment ${i + 1}`}</button></td>
//                 <td>{value(design(g))}</td>
//                 <td>{value(g.fabric_classification)}</td>
//                 <td>{g.fabric_classification === "Solid Dyed" || g.shade ? value(g.shade) : <span className="muted">–</span>}</td>
//                 <td>{g.embellishments.length ? <strong>{embellishmentText(g)}</strong> : <span className="muted">None</span>}</td>
//               </tr>
//             ))}
//           </tbody>
//         </table>
//       </div>

//       {aop.length > 0 && (
//         <>
//           <h3 className="section">D. AOP analysis (all-over prints and printed rib)</h3>
//           <div style={{ overflowX: "auto" }}>
//             <table>
//               <thead>
//                 <tr>
//                   <th>Garment</th><th className="num">Print colours (max 10)</th><th>Repeat size</th>
//                   <th className="num">Coverage %</th><th>Ground colour</th><th>Technique</th>
//                 </tr>
//               </thead>
//               <tbody>
//                 {aop.map(({ g, i }) => (
//                   <tr key={i}>
//                     <td><button className="link" onClick={() => onOpen(i)}>{g.name || `Garment ${i + 1}`}</button></td>
//                     <td className="num">
//                       {value(g.aop_colours)}
//                       {g.aop_colours != null && g.aop_colours > 10 && <span className="unset"> over 10</span>}
//                     </td>
//                     <td>{value(g.aop_repeat_size)}</td>
//                     <td className="num">{value(g.aop_coverage_pct)}</td>
//                     <td>{value(g.aop_ground_colour)}</td>
//                     <td>{value(g.aop_technique)}</td>
//                   </tr>
//                 ))}
//               </tbody>
//             </table>
//           </div>
//         </>
//       )}
//     </section>
//   );
// }

// const PATTERNED = [AOP, "Engineered Print", "Yarn Dyed Stripe", "Yarn Dyed Check", "Space Dyed", "Printed Rib"];

// /** Plain or pattern (from the fabric classification), plus a placement print or embroidery on top. */
// function design(g: Garment): string {
//   const parts: string[] = [];
//   if (PATTERNED.includes(g.fabric_classification)) parts.push("Pattern");
//   else if (g.fabric_classification) parts.push("Plain");
//   if (g.embellishments.includes("Placement Print")) parts.push("Placement print");
//   if (g.embellishments.some((e) => e === "Embroidery" || e === "Applique")) parts.push("Embroidery");
//   return parts.join(" + ");
// }

// /** Embellishments with the detail that drives cost: embroidery type, print technique. */
// function embellishmentText(g: Garment): string {
//   return g.embellishments.map((e) =>
//     (e === "Embroidery" || e === "Applique") && g.embroidery_type ? `${e} (${g.embroidery_type})`
//       : e === "Placement Print" && g.print_technique ? `${e} (${g.print_technique})` : e).join(", ");
// }

// function GarmentForm({ garment: g, opts, onChange, onRemove }: {
//   garment: Garment; opts: ProductDataOptions; onChange: (patch: Partial<Garment>) => void; onRemove?: () => void;
// }) {
//   const text = (key: TextKey, label: string, placeholder = "") => (
//     <label className="field">{label}<input value={g[key]} placeholder={placeholder} onChange={(e) => onChange({ [key]: e.target.value })} /></label>
//   );
//   const pick = (key: TextKey, label: string, list = key) => (
//     <label className="field">{label}
//       <select value={g[key]} onChange={(e) => onChange({ [key]: e.target.value })}>
//         <option value="">–</option>
//         {opts[list]?.map((o) => <option key={o}>{o}</option>)}
//       </select>
//     </label>
//   );
//   const number = (key: NumKey, label: string) => (
//     <label className="field">{label}<NumInput value={g[key]} onChange={(v) => onChange({ [key]: v || null })} /></label>
//   );
//   const chips = (key: ListKey, list = key) => (
//     <div className="chips">
//       {opts[list]?.map((o) => {
//         const on = g[key].includes(o);
//         return (
//           <label key={o} className={`chip ${on ? "on" : ""}`}>
//             <input type="checkbox" checked={on} onChange={() => onChange({ [key]: on ? g[key].filter((x) => x !== o) : [...g[key], o] })} />
//             {o}
//           </label>
//         );
//       })}
//     </div>
//   );
//   const printed = g.embellishments.includes("Placement Print");
//   const embroidered = g.embellishments.some((e) => e === "Embroidery" || e === "Applique");

//   return (
//     <section className="card">
//       <div className="row">
//         <h2 style={{ margin: 0 }}>Garment</h2>
//         <span className="spacer" />
//         {onRemove && <button className="link danger" onClick={onRemove}>Remove garment</button>}
//       </div>
//       <div className="form-grid" style={{ marginTop: 10 }}>
//         {text("name", "Tech pack label", "e.g. BS1")}
//         {pick("product_category", "B. Product category")}
//       </div>

//       <h3 className="section">C. Fabric</h3>
//       <div className="form-grid">
//         {pick("fabric_composition", "Composition")}
//         {pick("fabric_construction", "Construction")}
//         {number("gsm", "GSM")}
//         {text("yarn_count", "Yarn count", "e.g. 30s combed")}
//         {pick("fabric_classification", "Classification")}
//         {g.fabric_classification === "Solid Dyed" && pick("shade", "Solid shade")}
//       </div>

//       {g.fabric_classification === AOP && (
//         <>
//           <h3 className="section">D. AOP</h3>
//           <div className="form-grid">
//             {number("aop_colours", "Print colours (max 10)")}
//             {text("aop_repeat_size", "Repeat size")}
//             {number("aop_coverage_pct", "Coverage %")}
//             {text("aop_ground_colour", "Ground colour")}
//             {pick("aop_technique", "Technique")}
//           </div>
//         </>
//       )}
//       {YARN_DYED.includes(g.fabric_classification) && (
//         <>
//           <h3 className="section">D. Yarn dyed</h3>
//           <div className="form-grid">
//             {number("yarn_colours", "Yarn colours")}
//             {text("stripe_width", "Stripe width")}
//             {pick("stripe_repeat", "Stripe repeat")}
//           </div>
//         </>
//       )}

//       <h3 className="section">E. Special finishes</h3>
//       {chips("finishes")}

//       <h3 className="section">F. Construction</h3>
//       <div className="form-grid">
//         {pick("neck", "Neck")}
//         {pick("opening", "Opening")}
//       </div>
//       {chips("features")}

//       <h3 className="section">G. Embellishment</h3>
//       {chips("embellishments")}
//       {printed && (
//         <div className="form-grid" style={{ marginTop: 10 }}>
//           {pick("print_technique", "Placement print technique")}
//           {text("print_size", "Width × height", "e.g. 8 × 6 cm")}
//           {number("print_colours", "Colours")}
//           {text("print_position", "Position")}
//           {text("print_coverage", "Coverage area")}
//         </div>
//       )}
//       {embroidered && (
//         <div className="form-grid" style={{ marginTop: 10 }}>
//           {pick("embroidery_type", "Embroidery type")}
//           {number("embroidery_stitch_count", "Stitch count")}
//           {text("embroidery_size", "Size")}
//           {number("embroidery_colours", "Colours")}
//         </div>
//       )}

//       <h3 className="section">H. Trims and accessories</h3>
//       {chips("trims")}
//     </section>
//   );
// }

import { useEffect, useState } from "react";

import {
  api, BLANK_COMPONENT, BLANK_GARMENT, type Component, type Garment, type ProductData, type ProductDataOptions, type Style,
  type TechPackExtract,
} from "../api";
import { useLoad } from "../hooks";
import NumInput from "./NumInput";

type TextKey = { [K in keyof Garment]: Garment[K] extends string ? K : never }[keyof Garment];
type NumKey = { [K in keyof Garment]: Garment[K] extends number | null ? K : never }[keyof Garment];
type ListKey = { [K in keyof Garment]: Garment[K] extends string[] ? K : never }[keyof Garment];

const AOP = "AOP (All Over Print)";
/** What "Upload and read" accepts; the server converts each into something the AI can read. */
const TECH_PACK_TYPES = ".pdf,.ai,.png,.jpg,.jpeg,.webp,.gif,.tif,.tiff,.bmp,.xlsx,.xlsm,.csv,.txt,.pptx,.docx,.zip";
const YARN_DYED = ["Yarn Dyed Stripe", "Yarn Dyed Check"];
/** Fields that must use a listed value (they select rates); the server's list wins once loaded. */
const STRICT_DEFAULT = ["fabric_classification", "shade", "stripe_repeat"];

/** Saved data from before a field existed loads with that field blank. */
function complete(data: ProductData): ProductData {
  return { ...data, garments: data.garments.map((g) => ({ ...BLANK_GARMENT, ...g, gsm: g.gsm == null ? "" : String(g.gsm) })) };
}

interface Props {
  style: Style;
  onSaved: (style: Style) => void;
}

/**
 * Tech pack analysis following First Steps' checklist: the pack, then per garment its product, fabric,
 * printing, finish, construction, embellishment and trims. Lists what is still missing before matching.
 */
export default function ProductDataForm({ style, onSaved }: Props) {
  const options = useLoad(api.productDataOptions, []);
  const [data, setData] = useState<ProductData>(
    style.product_data ? complete(style.product_data) : { pack_type: "", garments: [{ ...BLANK_GARMENT, name: "G1" }] });
  const [open, setOpen] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reading, setReading] = useState(false);
  const [read, setRead] = useState<TechPackExtract | null>(null);
  const opts: ProductDataOptions = options.data ?? {};

  /** Upload a tech pack (optional) and let AI read the product data from the style's tech pack files. */
  async function readTechPack(file?: File) {
    setReading(true);
    setError(null);
    try {
      if (file) await api.uploadDocument(style.id, file, "techpack");
      const result = await api.extract(style.id);
      setRead(result);
      setData(complete({ ...result.product_data, garments: result.product_data.garments.length ? result.product_data.garments : data.garments }));
      setOpen(0);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setReading(false);
    }
  }

  const header = (key: "pack_units" | "style_no" | "customer_season" | "department" | "gender_age" | "size_range" | "country_of_origin",
                  label: string, placeholder = "") => (
    <label className="field">{label}
      <input value={data[key] ?? ""} placeholder={placeholder} onChange={(e) => setData({ ...data, [key]: e.target.value })} />
    </label>
  );
  const setNames = [...new Set(data.garments.map((g) => g.set_name).filter(Boolean))];

  const setGarment = (i: number, patch: Partial<Garment>) =>
    setData({ ...data, garments: data.garments.map((g, j) => (j === i ? { ...g, ...patch } : g)) });

  async function save() {
    setSaving(true);
    try {
      onSaved(await api.updateStyle(style.id, { product_data: data }));
      setError(null);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      {error && <div className="error">{error}</div>}
      <section className="card ai-read">
        <div className="row">
          <div>
            <h2 style={{ margin: 0 }}>Read from tech pack</h2>
            <div className="small muted">
              AI reads the pack, garments, fabrics, prints and embroidery from the uploaded tech pack, designs and artwork:
              PDF, Illustrator, images (incl. TIFF), Excel line sheets, PowerPoint, Word or a zip of these.
              Check the result, fill what is missing, then save.
            </div>
          </div>
          <span className="spacer" />
          <label className="button-like">
            Upload and read
            <input type="file" accept={TECH_PACK_TYPES} hidden disabled={reading}
                   onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) readTechPack(f); }} />
          </label>
          <button className="primary" disabled={reading} onClick={() => readTechPack()}>
            {reading ? "Reading…" : "Read uploaded tech pack"}
          </button>
        </div>
        {read && (
          <div style={{ marginTop: 12 }}>
            <div className="notice">
              Read {read.product_data.garments.length} garment(s) and {read.product_data.fabric_lines?.length ?? 0} fabric line(s)
              {read.customer && ` for ${read.customer}`}{read.pack_description && ` (${read.pack_description})`}. Nothing is saved until you
              save the product data.
              {read.uncertain.length > 0 && <div className="small" style={{ marginTop: 4 }}>Please check: {read.uncertain.join("; ")}.</div>}
              {!!read.sources?.length && (
                <details className="small" style={{ marginTop: 4 }}>
                  <summary>Files read ({read.sources.length})</summary>
                  <ul style={{ margin: "4px 0 0", paddingLeft: 18 }}>{read.sources.map((s) => <li key={s}>{s}</li>)}</ul>
                </details>
              )}
            </div>
          </div>
        )}
      </section>

      <PackageConfiguration data={data} highlight={!!read} onOpen={setOpen} />

      <section className="card">
        <h2>Tech pack details</h2>
        <div className="form-grid">
          <label className="field">Pack type
            <input list="dl-pack_type" value={data.pack_type} placeholder="choose or type"
                   onChange={(e) => setData({ ...data, pack_type: e.target.value })} />
            <datalist id="dl-pack_type">{opts.pack_type?.map((o) => <option key={o} value={o} />)}</datalist>
          </label>
          {header("pack_units", "Units in the pack", "e.g. 3 sets, 5 pieces")}
          {header("style_no", "Customer style no.")}
          {header("customer_season", "Customer season")}
          {header("department", "Department", "e.g. Nightwear")}
          {header("gender_age", "Gender / age", "e.g. Baby Boys")}
          {header("size_range", "Size range", "e.g. 0-3M to 18-24M")}
          {header("country_of_origin", "Country of origin")}
        </div>
        <label className="field" style={{ marginTop: 10 }}>Pack notes (instructions that affect cost)
          <textarea rows={2} value={data.notes ?? ""} onChange={(e) => setData({ ...data, notes: e.target.value })} />
        </label>
        {!!data.fabric_lines?.length && (
          <>
            <h3 className="section">Fabric lines from the tech pack</h3>
            <div style={{ overflowX: "auto" }}>
              <table>
                <thead>
                  <tr><th>Garment</th><th>Part</th><th>Fabric</th><th>Composition</th><th>Construction</th><th className="num">GSM</th><th>Colour</th><th>Print</th></tr>
                </thead>
                <tbody>
                  {data.fabric_lines.map((l, i) => (
                    <tr key={i} title={l.line_text}>
                      <td>{l.garment}</td><td>{l.part}</td><td>{l.fabric_code}</td><td>{l.composition}</td><td>{l.construction}</td>
                      <td className="num">{l.gsm || ""}</td><td>{l.colour_code} {l.colour_name}</td>
                      <td>{[l.print_reference, l.print_technique].filter(Boolean).join(" · ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
        <div className="row garment-tabs">
          {data.garments.map((g, i) => (
            <button key={i} className={open === i ? "primary" : ""} onClick={() => setOpen(i)}>
              {g.name || `Garment ${i + 1}`}{g.product_category && ` · ${g.product_category}`}
            </button>
          ))}
          <button className="link" onClick={() => {
            setData({ ...data, garments: [...data.garments, { ...BLANK_GARMENT, name: `G${data.garments.length + 1}` }] });
            setOpen(data.garments.length);
          }}>+ Add garment</button>
        </div>
      </section>

      {data.garments[open] && (
        <GarmentForm key={open} styleId={style.id} garment={data.garments[open]} opts={opts} sets={setNames}
                     onChange={(patch) => setGarment(open, patch)}
                     onRemove={data.garments.length > 1 ? () => {
                       setData({ ...data, garments: data.garments.filter((_, j) => j !== open) });
                       setOpen(0);
                     } : undefined} />
      )}

      <div className="row" style={{ marginBottom: 16 }}>
        <button className="primary" disabled={saving} onClick={save}>Save product data</button>
        {/* <span className="muted small">Saving checks what is still missing and finds similar existing products.</span> */}
        <span className="muted small">Saving checks what is still missing.</span>
      </div>
    </div>
  );
}

/**
 * The package classification at a glance (checklist A–C): the pack and its sets, then per garment its product
 * category, colour and fabric, with the fabric as the tech pack writes it ("as specified"), and every component
 * line (badges, buttons, tapes...). Read-only: values are edited in the garment form.
 */
function PackageConfiguration({ data, highlight, onOpen }: {
  data: ProductData; highlight: boolean; onOpen: (i: number) => void;
}) {
  /** A classification shown as text; a blank is marked so the gap stands out. */
  const value = (v: string | number | null | undefined) =>
    v === "" || v == null ? <span className="unset">Not stated</span> : <strong>{v}</strong>;
  /** The tech pack's own fabric wording for a garment, from its fabric lines. */
  const asSpecified = (name: string) => {
    const seen = new Set<string>();
    for (const l of data.fabric_lines ?? []) {
      if (l.garment !== name) continue;
      seen.add([l.part && `${l.part}:`, l.composition, l.construction, l.gsm && `${l.gsm} GSM`].filter(Boolean).join(" "));
    }
    return [...seen].filter(Boolean).join("; ");
  };
  const label = (g: Garment, i: number) => g.name || `Garment ${i + 1}`;
  const link = (g: Garment, i: number) => (
    <button className="link" onClick={() => onOpen(i)} title="Open this garment's details">{label(g, i)}</button>
  );
  const aop = data.garments.map((g, i) => ({ g, i })).filter(({ g }) => g.fabric_classification === AOP || g.fabric_classification === "Printed Rib");
  // Sets in order of first appearance; garments without a set are listed on their own.
  const sets: { name: string; members: { g: Garment; i: number }[] }[] = [];
  data.garments.forEach((g, i) => {
    const found = g.set_name && sets.find((s) => s.name === g.set_name);
    if (found) found.members.push({ g, i });
    else sets.push({ name: g.set_name, members: [{ g, i }] });
  });
  const hasSets = data.garments.some((g) => g.set_name);
  const components = data.garments.flatMap((g, i) => g.components.map((c) => ({ g, i, c })));

  return (
    <section className={`card package-config ${highlight ? "ai-read" : ""}`}>
      <div className="row">
        <h2 style={{ margin: 0 }}>Package configuration</h2>
        <span className="spacer" />
        {highlight && <span className="badge flag">Read by AI. Check before saving</span>}
      </div>
      <div className="small muted" style={{ marginTop: 4 }}>
        A summary of the classification. Change any value in the garment's details below.
      </div>

      <h3 className="section">A. Pack type</h3>
      <div>
        {value(data.pack_type)}
        {data.pack_units && <span> · <strong>{data.pack_units}</strong></span>}
        <span className="muted"> · {data.garments.length} garment{data.garments.length === 1 ? "" : "s"} in the pack</span>
        {[data.department, data.gender_age, data.size_range && `sizes ${data.size_range}`].filter(Boolean).length > 0 && (
          <span className="muted"> · {[data.department, data.gender_age, data.size_range && `sizes ${data.size_range}`].filter(Boolean).join(" · ")}</span>
        )}
      </div>
      {hasSets && (
        <ul className="pack-sets">
          {sets.map((s, n) => (
            <li key={n}>
              <strong>{s.name || "Single garment"}</strong>:{" "}
              {s.members.map(({ g, i }, k) => <span key={i}>{k > 0 && " + "}{link(g, i)}</span>)}
              {[...new Set(s.members.map(({ g }) => g.colour).filter(Boolean))].length > 0 &&
                <span className="muted"> · {[...new Set(s.members.map(({ g }) => g.colour).filter(Boolean))].join(", ")}</span>}
            </li>
          ))}
        </ul>
      )}

      <h3 className="section">B. Product identification and C. Fabric analysis</h3>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead>
            <tr>
              <th>Garment</th>{hasSets && <th>Set</th>}<th>B. Product category</th><th>Colour</th><th>Block</th>
              <th>Fabric composition</th><th>Construction</th><th className="num">GSM</th><th>As specified in the tech pack</th>
            </tr>
          </thead>
          <tbody>
            {data.garments.map((g, i) => (
              <tr key={i}>
                <td>{link(g, i)}</td>
                {hasSets && <td>{g.set_name || <span className="muted">–</span>}</td>}
                <td>{value(g.product_category)}</td>
                <td>{g.colour || <span className="muted">–</span>}</td>
                <td className="small">{g.block || <span className="muted">–</span>}</td>
                <td>{value(g.fabric_composition)}</td>
                <td>{value(g.fabric_construction)}</td>
                <td className="num">{value(g.gsm)}</td>
                <td className="small muted">{asSpecified(g.name) || "–"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3 className="section">Design: plain, pattern or embroidery</h3>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead>
            <tr>
              <th>Garment</th><th>Design</th><th>Fabric classification</th><th>Shade</th><th>Embellishments</th>
              <th>Construction</th><th>Trims</th>
            </tr>
          </thead>
          <tbody>
            {data.garments.map((g, i) => (
              <tr key={i}>
                <td>{link(g, i)}</td>
                <td>{value(design(g))}</td>
                <td>{value(g.fabric_classification)}</td>
                <td>{g.fabric_classification === "Solid Dyed" || g.shade ? value(g.shade) : <span className="muted">–</span>}</td>
                <td>{g.embellishments.length ? <strong>{embellishmentText(g)}</strong> : <span className="muted">None</span>}</td>
                <td className="small">{[g.neck, g.opening, ...g.features].filter(Boolean).join(", ") || <span className="muted">–</span>}</td>
                <td className="small">{g.trims.join(", ") || <span className="muted">None</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {components.length > 0 && (
        <>
          <h3 className="section">Components: quantities, sizes and specifications</h3>
          <div style={{ overflowX: "auto" }}>
            <table>
              <thead>
                <tr><th>Garment</th><th>Kind</th><th>Item</th><th className="num">Qty / garment</th><th>Size</th><th>Specification</th></tr>
              </thead>
              <tbody>
                {components.map(({ g, i, c }, n) => (
                  <tr key={n}>
                    <td>{link(g, i)}</td><td>{c.kind || <span className="muted">–</span>}</td><td><strong>{c.item}</strong></td>
                    <td className="num">{value(c.quantity)}</td><td>{value(c.size)}</td>
                    <td className="small">{c.specification}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {aop.length > 0 && (
        <>
          <h3 className="section">D. AOP analysis (all-over prints and printed rib)</h3>
          <div style={{ overflowX: "auto" }}>
            <table>
              <thead>
                <tr>
                  <th>Garment</th><th className="num">Print colours (max 10)</th><th>Repeat size</th>
                  <th className="num">Coverage %</th><th>Ground colour</th><th>Technique</th>
                </tr>
              </thead>
              <tbody>
                {aop.map(({ g, i }) => (
                  <tr key={i}>
                    <td>{link(g, i)}</td>
                    <td className="num">
                      {value(g.aop_colours)}
                      {g.aop_colours != null && g.aop_colours > 10 && <span className="unset"> over 10</span>}
                    </td>
                    <td>{value(g.aop_repeat_size)}</td>
                    <td className="num">{value(g.aop_coverage_pct)}</td>
                    <td>{value(g.aop_ground_colour)}</td>
                    <td>{value(g.aop_technique)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}

const PATTERNED = [AOP, "Engineered Print", "Yarn Dyed Stripe", "Yarn Dyed Check", "Space Dyed", "Printed Rib"];

/** Plain or pattern (from the fabric classification), plus a placement print, embroidery or badge on top. */
function design(g: Garment): string {
  const parts: string[] = [];
  if (PATTERNED.includes(g.fabric_classification)) parts.push("Pattern");
  else if (g.fabric_classification) parts.push("Plain");
  if (g.embellishments.includes("Placement Print")) parts.push("Placement print");
  if (g.embellishments.some((e) => e === "Embroidery" || e === "Applique")) parts.push("Embroidery");
  if (g.embellishments.some((e) => e === "Badge" || e === "Patch")) parts.push("Badge / patch");
  return parts.join(" + ");
}

/** Embellishments with the detail that drives cost: embroidery type, print technique. */
function embellishmentText(g: Garment): string {
  return g.embellishments.map((e) =>
    (e === "Embroidery" || e === "Applique") && g.embroidery_type ? `${e} (${g.embroidery_type})`
      : e === "Placement Print" && g.print_technique ? `${e} (${g.print_technique})` : e).join(", ");
}

/** Tick boxes for a list field: the listed values, plus anything else the tech pack names (kept as written),
 *  plus a box to add another. */
function Chips({ values, listed, onChange }: { values: string[]; listed: string[]; onChange: (v: string[]) => void }) {
  const [extra, setExtra] = useState("");
  const all = [...listed, ...values.filter((v) => !listed.includes(v))];
  const add = () => {
    const v = extra.trim();
    if (v && !values.includes(v)) onChange([...values, v]);
    setExtra("");
  };
  return (
    <div className="chips">
      {all.map((o) => {
        const on = values.includes(o);
        return (
          <label key={o} className={`chip ${on ? "on" : ""} ${listed.includes(o) ? "" : "custom"}`} title={listed.includes(o) ? "" : "As written in the tech pack (not on the checklist)"}>
            <input type="checkbox" checked={on} onChange={() => onChange(on ? values.filter((x) => x !== o) : [...values, o])} />
            {o}
          </label>
        );
      })}
      <span className="chip-add">
        <input value={extra} placeholder="+ other" onChange={(e) => setExtra(e.target.value)}
               onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); add(); } }} onBlur={add} />
      </span>
    </div>
  );
}

/** Badges, buttons, tapes, elastics, labels...: one line each with quantity per garment, size and spec. */
function Components({ rows, kinds, onChange }: { rows: Component[]; kinds: string[]; onChange: (rows: Component[]) => void }) {
  const set = (i: number, patch: Partial<Component>) => onChange(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  return (
    <>
      {rows.length > 0 && (
        <div style={{ overflowX: "auto" }}>
          <table className="components">
            <thead>
              <tr><th>Kind</th><th>Item</th><th>Qty / garment</th><th>Size</th><th>Specification</th><th /></tr>
            </thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={i}>
                  <td>
                    <select value={r.kind} onChange={(e) => set(i, { kind: e.target.value })}>
                      <option value="">–</option>
                      {[...kinds, ...(r.kind && !kinds.includes(r.kind) ? [r.kind] : [])].map((k) => <option key={k}>{k}</option>)}
                    </select>
                  </td>
                  <td><input value={r.item} placeholder="e.g. Woven badge" onChange={(e) => set(i, { item: e.target.value })} /></td>
                  <td><input value={r.quantity} placeholder="e.g. 2" onChange={(e) => set(i, { quantity: e.target.value })} /></td>
                  <td><input value={r.size} placeholder="e.g. 2.5 x 2.5 cm" onChange={(e) => set(i, { size: e.target.value })} /></td>
                  <td><input value={r.specification} placeholder="material, technique, colour, position" onChange={(e) => set(i, { specification: e.target.value })} /></td>
                  <td><button className="link danger" onClick={() => onChange(rows.filter((_, j) => j !== i))}>Remove</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <button className="link" onClick={() => onChange([...rows, { ...BLANK_COMPONENT }])}>+ Add component</button>
    </>
  );
}

/** The garment as drawn in the tech pack: the area of the page the AI pointed to, with where it came from.
 *  Click it to open it full size. */
function GarmentPicture({ styleId, garment: g }: { styleId: number; garment: Garment }) {
  const [url, setUrl] = useState<string | null>(null);
  const [failed, setFailed] = useState<string | null>(null);
  const key = [g.picture_source, g.picture_member, g.picture_page, g.picture_box].join("|");
  useEffect(() => {
    let made: string | null = null;
    let live = true;
    setUrl(null);
    setFailed(null);
    api.garmentPictureUrl(styleId, g)
      .then((u) => { made = u; if (live) setUrl(u); else if (u) URL.revokeObjectURL(u); })
      .catch((e) => live && setFailed((e as Error).message));
    return () => { live = false; if (made) URL.revokeObjectURL(made); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [styleId, key]);
  if (!g.picture_source) return null;
  const file = (g.picture_member ? g.picture_member.split("/").pop() : g.picture_source.replace(/^\d+_/, "")) ?? "";
  return (
    <figure className="garment-picture">
      {url ? (
        <a href={url} target="_blank" rel="noreferrer" title="Open full size">
          <img src={url} alt={g.picture_caption || g.name} />
        </a>
      ) : (
        <div className="placeholder small muted">{failed ?? "Loading picture…"}</div>
      )}
      <figcaption className="small muted">
        <div>{file} · page {(g.picture_page ?? 0) + 1}</div>
        {g.picture_caption && <div>{g.picture_caption}</div>}
      </figcaption>
    </figure>
  );
}

/** Fabric composition, one fabric per line ("Body: 97% BCI Cotton / 3% Elastane", "Rib cuffs: 100% Cotton") when
 *  the garment is made of more than one fabric; stored as one text with the fabrics separated by "; ". */
function Composition({ value, listed, onChange }: { value: string; listed: string[]; onChange: (v: string) => void }) {
  const lines = value ? value.split("; ") : [];
  const asWritten = value !== "" && lines.length === 1 && listed.length > 0 && !listed.includes(value);
  return (
    <label className="field composition">Composition
      <textarea rows={Math.max(1, lines.length)} value={lines.join("\n")}
                placeholder="e.g. 100% Cotton, or one fabric per line: Body: 100% Cotton"
                className={asWritten ? "as-written" : ""}
                title={lines.length > 1 ? "The garment is made of more than one fabric: one per line, by part"
                  : asWritten ? "As written in the tech pack (not on the checklist)" : ""}
                onChange={(e) => onChange(e.target.value.split("\n").map((l) => l.trim()).filter(Boolean).join("; ")
                  + (e.target.value.endsWith("\n") ? "; " : ""))} />
      {lines.length > 1 && <span className="small muted">{lines.length} fabrics</span>}
    </label>
  );
}

function GarmentForm({ styleId, garment: g, opts, sets, onChange, onRemove }: {
  styleId: number; garment: Garment; opts: ProductDataOptions; sets: string[];
  onChange: (patch: Partial<Garment>) => void; onRemove?: () => void;
}) {
  const strict = opts.strict_fields ?? STRICT_DEFAULT;
  const text = (key: TextKey, label: string, placeholder = "") => (
    <label className="field">{label}<input value={g[key]} placeholder={placeholder} onChange={(e) => onChange({ [key]: e.target.value })} /></label>
  );
  /** A choice field. Fields that select rates take a listed value only; the others also take the tech pack's
   *  own wording (type it, or pick a suggestion). */
  const pick = (key: TextKey, label: string, list: string = key) => strict.includes(key) ? (
    <label className="field">{label}
      <select value={g[key]} onChange={(e) => onChange({ [key]: e.target.value })}>
        <option value="">–</option>
        {opts[list]?.map((o) => <option key={o}>{o}</option>)}
        {g[key] && !opts[list]?.includes(g[key]) && <option value={g[key]}>{g[key]} (not listed)</option>}
      </select>
    </label>
  ) : (
    <label className="field">{label}
      <input list={`dl-${list}`} value={g[key]} placeholder="choose or type"
             className={g[key] && opts[list] && !opts[list].includes(g[key]) ? "as-written" : ""}
             title={g[key] && opts[list] && !opts[list].includes(g[key]) ? "As written in the tech pack (not on the checklist)" : ""}
             onChange={(e) => onChange({ [key]: e.target.value })} />
      <datalist id={`dl-${list}`}>{opts[list]?.map((o) => <option key={o} value={o} />)}</datalist>
    </label>
  );
  const number = (key: NumKey, label: string) => (
    <label className="field">{label}<NumInput value={g[key]} onChange={(v) => onChange({ [key]: v || null })} /></label>
  );
  const chips = (key: ListKey, list: string = key) => (
    <Chips values={g[key]} listed={opts[list] ?? []} onChange={(v) => onChange({ [key]: v })} />
  );
  const printed = g.embellishments.includes("Placement Print");
  const embroidered = g.embellishments.some((e) => e === "Embroidery" || e === "Applique");
  const both = g.trims.filter((t) => g.embellishments.some((e) => e.toLowerCase() === t.toLowerCase()));

  return (
    <section className="card">
      <div className="row">
        <h2 style={{ margin: 0 }}>Garment</h2>
        <span className="spacer" />
        {onRemove && <button className="link danger" onClick={onRemove}>Remove garment</button>}
      </div>
      <div className="garment-head">
        <GarmentPicture styleId={styleId} garment={g} />
        <div className="form-grid">
          {text("name", "Tech pack label", "e.g. BS1")}
          {pick("product_category", "B. Product category")}
          <label className="field">Set in the pack
            <input list="dl-sets" value={g.set_name} placeholder="e.g. Set 1 (blank if single)" onChange={(e) => onChange({ set_name: e.target.value })} />
            <datalist id="dl-sets">{sets.map((s) => <option key={s} value={s} />)}</datalist>
          </label>
          {text("colour", "Colour", "e.g. Tofu 11-4801 TCX")}
          {text("block", "Block / fit", "e.g. UH-BOTTOMS-04 OVERSIZED")}
        </div>
      </div>

      <h3 className="section">C. Fabric (composition lists every fabric of the garment; main body first)</h3>
      <div className="form-grid">
        <Composition value={g.fabric_composition} listed={opts.fabric_composition ?? []}
                     onChange={(v) => onChange({ fabric_composition: v })} />
        {pick("fabric_construction", "Construction")}
        {text("gsm", "GSM", "e.g. 180 or 280-300")}
        {text("yarn_count", "Yarn count", "e.g. 30s combed")}
        {pick("fabric_classification", "Classification")}
        {g.fabric_classification === "Solid Dyed" && pick("shade", "Solid shade")}
      </div>

      {g.fabric_classification === AOP && (
        <>
          <h3 className="section">D. AOP</h3>
          <div className="form-grid">
            {number("aop_colours", "Print colours (max 10)")}
            {text("aop_repeat_size", "Repeat size")}
            {number("aop_coverage_pct", "Coverage %")}
            {text("aop_ground_colour", "Ground colour")}
            {pick("aop_technique", "Technique")}
          </div>
        </>
      )}
      {YARN_DYED.includes(g.fabric_classification) && (
        <>
          <h3 className="section">D. Yarn dyed</h3>
          <div className="form-grid">
            {number("yarn_colours", "Yarn colours")}
            {text("stripe_width", "Stripe width")}
            {pick("stripe_repeat", "Stripe repeat")}
          </div>
        </>
      )}

      <h3 className="section">E. Special finishes</h3>
      {chips("finishes")}

      <h3 className="section">F. Construction</h3>
      <div className="form-grid">
        {pick("neck", "Neck")}
        {pick("opening", "Opening")}
      </div>
      {chips("features")}

      <h3 className="section">G. Embellishment</h3>
      {chips("embellishments")}
      {printed && (
        <div className="form-grid" style={{ marginTop: 10 }}>
          {pick("print_technique", "Placement print technique")}
          {text("print_size", "Width × height", "e.g. 8 × 6 cm")}
          {number("print_colours", "Colours")}
          {text("print_position", "Position")}
          {text("print_coverage", "Coverage area")}
        </div>
      )}
      {embroidered && (
        <div className="form-grid" style={{ marginTop: 10 }}>
          {pick("embroidery_type", "Embroidery type")}
          {number("embroidery_stitch_count", "Stitch count")}
          {text("embroidery_size", "Size")}
          {number("embroidery_colours", "Colours")}
        </div>
      )}

      <h3 className="section">H. Trims and accessories</h3>
      {chips("trims")}
      {both.length > 0 && (
        <div className="notice small" style={{ marginTop: 8 }}>
          {both.join(", ")} is ticked under both embellishment and trims. Keep it in one, so it is costed once.
        </div>
      )}

      <h3 className="section">Components: quantity, size and specification</h3>
      <div className="small muted" style={{ marginBottom: 6 }}>
        One line per badge, button, snap, tape, elastic, label or other part, with its quantity per garment.
      </div>
      <Components rows={g.components} kinds={opts.component_kind ?? []} onChange={(rows) => onChange({ components: rows })} />

      <label className="field" style={{ marginTop: 12 }}>Notes (instructions that affect cost)
        <textarea rows={2} value={g.notes} onChange={(e) => onChange({ notes: e.target.value })} />
      </label>
    </section>
  );
}