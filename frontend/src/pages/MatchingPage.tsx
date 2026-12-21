import { useEffect, useState } from "react";

import { api, type MatchingSettings } from "../api";
import { criterionLabel } from "../components/SimilarProducts";
import { useLoad } from "../hooks";
import { useUser } from "../user";

/** Garment fields that can be compared when looking for a similar existing product. */
const FIELDS = [
  "product_category", "fabric_composition", "fabric_construction", "gsm", "fabric_classification", "shade",
  "yarn_count", "aop_technique", "finishes", "neck", "opening", "features", "embellishments", "print_technique",
  "embroidery_type", "trims", "block",
];

/** "Look for similar product in existing (matching criteria to set)": what is compared and how close is similar. */
export default function MatchingPage() {
  const isAdmin = useUser().user.role === "admin";
  const saved = useLoad(api.matchingSettings, []);
  const [form, setForm] = useState<MatchingSettings | null>(null);
  const [status, setStatus] = useState<{ ok: boolean; text: string } | null>(null);
  useEffect(() => { if (saved.data && !form) setForm(saved.data); }, [saved.data, form]);
  if (saved.error) return <div className="error">{saved.error}</div>;
  if (!form) return <div className="empty">Loading…</div>;
  const set = (patch: Partial<MatchingSettings>) => { setForm({ ...form, ...patch }); setStatus(null); };
  const toggle = (c: string) => set({ criteria: form.criteria.includes(c) ? form.criteria.filter((x) => x !== c) : [...form.criteria, c] });

  async function save() {
    try {
      setForm(await api.setMatchingSettings(form!));
      setStatus({ ok: true, text: "Saved. Similar products are now found with these settings." });
    } catch (e) {
      setStatus({ ok: false, text: `Not saved: ${(e as Error).message}` });
    }
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Matching criteria</h1>
          <div className="sub">How a new product is matched to existing costed products, and how close counts as similar.</div>
        </div>
      </div>
      <section className="card">
        <h2>Compared per garment</h2>
        <div className="chips">
          {FIELDS.map((c) => (
            <label key={c} className={`chip ${form.criteria.includes(c) ? "on" : ""}`}>
              <input type="checkbox" disabled={!isAdmin} checked={form.criteria.includes(c)} onChange={() => toggle(c)} />
              {criterionLabel(c)}
            </label>
          ))}
        </div>
        <label className="check" style={{ marginTop: 12 }}>
          <input type="checkbox" disabled={!isAdmin} checked={form.pack_type} onChange={(e) => set({ pack_type: e.target.checked })} />
          Pack type counts as a criterion too
        </label>
        <div className="form-grid" style={{ marginTop: 12 }}>
          <label className="field">GSM tolerance (± grams)
            <input type="number" min={0} disabled={!isAdmin} value={form.gsm_tolerance} onChange={(e) => set({ gsm_tolerance: Number(e.target.value) })} />
          </label>
          <label className="field">Minimum match to count as similar (%)
            <input type="number" min={0} max={100} disabled={!isAdmin} value={Math.round(form.min_score * 100)}
                   onChange={(e) => set({ min_score: Math.min(100, Math.max(0, Number(e.target.value))) / 100 })} />
          </label>
          <label className="field">Closest products to show
            <input type="number" min={1} max={20} disabled={!isAdmin} value={form.limit} onChange={(e) => set({ limit: Number(e.target.value) })} />
          </label>
        </div>
        <p className="muted small">
          The match is the share of these criteria that are the same (text compared without case or spacing; GSM ranges
          within the tolerance). Criteria a new garment leaves blank are not counted.
        </p>
        {isAdmin ? (
          <div className="row">
            <button className="primary" onClick={save}>Save matching criteria</button>
            {status && <span className={status.ok ? "save-ok" : "save-error"}>{status.ok ? "✓ " : "✕ "}{status.text}</span>}
          </div>
        ) : <p className="muted small">Only an admin can change these.</p>}
      </section>
    </>
  );
}
