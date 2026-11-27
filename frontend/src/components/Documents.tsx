import { useState } from "react";

import { api } from "../api";
import { fmtDate } from "../format";
import { useLoad } from "../hooks";

const KINDS = [
  ["design", "Design file"],
  ["techpack", "Tech pack"],
  ["measurements", "Measurement spec"],
  ["artwork", "Artwork"],
] as const;

export default function Documents({ styleId, onChanged }: { styleId: number; onChanged?: () => void }) {
  const docs = useLoad(() => api.documents(styleId), [styleId]);
  const [kind, setKind] = useState<string>("techpack");
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function upload(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    try {
      await api.uploadDocument(styleId, file, kind);
      setFile(null);
      (e.target as HTMLFormElement).reset();
      docs.reload();
      onChanged?.();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <form className="card" onSubmit={upload}>
        <h2>Upload style documents</h2>
        {error && <div className="error">{error}</div>}
        <div className="row">
          <select value={kind} onChange={(e) => setKind(e.target.value)}>
            {KINDS.map(([k, label]) => <option key={k} value={k}>{label}</option>)}
          </select>
          <input type="file" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          <button className="primary" disabled={!file || busy}>Upload</button>
        </div>
        <p className="muted small" style={{ marginBottom: 0 }}>
          Tech packs uploaded here will feed automatic BOM drafting in a later release.
        </p>
      </form>
      <div className="card flush">
        {docs.data?.length === 0 && <div className="empty">No documents uploaded.</div>}
        {!!docs.data?.length && (
          <table>
            <thead><tr><th>File</th><th>Type</th><th>Uploaded</th></tr></thead>
            <tbody>
              {docs.data.map((d) => (
                <tr key={d.id}>
                  <td>{d.filename}</td>
                  <td>{KINDS.find(([k]) => k === d.kind)?.[1] ?? d.kind}</td>
                  <td className="muted">{fmtDate(d.uploaded_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
