import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  api, type CostingInput, type CostingResult, type CpmRate, type CurrencyRate, type FabricLine, type MaterialLine,
  type OperationLine, type ShadeRate, type Style, type Terms, type Trim,
} from "../api";
import { fmtInr } from "../format";
import { useLoad } from "../hooks";
import CostSheet, { type DisplayCurrency } from "./CostSheet";
import FabricRateDialog from "./FabricRateDialog";
import NumInput from "./NumInput";

export const EMPTY_INPUTS: CostingInput = {
  fabrics: [{ description: "", consumption_kg: 0, rate_per_kg: 0 }],
  fabric_wastage_pct: 5.5,
  trims: [],
  packing: [],
  sam: [{ article: "", sam: 0 }],
  operations: [],
  cpm: 0,
  applique_emb: 0,
  print: 0,
  testing: 0,
  cmt_special: 0,
  misc: 0,
  quoted_price_fc: null,
};

const TERM_FIELDS: [keyof Terms, string][] = [
  ["overhead_pct", "Overheads %"], ["profit_pct", "Profit %"], ["freight_pct", "India freight %"],
  ["commission_pct", "Commission %"], ["trade_discount_pct", "Trade discount %"], ["retro_discount_pct", "Retro discount %"],
  ["admin_pct", "Admin %"], ["handling_india_pct", "Handling (India) %"], ["overseas_handling_pct", "Overseas handling %"],
];

/** Shade master code for a solid shade named in the product data. */
const SHADE_CODE: Record<string, string> = {
  "White (Bleached)": "WHITE", "Light Shade": "LIGHT", "Medium Shade": "MEDIUM", "Dark Shade": "DARK", "Extra Dark Shade": "EXTRA_DARK",
};

const shadeLabel = (s: ShadeRate) => (s.treatment === "bleaching" ? "White (bleach)" : s.shade[0].toUpperCase() + s.shade.slice(1));

/** The currency master's rate for the season, else the newest rate for that currency. */
export function displayRate(rates: CurrencyRate[] | null, code: string, season: string): DisplayCurrency | null {
  const all = rates?.filter((r) => r.code === code) ?? [];
  const rate = all.find((r) => r.season === season) ?? all[0];
  return rate ? { code, inrPerUnit: rate.inr_per_unit } : null;
}

interface Props {
  style: Style;
  inputs: CostingInput;
  onChange: (inputs: CostingInput) => void;
  onSaved: () => void;
  /** What "fetch prices from masters" changed when this costing was taken from an existing product. */
  priceChanges?: string[];
}

export default function CostingEditor({ style, inputs, onChange, onSaved, priceChanges = [] }: Props) {
  const baseId = inputs.base_style_id ?? null;
  const baseLog = useLoad(() => (baseId ? api.priceLog(baseId) : Promise.resolve(null)), [baseId]);
  const baseStyle = useLoad(() => (baseId ? api.style(baseId) : Promise.resolve(null)), [baseId]);
  const baseCosting = baseLog.data?.find((c) => c.revision === inputs.base_revision) ?? null;
  const [reason, setReason] = useState("");
  const [changes, setChanges] = useState<string[]>(priceChanges);
  useEffect(() => setChanges(priceChanges), [priceChanges]);
  const trims = useLoad(() => api.masterList<Trim>("/trims"), []);
  const cpmRates = useLoad(() => api.masterList<CpmRate>("/cpm-rates"), []);
  const terms = useLoad(() => api.terms(style.customer_id), [style.customer_id]);
  const shades = useLoad(() => api.masterList<ShadeRate>("/shade-rates"), []);
  const currencies = useLoad(() => api.masterList<CurrencyRate>("/currency-rates"), []);
  const [showIn, setShowIn] = useState("");
  const [result, setResult] = useState<CostingResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [rateDialogFor, setRateDialogFor] = useState<number | null>(null);
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);

  const set = (patch: Partial<CostingInput>) => onChange({ ...inputs, ...patch });
  // A reopened revision keeps the terms version it was saved with.
  const currentTerms = terms.data?.find((t) => t.id === inputs.terms_id) ?? terms.data?.[0];

  useEffect(() => {
    const t = setTimeout(() => {
      api.previewCosting(style.id, inputs)
        .then((r) => { setResult(r); setError(null); })
        .catch((e: Error) => setError(e.message));
    }, 300);
    return () => clearTimeout(t);
  }, [style.id, inputs]);

  async function save() {
    setSaving(true);
    try {
      await api.saveCosting(style.id, inputs, note, reason);
      setNote("");
      setReason("");
      onSaved();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  const operations = inputs.operations ?? [];
  const shadeRate = (code?: string | null) => shades.data?.find((sh) => sh.code === code)?.rate_per_kg ?? 0;
  const rateOf = (f: FabricLine) => (f.shade_code ? (f.base_rate_per_kg ?? f.rate_per_kg) + shadeRate(f.shade_code) : f.rate_per_kg);
  const opCost = (op: OperationLine) => op.cost ?? op.standard_minutes * inputs.cpm;
  const fabricTotal = inputs.fabrics.reduce((s, f) => s + f.consumption_kg * rateOf(f), 0);
  const cmt = operations.length
    ? operations.reduce((s, op) => s + opCost(op), 0)
    : inputs.sam.reduce((s, l) => s + l.sam, 0) * inputs.cpm;
  const currencyCodes = [...new Set(currencies.data?.map((c) => c.code))].filter((c) => c !== style.customer.currency && c !== "INR");

  const roundOff = result?.lines.find((l) => l.key === "round_off")?.amount ?? 0;
  const costChanged = Math.abs(roundOff) > 0.005;

  async function fetchPrices() {
    try {
      const r = await api.reprice(style.id, inputs);
      onChange(r.inputs);
      setChanges(r.changes.length ? r.changes : ["Prices already match the masters"]);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  const techPackLines = style.product_data?.fabric_lines ?? [];

  /** One fabric line per tech pack fabric, with the garment's shade; consumption and base rate are still to enter. */
  function fillFromTechPack() {
    const hasWork = inputs.fabrics.some((f) => f.description || f.consumption_kg);
    if (hasWork && !window.confirm("Replace the fabric lines with the tech pack's fabrics?")) return;
    const garments = style.product_data?.garments ?? [];
    set({
      fabrics: techPackLines.map((l) => {
        const g = garments.find((x) => x.name === l.garment);
        const shade = g?.fabric_classification === "Solid Dyed" ? SHADE_CODE[g.shade] ?? null : null;
        const print = l.print_reference ? ` · print ${l.print_reference} ${l.print_technique}` : "";
        return {
          description: `${l.garment} ${l.part} – ${l.composition} ${l.construction} ${l.gsm ?? ""} GSM ${l.colour_name}${print}`.replace(/\s+/g, " ").trim(),
          component: l.part, consumption_kg: 0, rate_per_kg: 0, base_rate_per_kg: shade ? 0 : null, shade_code: shade,
        };
      }),
    });
  }

  async function fillFromBlock() {
    if (!style.block) return;
    const hasWork = inputs.fabrics.some((f) => f.description || f.consumption_kg) || operations.length > 0;
    if (hasWork && !window.confirm("Replace the fabric lines and operations with the block's BOM and operations template?")) return;
    try {
      const block = await api.block(style.block.id);
      set({
        fabrics: block.components.map((c) => ({
          description: c.fabric ? `${c.component} – ${c.fabric}` : c.component, component: c.component,
          consumption_kg: c.consumption_g / 1000, rate_per_kg: 0,
        })),
        operations: block.operations.map((o) => ({ operation: o.operation, standard_minutes: o.standard_minutes, cost: o.cost })),
      });
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <div className="grid-2">
      <div>
        {baseId && (
          <div className="notice">
            <div className="row">
              <span>
                Based on <Link to={`/styles/${baseId}`}><strong>{baseStyle.data?.fsb_ref ?? "the matched product"}</strong></Link>
                {baseCosting && ` revision ${baseCosting.revision}`}
                {baseStyle.data && <span className="muted"> ({baseStyle.data.customer.name} · {baseStyle.data.pack_description})</span>}.
                {" "}Old and proposed costs are shown side by side.
              </span>
              <span className="spacer" />
              <button type="button" onClick={fetchPrices}>Fetch prices from masters</button>
            </div>
            {changes.length > 0 && <ul className="small" style={{ margin: "6px 0 0" }}>{changes.map((c) => <li key={c}>{c}</li>)}</ul>}
          </div>
        )}
        {techPackLines.length > 0 && (
          <div className="notice row">
            <span>The tech pack lists <strong>{techPackLines.length}</strong> fabric line(s).</span>
            <span className="spacer" />
            <button type="button" onClick={fillFromTechPack}>Fill fabric lines from tech pack</button>
          </div>
        )}
        {style.block && (
          <div className="notice row">
            <span>Block <strong>{style.block.block_no}</strong> · {style.block.description}</span>
            <span className="spacer" />
            <button type="button" onClick={fillFromBlock}>Fill fabric and operations from block</button>
          </div>
        )}

        {/* Fabrics */}
        <section className="card">
          <div className="row"><h2>Fabric</h2><span className="spacer" /><span className="muted">{fmtInr(fabricTotal)} before wastage</span></div>
          <table className="edit">
            <thead>
              <tr>
                <th>Fabric</th><th className="num">Consumption (kg)</th><th className="num">Base rate / kg</th><th>Shade</th>
                <th className="num">Rate / kg</th><th /><th className="num">Amount</th><th />
              </tr>
            </thead>
            <tbody>
              {inputs.fabrics.map((f, i) => {
                const update = (patch: Partial<typeof f>) =>
                  set({ fabrics: inputs.fabrics.map((x, j) => (j === i ? { ...x, ...patch } : x)) });
                const base = f.shade_code ? f.base_rate_per_kg ?? f.rate_per_kg : f.rate_per_kg;
                return (
                  <tr key={i}>
                    <td><input value={f.description} placeholder="e.g. 1x1 rib 95/5 OCS 210 gsm" onChange={(e) => update({ description: e.target.value })} /></td>
                    <td className="w-num"><NumInput value={f.consumption_kg} onChange={(v) => update({ consumption_kg: v })} /></td>
                    <td className="w-num">
                      <NumInput value={base} onChange={(v) => update(f.shade_code ? { base_rate_per_kg: v } : { rate_per_kg: v })} />
                    </td>
                    <td>
                      <select value={f.shade_code ?? ""} onChange={(e) => {
                        const code = e.target.value || null;
                        update(code ? { shade_code: code, base_rate_per_kg: base } : { shade_code: null, rate_per_kg: base, base_rate_per_kg: null });
                      }}>
                        <option value="">As priced</option>
                        {shades.data?.map((sh) => <option key={sh.code} value={sh.code}>{shadeLabel(sh)} +{sh.rate_per_kg}</option>)}
                      </select>
                    </td>
                    <td className="num">{fmtInr(rateOf(f))}</td>
                    <td><button type="button" className="link" onClick={() => setRateDialogFor(i)}>Calculate</button></td>
                    <td className="num">{fmtInr(f.consumption_kg * rateOf(f))}</td>
                    <td><button type="button" className="icon" title="Remove" onClick={() => set({ fabrics: inputs.fabrics.filter((_, j) => j !== i) })}>✕</button></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <div className="row" style={{ marginTop: 10 }}>
            <button type="button" onClick={() => set({ fabrics: [...inputs.fabrics, { description: "", consumption_kg: 0, rate_per_kg: 0 }] })}>Add fabric</button>
            <span className="spacer" />
            <label className="field" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              Fabric wastage %
              <NumInput style={{ width: 80 }} value={inputs.fabric_wastage_pct} onChange={(v) => set({ fabric_wastage_pct: v })} />
            </label>
          </div>
          <p className="muted small" style={{ marginBottom: 0 }}>
            Consumption per pack in kg (18 g = 0.018). With a shade, the rate is the base rate plus that shade's
            bleaching or dyeing rate, so changing the shade reprices the fabric.
          </p>
        </section>

        <MaterialSection title="Sewing trims" lines={inputs.trims} master={trims.data?.filter((t) => t.category === "sewing") ?? []}
                         onChange={(trims) => set({ trims })} />
        <MaterialSection title="Packing" lines={inputs.packing} master={trims.data?.filter((t) => t.category === "packing") ?? []}
                         onChange={(packing) => set({ packing })} />

        {/* Labour */}
        <section className="card">
          <div className="row"><h2>Labour (CMT)</h2><span className="spacer" /><span className="muted">{fmtInr(cmt)}</span></div>
          {operations.length > 0 ? (
            <table className="edit">
              <thead><tr><th>Operation</th><th className="num">Std minutes</th><th className="num">Fixed cost</th><th className="num">Cost</th><th /></tr></thead>
              <tbody>
                {operations.map((op, i) => {
                  const update = (patch: Partial<typeof op>) => set({ operations: operations.map((x, j) => (j === i ? { ...x, ...patch } : x)) });
                  return (
                    <tr key={i}>
                      <td><input value={op.operation} onChange={(e) => update({ operation: e.target.value })} /></td>
                      <td className="w-num"><NumInput value={op.standard_minutes} onChange={(v) => update({ standard_minutes: v })} /></td>
                      <td className="w-num"><NumInput value={op.cost} placeholder="× CPM" onChange={(v) => update({ cost: v || null })} /></td>
                      <td className="num">{fmtInr(opCost(op))}</td>
                      <td><button type="button" className="icon" title="Remove" onClick={() => set({ operations: operations.filter((_, j) => j !== i) })}>✕</button></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          ) : (
            <table className="edit">
              <thead><tr><th>Article</th><th className="num">SAM (min)</th><th /></tr></thead>
              <tbody>
                {inputs.sam.map((l, i) => {
                  const update = (patch: Partial<typeof l>) => set({ sam: inputs.sam.map((x, j) => (j === i ? { ...x, ...patch } : x)) });
                  return (
                    <tr key={i}>
                      <td><input value={l.article} placeholder="e.g. Wrap body" onChange={(e) => update({ article: e.target.value })} /></td>
                      <td className="w-num"><NumInput value={l.sam} onChange={(v) => update({ sam: v })} /></td>
                      <td><button type="button" className="icon" title="Remove" onClick={() => set({ sam: inputs.sam.filter((_, j) => j !== i) })}>✕</button></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
          <div className="row" style={{ marginTop: 10 }}>
            {operations.length > 0 ? (
              <>
                <button type="button" onClick={() => set({ operations: [...operations, { operation: "", standard_minutes: 0, cost: null }] })}>Add operation</button>
                <button type="button" className="link" onClick={() => set({ operations: [] })}>Use SAM lines instead</button>
              </>
            ) : (
              <>
                <button type="button" onClick={() => set({ sam: [...inputs.sam, { article: "", sam: 0 }] })}>Add article</button>
                <button type="button" className="link" onClick={() => set({ operations: [{ operation: "", standard_minutes: 0, cost: null }] })}>Cost by operation instead</button>
              </>
            )}
            <span className="spacer" />
            <select value={inputs.cpm_rate_id ?? ""} onChange={(e) => {
              const rate = cpmRates.data?.find((r) => r.id === Number(e.target.value));
              set({ cpm_rate_id: rate?.id ?? null, cpm: rate?.cpm ?? inputs.cpm });
            }}>
              <option value="">CPM from master…</option>
              {cpmRates.data?.map((r) => <option key={r.id} value={r.id}>{r.product_category} · {r.cpm}</option>)}
            </select>
            <label className="field" style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              CPM (INR/min)
              <NumInput style={{ width: 80 }} value={inputs.cpm} onChange={(v) => set({ cpm: v, cpm_rate_id: null })} />
            </label>
          </div>
          {operations.length > 0 && <p className="muted small" style={{ marginBottom: 0 }}>Each operation costs its fixed cost, or standard minutes × CPM when blank.</p>}
        </section>

        {/* Other */}
        <section className="card">
          <h2>Other costs (INR per pack)</h2>
          <div className="form-grid">
            {([["applique_emb", "Applique / embroidery"], ["print", "Print"], ["testing", "Testing"],
               ["cmt_special", "CMT (special)"], ["misc", "Misc"]] as const).map(([k, label]) => (
              <label key={k} className="field">{label}<NumInput value={inputs[k]} onChange={(v) => set({ [k]: v })} /></label>
            ))}
          </div>
        </section>

        {/* Commercial */}
        <section className="card">
          <div className="row">
            <h2>Commercial terms</h2><span className="spacer" />
            <label className="row small">
              <input type="checkbox" checked={!!inputs.terms}
                     onChange={(e) => set({ terms: e.target.checked && currentTerms ? { ...currentTerms } : null })} />
              Override for this costing
            </label>
          </div>
          {!currentTerms && !inputs.terms && <div className="notice">No terms are set up for {style.customer.name}. Add them under Master data.</div>}
          {(inputs.terms ?? currentTerms) && (() => {
            const t = (inputs.terms ?? currentTerms)!;
            const editable = !!inputs.terms;
            const update = (patch: Partial<Terms>) => set({ terms: { ...t, ...patch } });
            return (
              <>
                {!editable && currentTerms && (
                  <p className="muted small" style={{ marginTop: -4 }}>
                    {style.customer.name} terms v{currentTerms.version}, effective {currentTerms.effective_from}
                  </p>
                )}
                <div className="form-grid">
                  <label className="field">Basis
                    <select value={t.basis} disabled={!editable} onChange={(e) => update({ basis: e.target.value as Terms["basis"] })}>
                      <option value="markup">Markup on cost</option>
                      <option value="margin">Margin on price</option>
                    </select>
                  </label>
                  <label className="field">FX (INR per {style.customer.currency})
                    <NumInput value={t.fx_rate} disabled={!editable} onChange={(v) => update({ fx_rate: v })} />
                  </label>
                  {TERM_FIELDS.map(([k, label]) => (
                    <label key={k} className="field">{label}
                      <NumInput value={t[k] as number} disabled={!editable} onChange={(v) => update({ [k]: v })} />
                    </label>
                  ))}
                </div>
              </>
            );
          })()}
          <div className="form-grid" style={{ marginTop: 14 }}>
            <label className="field">Revised price ({style.customer.currency}) — optional
              <NumInput value={inputs.quoted_price_fc} placeholder="overrides the proposed cost"
                        onChange={(v) => set({ quoted_price_fc: v || null })} />
            </label>
          </div>
        </section>
      </div>

      <aside className="sticky">
        <div className="card">
          <h2>Cost sheet</h2>
          {error && <div className="error">{error}</div>}
          {currencyCodes.length > 0 && (
            <label className="row small muted" style={{ marginBottom: 8 }}>
              Also show in
              <select value={showIn} onChange={(e) => setShowIn(e.target.value)}>
                <option value="">–</option>
                {currencyCodes.map((c) => <option key={c}>{c}</option>)}
              </select>
            </label>
          )}
          {result
            ? <CostSheet result={result} currency={style.customer.currency} display={showIn ? displayRate(currencies.data, showIn, style.season) : null}
                         previous={baseCosting ? { label: `rev ${baseCosting.revision}`, result: baseCosting.result } : null} />
            : !error && <div className="empty">Calculating…</div>}
          {costChanged && (
            <label className="field" style={{ marginTop: 14 }}>Reason for changing the proposed cost (required)
              <input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. buyer target price, fabric from stock" />
            </label>
          )}
          <div className="row" style={{ marginTop: 10 }}>
            <input style={{ flex: 1 }} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Revision note (e.g. buyer counter)" />
            <button className="primary" disabled={!result || saving || (costChanged && !reason.trim())} onClick={save}>
              {costChanged ? "Save revised cost" : "Confirm and save"}
            </button>
          </div>
        </div>
      </aside>

      {rateDialogFor != null && (
        <FabricRateDialog
          initialTemplateId={inputs.fabrics[rateDialogFor]?.process_template_id}
          onClose={() => setRateDialogFor(null)}
          onApply={(rate, templateId) => {
            set({ fabrics: inputs.fabrics.map((f, j) => (j === rateDialogFor
              ? { ...f, ...(f.shade_code ? { base_rate_per_kg: rate } : { rate_per_kg: rate }), process_template_id: templateId }
              : f)) });
            setRateDialogFor(null);
          }}
        />
      )}
    </div>
  );
}

function MaterialSection({ title, lines, master, onChange }: {
  title: string; lines: MaterialLine[]; master: Trim[]; onChange: (lines: MaterialLine[]) => void;
}) {
  const total = lines.reduce((s, l) => s + (l.consumption / (1 - l.wastage_pct / 100)) * l.rate, 0);
  const update = (i: number, patch: Partial<MaterialLine>) => onChange(lines.map((x, j) => (j === i ? { ...x, ...patch } : x)));
  return (
    <section className="card">
      <div className="row"><h2>{title}</h2><span className="spacer" /><span className="muted">{fmtInr(total)}</span></div>
      {lines.length > 0 && (
        <table className="edit">
          <thead>
            <tr><th>Item</th><th className="num">Consumption</th><th className="num">Rate</th><th className="num">Wastage %</th><th className="num">Amount</th><th /></tr>
          </thead>
          <tbody>
            {lines.map((l, i) => (
              <tr key={i}>
                <td><input value={l.description} onChange={(e) => update(i, { description: e.target.value })} /></td>
                <td className="w-num"><NumInput value={l.consumption} onChange={(v) => update(i, { consumption: v })} /></td>
                <td className="w-num"><NumInput value={l.rate} onChange={(v) => update(i, { rate: v })} /></td>
                <td className="w-num"><NumInput value={l.wastage_pct} onChange={(v) => update(i, { wastage_pct: v })} /></td>
                <td className="num">{fmtInr((l.consumption / (1 - l.wastage_pct / 100)) * l.rate)}</td>
                <td><button type="button" className="icon" title="Remove" onClick={() => onChange(lines.filter((_, j) => j !== i))}>✕</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="row" style={{ marginTop: lines.length ? 10 : 0 }}>
        <button type="button" onClick={() => onChange([...lines, { description: "", consumption: 1, rate: 0, wastage_pct: 0 }])}>Add line</button>
        {master.length > 0 && (
          <select value="" onChange={(e) => {
            const t = master.find((m) => m.id === Number(e.target.value));
            if (t) onChange([...lines, { description: `${t.group} – ${t.description}`, consumption: 1, rate: t.rate, wastage_pct: t.wastage_pct, trim_id: t.id }]);
          }}>
            <option value="">Add from trims master…</option>
            {master.map((t) => <option key={t.id} value={t.id}>{t.group} – {t.description} ({t.rate}/{t.uom})</option>)}
          </select>
        )}
      </div>
    </section>
  );
}
