import { useEffect, useState } from "react";

import { api, type FabricProcess, type FabricRateResult, type ProcessTemplate, type YarnPrice } from "../api";
import { fmtInr, num } from "../format";
import { useLoad } from "../hooks";

interface Props {
  initialTemplateId?: number | null;
  onApply: (rate: number, templateId: number) => void;
  onClose: () => void;
}

/** Price 1 kg of finished fabric from a yarn price and a process template, with per-fabric rate overrides. */
export default function FabricRateDialog({ initialTemplateId, onApply, onClose }: Props) {
  const templates = useLoad(api.templates, []);
  const processes = useLoad(() => api.masterList<FabricProcess>("/fabric-processes"), []);
  const yarns = useLoad(() => api.masterList<YarnPrice>("/yarn-prices"), []);
  const [templateId, setTemplateId] = useState<number | null>(initialTemplateId ?? null);
  const [yarnPrice, setYarnPrice] = useState("");
  const [overrides, setOverrides] = useState<Record<string, string>>({});
  const [result, setResult] = useState<FabricRateResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const template: ProcessTemplate | undefined = templates.data?.find((t) => t.id === templateId);
  const processName = (code: string) => processes.data?.find((p) => p.code === code);

  useEffect(() => {
    if (templateId == null && templates.data?.length) setTemplateId(templates.data[0].id);
  }, [templates.data, templateId]);

  useEffect(() => {
    if (templateId == null) return;
    const rate_overrides = Object.fromEntries(
      Object.entries(overrides).filter(([, v]) => v.trim() !== "").map(([k, v]) => [k, num(v)]));
    const t = setTimeout(() => {
      api.fabricRate({ yarn_price: num(yarnPrice), template_id: templateId, rate_overrides })
        .then((r) => { setResult(r); setError(null); })
        .catch((e: Error) => setError(e.message));
    }, 250);
    return () => clearTimeout(t);
  }, [templateId, yarnPrice, overrides]);

  return (
    <div className="backdrop" onClick={onClose}>
      <div className="dialog" onClick={(e) => e.stopPropagation()}>
        <h2>Fabric rate calculator</h2>
        <p className="muted small" style={{ marginTop: -6 }}>
          Works back from 1 kg of finished fabric through each process's loss to the yarn needed.
        </p>
        <div className="form-grid">
          <label className="field">Process template
            <select value={templateId ?? ""} onChange={(e) => { setTemplateId(Number(e.target.value)); setOverrides({}); }}>
              {templates.data?.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
            </select>
          </label>
          <label className="field">Yarn price (INR/kg)
            <input type="number" value={yarnPrice} onChange={(e) => setYarnPrice(e.target.value)} placeholder="0.00" />
          </label>
          {!!yarns.data?.length && (
            <label className="field">…or pick from yarn master
              <select value="" onChange={(e) => e.target.value && setYarnPrice(e.target.value)}>
                <option value="">Select yarn</option>
                {yarns.data.map((y) => <option key={y.id} value={y.price_per_kg}>{y.code} · {y.season} · v{y.version} · {y.price_per_kg}</option>)}
              </select>
            </label>
          )}
        </div>

        {error && <div className="error" style={{ marginTop: 12 }}>{error}</div>}
        {template && result && (
          <table className="edit" style={{ marginTop: 14 }}>
            <thead>
              <tr><th>Process</th><th className="num">Loss %</th><th className="num">Rate / kg</th><th className="num">Input kg</th><th className="num">Amount</th></tr>
            </thead>
            <tbody>
              <tr>
                <td>Yarn</td><td /><td className="num">{fmtInr(num(yarnPrice))}</td>
                <td className="num">{result.yarn_qty.toFixed(5)}</td><td className="num">{fmtInr(result.yarn_amount)}</td>
              </tr>
              {result.steps.map((s, i) => (
                <tr key={s.process_code + i}>
                  <td>{s.name}{template.steps[i]?.charged_on === "output" && <span className="muted small"> (on output)</span>}</td>
                  <td className="num">{s.loss_pct}</td>
                  <td className="w-num">
                    <input type="number" value={overrides[s.process_code] ?? ""}
                           placeholder={String(processName(s.process_code)?.rate_per_kg ?? s.rate)}
                           onChange={(e) => setOverrides((o) => ({ ...o, [s.process_code]: e.target.value }))} />
                  </td>
                  <td className="num">{s.input_qty.toFixed(5)}</td>
                  <td className="num">{fmtInr(s.amount)}</td>
                </tr>
              ))}
              <tr className="total">
                <td colSpan={4}><strong>Fabric rate (INR / kg)</strong></td>
                <td className="num"><strong>{fmtInr(result.rate)}</strong></td>
              </tr>
            </tbody>
          </table>
        )}
        <p className="muted small">Blank rates use the process master's standard rate.</p>
        <div className="row" style={{ marginTop: 8 }}>
          <span className="spacer" />
          <button onClick={onClose}>Cancel</button>
          <button className="primary" disabled={!result || templateId == null}
                  onClick={() => result && templateId != null && onApply(Number(result.rate.toFixed(4)), templateId)}>
            Use this rate
          </button>
        </div>
      </div>
    </div>
  );
}
