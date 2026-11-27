import type { Costing, StyleDocument, Style } from "../api";

interface Props {
  style: Style;
  documents: StyleDocument[] | null;
  log: Costing[] | null;
  basedOn: string | null;
  onStep: (tab: "product" | "costing" | "log" | "documents") => void;
}

/** Where this inquiry is in First Steps' costing flow, from tech pack to confirmed costing. */
export default function FlowSteps({ style, documents, log, basedOn, onStep }: Props) {
  const latest = log?.[0];
  const steps: { label: string; detail: string; done: boolean; tab: Parameters<Props["onStep"]>[0] }[] = [
    { label: "Upload tech pack", detail: documents?.length ? `${documents.length} file(s)` : "not yet", done: !!documents?.length, tab: "documents" },
    {
      label: "Product data", tab: "product",
      detail: style.product_data ? (style.missing.length ? `${style.missing.length} missing` : "complete") : "not entered",
      done: !!style.product_data && style.missing.length === 0,
    },
    { label: "Similar product", detail: basedOn ?? (latest ? "costed" : "not chosen"), done: !!basedOn || !!latest, tab: "product" },
    { label: "Costing sheet", detail: latest ? `revision ${latest.revision}` : "not saved", done: !!latest, tab: "costing" },
    {
      label: "Confirm", tab: "log",
      detail: latest ? latest.status : "–",
      done: !!latest && ["approved", "released"].includes(latest.status),
    },
  ];
  return (
    <ol className="flow-steps">
      {steps.map((s, i) => (
        <li key={s.label} className={s.done ? "done" : ""} onClick={() => onStep(s.tab)}>
          <span className="n">{s.done ? "✓" : i + 1}</span>
          <span><strong>{s.label}</strong><span className="small muted">{s.detail}</span></span>
        </li>
      ))}
    </ol>
  );
}
