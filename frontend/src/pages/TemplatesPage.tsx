import { api, type FabricProcess } from "../api";
import { useLoad } from "../hooks";

export default function TemplatesPage() {
  const templates = useLoad(api.templates, []);
  const processes = useLoad(() => api.masterList<FabricProcess>("/fabric-processes"), []);
  const name = (code: string) => processes.data?.find((p) => p.code === code)?.name ?? code;

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Process templates</h1>
          <div className="sub">Process route and loss % per fabric type, used by the fabric rate calculator.</div>
        </div>
      </div>
      <div className="card flush">
        <table>
          <thead><tr><th>Template</th><th>Colour</th><th>Base</th><th>Route (loss %)</th></tr></thead>
          <tbody>
            {templates.data?.map((t) => (
              <tr key={t.id}>
                <td><strong>{t.name}</strong></td>
                <td>{t.color_type}</td>
                <td>{t.base_type}</td>
                <td>
                  {t.steps.map((s, i) => (
                    <span key={s.sequence}>
                      {i > 0 && <span className="muted"> → </span>}
                      {name(s.process_code)} <span className="muted small">{s.loss_pct}%{s.charged_on === "output" ? ", on output" : ""}</span>
                    </span>
                  ))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
