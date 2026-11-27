import { useState } from "react";

import { api, BLOCK_ATTRIBUTES, type Block, type BlockAttributes, type BlockMatch } from "../api";
import BlockImage from "./BlockImage";

const BLANK = Object.fromEntries(BLOCK_ATTRIBUTES.map(([k]) => [k, ""])) as BlockAttributes;

/**
 * Find the block for a design: rank blocks by the garment attributes read from it, or search by
 * number or description. Attributes are typed in for now; AI extraction from the design fills them later.
 */
export default function BlockFinder({ onPick, onClose }: { onPick: (block: Block) => void; onClose: () => void }) {
  const [attrs, setAttrs] = useState<BlockAttributes>(BLANK);
  const [query, setQuery] = useState("");
  const [matches, setMatches] = useState<BlockMatch[] | null>(null);
  const [found, setFound] = useState<Block[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function suggest(e: React.FormEvent) {
    e.preventDefault();
    try {
      setMatches(await api.suggestBlocks(attrs));
      setError(null);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function search(e: React.FormEvent) {
    e.preventDefault();
    setFound(await api.blocks(query));
  }

  return (
    <div className="backdrop" onClick={onClose}>
      <div className="dialog" onClick={(e) => e.stopPropagation()} style={{ width: "min(760px, 94vw)" }}>
        <div className="row"><h2>Find the block</h2><span className="spacer" /><button className="icon" onClick={onClose}>✕</button></div>
        {error && <div className="error">{error}</div>}

        <form onSubmit={suggest}>
          <h3>From the design's attributes</h3>
          <div className="form-grid">
            {BLOCK_ATTRIBUTES.map(([k, label]) => (
              <label key={k} className="field">{label}
                <input value={attrs[k]} onChange={(e) => setAttrs({ ...attrs, [k]: e.target.value })} />
              </label>
            ))}
          </div>
          <div className="row" style={{ marginTop: 10 }}>
            <button className="primary" type="submit">Suggest blocks</button>
            <span className="muted small">AI will read these from the uploaded design (sprint 4); type them in until then.</span>
          </div>
        </form>
        {matches && (matches.length === 0
          ? <div className="empty">No block shares these attributes. Search by number or description instead.</div>
          : (
            <table style={{ marginTop: 10 }}>
              <thead><tr><th /><th>Block</th><th>Description</th><th className="num">Confidence</th><th>Differs on</th><th /></tr></thead>
              <tbody>
                {matches.map((m) => (
                  <tr key={m.block.id}>
                    <td>{m.block.images[0] && <BlockImage blockId={m.block.id} imageId={m.block.images[0].id} className="thumb" alt={m.block.block_no} />}</td>
                    <td><strong>{m.block.block_no}</strong></td>
                    <td>{m.block.description}</td>
                    <td className="num">
                      <span className={`badge ${m.confidence >= 0.85 ? "approved" : m.confidence >= 0.5 ? "submitted" : "rejected"}`}>
                        {Math.round(m.confidence * 100)}%
                      </span>
                    </td>
                    <td className="muted small">{m.mismatched.join(", ") || "–"}</td>
                    <td><button className="link" onClick={() => onPick(m.block)}>Use</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          ))}

        <form onSubmit={search} style={{ marginTop: 18 }}>
          <h3>Manual search</h3>
          <div className="row">
            <input style={{ flex: 1 }} value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Block number, description or category" />
            <button type="submit">Search</button>
          </div>
        </form>
        {found && (found.length === 0 ? <div className="empty">No blocks found.</div> : (
          <table style={{ marginTop: 10 }}>
            <tbody>
              {found.map((b) => (
                <tr key={b.id}>
                  <td><strong>{b.block_no}</strong></td><td>{b.description}</td><td className="muted">{b.product_category}</td>
                  <td><button className="link" onClick={() => onPick(b)}>Use</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        ))}
      </div>
    </div>
  );
}
