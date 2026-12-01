import { useState } from "react";

import {
  api, BLANK_GARMENT, type Garment, type ProductData, type ProductDataOptions, type Style, type TechPackExtract,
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
  const [data, setData] = useState<ProductData>(style.product_data ?? { pack_type: "", garments: [{ ...BLANK_GARMENT, name: "G1" }] });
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
      setData({ ...result.product_data, garments: result.product_data.garments.length ? result.product_data.garments : data.garments });
      setOpen(0);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setReading(false);
    }
  }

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
            <select value={data.pack_type} onChange={(e) => setData({ ...data, pack_type: e.target.value })}>
              <option value="">Choose…</option>
              {opts.pack_type?.map((o) => <option key={o}>{o}</option>)}
            </select>
          </label>
          <label className="field">Customer style no.<input value={data.style_no ?? ""} onChange={(e) => setData({ ...data, style_no: e.target.value })} /></label>
          <label className="field">Customer season<input value={data.customer_season ?? ""} onChange={(e) => setData({ ...data, customer_season: e.target.value })} /></label>
          <label className="field">Country of origin<input value={data.country_of_origin ?? ""} onChange={(e) => setData({ ...data, country_of_origin: e.target.value })} /></label>
        </div>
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
                      <td className="num">{l.gsm ?? ""}</td><td>{l.colour_code} {l.colour_name}</td>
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
        <GarmentForm key={open} garment={data.garments[open]} opts={opts} onChange={(patch) => setGarment(open, patch)}
                     onRemove={data.garments.length > 1 ? () => {
                       setData({ ...data, garments: data.garments.filter((_, j) => j !== open) });
                       setOpen(0);
                     } : undefined} />
      )}

      <div className="row" style={{ marginBottom: 16 }}>
        <button className="primary" disabled={saving} onClick={save}>Save product data</button>
        <span className="muted small">Saving checks what is still missing and finds similar existing products.</span>
      </div>
    </div>
  );
}

/**
 * The package classification at a glance (checklist A–C): the pack type, then per garment its product category
 * and fabric (composition, construction, GSM), with the fabric as the tech pack writes it ("as specified").
 * Read-only: values are edited in the garment form.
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
      seen.add([l.composition, l.construction, l.gsm && `${l.gsm} GSM`].filter(Boolean).join(", "));
    }
    return [...seen].filter(Boolean).join("; ");
  };
  const aop = data.garments.map((g, i) => ({ g, i })).filter(({ g }) => g.fabric_classification === AOP || g.fabric_classification === "Printed Rib");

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
        <span className="muted"> · {data.garments.length} garment{data.garments.length === 1 ? "" : "s"} in the pack</span>
      </div>

      <h3 className="section">B. Product identification and C. Fabric analysis</h3>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead>
            <tr>
              <th>Garment</th><th>B. Product category</th><th>Fabric composition</th><th>Construction</th>
              <th className="num">GSM</th><th>As specified in the tech pack</th>
            </tr>
          </thead>
          <tbody>
            {data.garments.map((g, i) => (
              <tr key={i}>
                <td><button className="link" onClick={() => onOpen(i)} title="Open this garment's details">{g.name || `Garment ${i + 1}`}</button></td>
                <td>{value(g.product_category)}</td>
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
            </tr>
          </thead>
          <tbody>
            {data.garments.map((g, i) => (
              <tr key={i}>
                <td><button className="link" onClick={() => onOpen(i)}>{g.name || `Garment ${i + 1}`}</button></td>
                <td>{value(design(g))}</td>
                <td>{value(g.fabric_classification)}</td>
                <td>{g.fabric_classification === "Solid Dyed" || g.shade ? value(g.shade) : <span className="muted">–</span>}</td>
                <td>{g.embellishments.length ? <strong>{embellishmentText(g)}</strong> : <span className="muted">None</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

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
                    <td><button className="link" onClick={() => onOpen(i)}>{g.name || `Garment ${i + 1}`}</button></td>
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

/** Plain or pattern (from the fabric classification), plus a placement print or embroidery on top. */
function design(g: Garment): string {
  const parts: string[] = [];
  if (PATTERNED.includes(g.fabric_classification)) parts.push("Pattern");
  else if (g.fabric_classification) parts.push("Plain");
  if (g.embellishments.includes("Placement Print")) parts.push("Placement print");
  if (g.embellishments.some((e) => e === "Embroidery" || e === "Applique")) parts.push("Embroidery");
  return parts.join(" + ");
}

/** Embellishments with the detail that drives cost: embroidery type, print technique. */
function embellishmentText(g: Garment): string {
  return g.embellishments.map((e) =>
    (e === "Embroidery" || e === "Applique") && g.embroidery_type ? `${e} (${g.embroidery_type})`
      : e === "Placement Print" && g.print_technique ? `${e} (${g.print_technique})` : e).join(", ");
}

function GarmentForm({ garment: g, opts, onChange, onRemove }: {
  garment: Garment; opts: ProductDataOptions; onChange: (patch: Partial<Garment>) => void; onRemove?: () => void;
}) {
  const text = (key: TextKey, label: string, placeholder = "") => (
    <label className="field">{label}<input value={g[key]} placeholder={placeholder} onChange={(e) => onChange({ [key]: e.target.value })} /></label>
  );
  const pick = (key: TextKey, label: string, list = key) => (
    <label className="field">{label}
      <select value={g[key]} onChange={(e) => onChange({ [key]: e.target.value })}>
        <option value="">–</option>
        {opts[list]?.map((o) => <option key={o}>{o}</option>)}
      </select>
    </label>
  );
  const number = (key: NumKey, label: string) => (
    <label className="field">{label}<NumInput value={g[key]} onChange={(v) => onChange({ [key]: v || null })} /></label>
  );
  const chips = (key: ListKey, list = key) => (
    <div className="chips">
      {opts[list]?.map((o) => {
        const on = g[key].includes(o);
        return (
          <label key={o} className={`chip ${on ? "on" : ""}`}>
            <input type="checkbox" checked={on} onChange={() => onChange({ [key]: on ? g[key].filter((x) => x !== o) : [...g[key], o] })} />
            {o}
          </label>
        );
      })}
    </div>
  );
  const printed = g.embellishments.includes("Placement Print");
  const embroidered = g.embellishments.some((e) => e === "Embroidery" || e === "Applique");

  return (
    <section className="card">
      <div className="row">
        <h2 style={{ margin: 0 }}>Garment</h2>
        <span className="spacer" />
        {onRemove && <button className="link danger" onClick={onRemove}>Remove garment</button>}
      </div>
      <div className="form-grid" style={{ marginTop: 10 }}>
        {text("name", "Tech pack label", "e.g. BS1")}
        {pick("product_category", "B. Product category")}
      </div>

      <h3 className="section">C. Fabric</h3>
      <div className="form-grid">
        {pick("fabric_composition", "Composition")}
        {pick("fabric_construction", "Construction")}
        {number("gsm", "GSM")}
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
    </section>
  );
}
