import { useState } from "react";

import { api, BLOCK_ATTRIBUTES, type Block, type BlockIn } from "../api";
import BlockImage from "../components/BlockImage";
import NumInput from "../components/NumInput";
import { useLoad } from "../hooks";
import { useUser } from "../user";

const BLANK: BlockIn = {
  block_no: "", description: "", product_category: "", collar: "", sleeve: "", placket: "", construction: "",
  embellishment: "", note: "", components: [], operations: [],
};

/** Block master: each block's garment attributes, BOM components with standard consumption, and operations. */
export default function BlocksPage() {
  const isAdmin = useUser().user.role === "admin";
  const [query, setQuery] = useState("");
  const blocks = useLoad(() => api.blocks(query), [query]);
  const [open, setOpen] = useState<Block | null>(null);
  const [form, setForm] = useState<{ id: number | null; value: BlockIn } | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function addImage(file: File | undefined) {
    if (!open || !file) return;
    try {
      const updated = await api.uploadBlockImage(open.id, file);
      setOpen(updated);
      blocks.reload();
      setError(null);
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Block master</h1>
          <div className="sub">
            Garment blocks with the attributes used to identify them, their BOM and standard consumption, and their
            operations template. Loaded from the ERP extract; the SMP- blocks are samples for development.
          </div>
        </div>
        {isAdmin && !form && <button className="primary" onClick={() => setForm({ id: null, value: { ...BLANK } })}>Add block</button>}
      </div>

      {form && (
        <BlockForm initial={form.value} isNew={form.id == null} onCancel={() => setForm(null)}
                   onSave={async (value) => {
                     const saved = form.id == null ? await api.createBlock(value) : await api.updateBlock(form.id, value);
                     setForm(null);
                     setOpen(saved);
                     blocks.reload();
                   }} />
      )}

      <div className="card flush">
        <div className="row" style={{ padding: 10 }}>
          <input placeholder="Search block number, description or category…" value={query}
                 onChange={(e) => setQuery(e.target.value)} style={{ width: 320 }} />
        </div>
        {blocks.error && <div className="error">{blocks.error}</div>}
        {blocks.data?.length === 0 && <div className="empty">No blocks found.</div>}
        {!!blocks.data?.length && (
          <table>
            <thead>
              <tr>
                <th /><th>Block</th><th>Description</th>
                {BLOCK_ATTRIBUTES.map(([k, label]) => <th key={k}>{label}</th>)}
                <th className="num">Fabric (g)</th><th className="num">Minutes</th>
              </tr>
            </thead>
            <tbody>
              {blocks.data.map((b) => (
                <tr key={b.id} className="clickable" onClick={() => setOpen(open?.id === b.id ? null : b)}
                    style={open?.id === b.id ? { background: "var(--accent-soft)" } : undefined}>
                  <td>{b.images[0] && <BlockImage blockId={b.id} imageId={b.images[0].id} className="thumb" alt={b.block_no} />}</td>
                  <td><strong>{b.block_no}</strong></td>
                  <td>{b.description}</td>
                  {BLOCK_ATTRIBUTES.map(([k]) => <td key={k}>{b[k]}</td>)}
                  <td className="num">{b.components.reduce((s, c) => s + c.consumption_g, 0)}</td>
                  <td className="num">{b.operations.reduce((s, o) => s + o.standard_minutes, 0).toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {open && !form && (
        <div className="card">
          <div className="row">
            <h2>{open.block_no} · {open.description}</h2>
            <span className="spacer" />
            {isAdmin && <button onClick={() => { const { id, ...value } = open; setForm({ id, value }); }}>Edit</button>}
          </div>
          {open.note && <p className="muted small" style={{ marginTop: -4 }}>{open.note}</p>}
          {error && <div className="error">{error}</div>}
          <h3>Reference images</h3>
          <div className="block-thumbs">
            {open.images.map((im) => <BlockImage key={im.id} blockId={open.id} imageId={im.id} alt={im.filename} />)}
            {open.images.length === 0 && <span className="muted small">No images yet. Images help recognise this block in new designs.</span>}
          </div>
          {isAdmin && (
            <label className="row small" style={{ marginBottom: 12 }}>
              Add image
              <input type="file" accept=".png,.jpg,.jpeg,.webp" onChange={(e) => { addImage(e.target.files?.[0]); e.target.value = ""; }} />
            </label>
          )}
          <div className="grid-halves">
            <div>
              <h3>BOM – fabric components</h3>
              <table>
                <thead><tr><th>Component</th><th>Fabric</th><th className="num">Consumption (g)</th></tr></thead>
                <tbody>
                  {open.components.map((c) => (
                    <tr key={c.sequence}><td>{c.component}</td><td>{c.fabric}</td><td className="num">{c.consumption_g}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div>
              <h3>Operations template</h3>
              <table>
                <thead><tr><th>#</th><th>Operation</th><th className="num">Std minutes</th><th className="num">Fixed cost</th></tr></thead>
                <tbody>
                  {open.operations.map((o) => (
                    <tr key={o.sequence}>
                      <td className="muted">{o.sequence}</td><td>{o.operation}</td>
                      <td className="num">{o.standard_minutes}</td><td className="num">{o.cost ?? <span className="muted">× CPM</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

function BlockForm({ initial, isNew, onSave, onCancel }: {
  initial: BlockIn; isNew: boolean; onSave: (b: BlockIn) => Promise<void>; onCancel: () => void;
}) {
  const [b, setB] = useState<BlockIn>(initial);
  const [error, setError] = useState<string | null>(null);
  const renumber = <T extends { sequence: number }>(rows: T[]) => rows.map((r, i) => ({ ...r, sequence: i + 1 }));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    try {
      await onSave({ ...b, components: renumber(b.components), operations: renumber(b.operations) });
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <form className="card" onSubmit={submit}>
      <h2>{isNew ? "New block" : `Edit ${initial.block_no}`}</h2>
      {error && <div className="error">{error}</div>}
      <div className="form-grid">
        <label className="field">Block number<input required value={b.block_no} onChange={(e) => setB({ ...b, block_no: e.target.value })} /></label>
        <label className="field">Description<input required value={b.description} onChange={(e) => setB({ ...b, description: e.target.value })} /></label>
        {BLOCK_ATTRIBUTES.map(([k, label]) => (
          <label key={k} className="field">{label}<input value={b[k]} onChange={(e) => setB({ ...b, [k]: e.target.value })} /></label>
        ))}
      </div>
      <label className="field" style={{ marginTop: 12 }}>Note<input value={b.note} onChange={(e) => setB({ ...b, note: e.target.value })} /></label>

      <div className="grid-halves" style={{ marginTop: 14 }}>
        <div>
          <h3>BOM – fabric components</h3>
          <table className="edit">
            <thead><tr><th>Component</th><th>Fabric</th><th className="num">Grams</th><th /></tr></thead>
            <tbody>
              {b.components.map((c, i) => {
                const update = (patch: Partial<typeof c>) => setB({ ...b, components: b.components.map((x, j) => (j === i ? { ...x, ...patch } : x)) });
                return (
                  <tr key={i}>
                    <td><input value={c.component} onChange={(e) => update({ component: e.target.value })} /></td>
                    <td><input value={c.fabric} onChange={(e) => update({ fabric: e.target.value })} /></td>
                    <td className="w-num"><NumInput value={c.consumption_g} onChange={(v) => update({ consumption_g: v })} /></td>
                    <td><button type="button" className="icon" onClick={() => setB({ ...b, components: b.components.filter((_, j) => j !== i) })}>✕</button></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <button type="button" style={{ marginTop: 8 }}
                  onClick={() => setB({ ...b, components: [...b.components, { sequence: 0, component: "", fabric: "", consumption_g: 0 }] })}>
            Add component
          </button>
        </div>
        <div>
          <h3>Operations</h3>
          <table className="edit">
            <thead><tr><th>Operation</th><th className="num">Minutes</th><th className="num">Fixed cost</th><th /></tr></thead>
            <tbody>
              {b.operations.map((o, i) => {
                const update = (patch: Partial<typeof o>) => setB({ ...b, operations: b.operations.map((x, j) => (j === i ? { ...x, ...patch } : x)) });
                return (
                  <tr key={i}>
                    <td><input value={o.operation} onChange={(e) => update({ operation: e.target.value })} /></td>
                    <td className="w-num"><NumInput value={o.standard_minutes} onChange={(v) => update({ standard_minutes: v })} /></td>
                    <td className="w-num"><NumInput value={o.cost} placeholder="× CPM" onChange={(v) => update({ cost: v || null })} /></td>
                    <td><button type="button" className="icon" onClick={() => setB({ ...b, operations: b.operations.filter((_, j) => j !== i) })}>✕</button></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <button type="button" style={{ marginTop: 8 }}
                  onClick={() => setB({ ...b, operations: [...b.operations, { sequence: 0, operation: "", standard_minutes: 0, cost: null }] })}>
            Add operation
          </button>
        </div>
      </div>
      <div className="row" style={{ marginTop: 14 }}>
        <button className="primary" type="submit">Save block</button>
        <button type="button" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}
