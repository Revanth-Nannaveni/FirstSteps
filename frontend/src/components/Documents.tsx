import { useState } from "react";

import { api, type StyleDocument } from "../api";
import { fmtDate } from "../format";
import { useLoad } from "../hooks";
import { WalkingSteps } from "./Gif";

/** Files the browser can show (Illustrator opens as PDF, TIFF is converted); the rest are downloaded. */
const VIEWABLE = /\.(pdf|ai|png|jpe?g|gif|webp|svg|txt|csv|tiff?|bmp)$/i;

const KINDS = [
  ["design", "Design file"],
  ["techpack", "Tech pack"],
  ["measurements", "Measurement spec"],
  ["artwork", "Artwork"],
] as const;

export default function Documents({ styleId, onChanged }: { styleId: number; onChanged?: () => void }) {
  const docs = useLoad(() => api.documents(styleId), [styleId]);
  const [kind, setKind] = useState<string>("techpack");
  const [files, setFiles] = useState<File[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);  // "Uploading 2 of 5…"

  /** Open a document in a new tab, or download it when the browser can't show it. The tab is opened before the
   *  file is fetched (with the sign-in header), so the browser does not block it as a pop-up. */
  async function open(d: StyleDocument) {
    const viewable = VIEWABLE.test(d.filename);
    const tab = viewable ? window.open("", "_blank") : null;
    if (tab) tab.document.title = d.filename;
    setError(null);
    try {
      const url = URL.createObjectURL(await api.documentFile(styleId, d.id));
      if (tab) {
        tab.location.href = url;
      } else {  // not viewable here, or the browser blocked the new tab: download it instead
        const a = document.createElement("a");
        a.href = url;
        a.download = d.filename;
        a.click();
      }
      setTimeout(() => URL.revokeObjectURL(url), 60_000);
    } catch (err) {
      tab?.close();
      setError(`${d.filename}: ${(err as Error).message}`);
    }
  }

  async function upload(e: React.FormEvent) {
    e.preventDefault();
    if (!files.length) return;
    const form = e.target as HTMLFormElement;
    setError(null);
    const failed: string[] = [];
    for (const [n, f] of files.entries()) {
      setBusy(`Uploading ${n + 1} of ${files.length}: ${f.name}…`);
      try {
        await api.uploadDocument(styleId, f, kind);
      } catch (err) {
        failed.push(`${f.name}: ${(err as Error).message}`);
      }
    }
    setFiles([]);
    form.reset();
    docs.reload();
    onChanged?.();
    if (failed.length) setError(`Not uploaded: ${failed.join("; ")}`);
    setBusy(null);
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
          <input type="file" multiple onChange={(e) => setFiles([...(e.target.files ?? [])])} />
          <button className="primary" disabled={!files.length || !!busy}>
            {busy ? "Uploading…" : files.length > 1 ? `Upload ${files.length} files` : "Upload"}
          </button>
        </div>
        {busy && <WalkingSteps>{busy}</WalkingSteps>}
        <p className="muted small" style={{ marginBottom: 0 }}>
          Choose several files at once if needed. To read tech packs, use the Product data tab.
        </p>
      </form>
      <div className="card flush">
        {docs.data?.length === 0 && <div className="empty">No documents uploaded.</div>}
        {!!docs.data?.length && (
          <table>
            <thead><tr><th>File</th><th>Type</th><th>Uploaded</th><th></th></tr></thead>
            <tbody>
              {docs.data.map((d) => (
                <tr key={d.id}>
                  <td>{d.filename}</td>
                  <td>{KINDS.find(([k]) => k === d.kind)?.[1] ?? d.kind}</td>
                  <td className="muted">{fmtDate(d.uploaded_at)}</td>
                  <td className="num">
                    <button className="link" onClick={() => open(d)}
                            title={VIEWABLE.test(d.filename) ? "Open in a new tab" : "Download to open in its own program"}>
                      {VIEWABLE.test(d.filename) ? "View" : "Download"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
