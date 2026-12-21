import type { Costing, StyleDocument, Style } from "../api";

type Tab = "product" | "similar" | "costing" | "log" | "documents";

interface Props {
  style: Style;
  documents: StyleDocument[] | null;
  log: Costing[] | null;
  basedOn: string | null;
  onStep: (tab: Tab) => void;
}

/** Where this inquiry is in First Steps' costing flow (CostingFlow.docx): tech pack, product data, similar
 *  product, costing sheet (old vs new cost, priced from the masters), then confirm and save. */
export default function FlowSteps({ style, documents, log, basedOn, onStep }: Props) {
  const latest = log?.[0];
  const ready = !!style.product_data && !style.product_draft && style.missing.length === 0;
  const steps: { label: string; detail: string; done: boolean; tab: Tab }[] = [
    {
      label: "Read tech pack", tab: "product",
      detail: style.product_draft || style.product_data ? `read · ${documents?.length ?? 0} file(s)` : documents?.length ? `${documents.length} file(s), not read` : "not yet",
      done: !!(style.product_draft || style.product_data),
    },
    {
      label: "Product data", tab: "product",
      detail: style.product_draft ? "draft, not saved" : style.product_data ? (style.missing.length ? `${style.missing.length} missing` : "complete") : "not entered",
      done: ready,
    },
    {
      label: "Similar product", tab: "similar",
      detail: basedOn ?? (latest?.inputs.base_style_id ? "existing product" : latest ? "new product" : ready ? "to look for" : "–"),
      done: !!basedOn || !!latest,
    },
    {
      label: "Costing sheet", tab: "costing",
      detail: basedOn && !latest ? "not saved" : latest ? `revision ${latest.revision}` : "not prepared",
      done: !!latest,
    },
    {
      label: "Confirm", tab: "log",
      detail: latest ? (latest.change_reason ? "revised cost saved" : "proposed cost saved") + (latest.status !== "draft" ? ` · ${latest.status}` : "") : "–",
      done: !!latest,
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


// import type { Costing, StyleDocument, Style } from "../api";

// interface Props {
//   style: Style;
//   documents: StyleDocument[] | null;
//   log: Costing[] | null;
//   basedOn: string | null;
//   onStep: (tab: "product" | "costing" | "log" | "documents") => void;
// }

// /** Where this inquiry is in First Steps' costing flow, from tech pack to confirmed costing.
//  *  For now only the first two steps are shown (upload the tech pack, analyse it); the later steps are
//  *  commented out below until they are switched back on. */
// export default function FlowSteps({ style, documents, onStep }: Props) {  // log, basedOn: for the later steps
//   // const latest = log?.[0];
//   const steps: { label: string; detail: string; done: boolean; tab: Parameters<Props["onStep"]>[0] }[] = [
//     { label: "Upload tech pack", detail: documents?.length ? `${documents.length} file(s)` : "not yet", done: !!documents?.length, tab: "documents" },
//     {
//       label: "Analyse tech pack", tab: "product",
//       detail: style.product_data ? (style.missing.length ? `${style.missing.length} missing` : "complete") : "not entered",
//       done: !!style.product_data && style.missing.length === 0,
//     },
//     // Later steps of the costing flow, hidden for now:
//     // { label: "Similar product", detail: basedOn ?? (latest ? "costed" : "not chosen"), done: !!basedOn || !!latest, tab: "product" },
//     // { label: "Costing sheet", detail: latest ? `revision ${latest.revision}` : "not saved", done: !!latest, tab: "costing" },
//     // {
//     //   label: "Confirm", tab: "log",
//     //   detail: latest ? latest.status : "–",
//     //   done: !!latest && ["approved", "released"].includes(latest.status),
//     // },
//   ];
//   return (
//     <ol className="flow-steps">
//       {steps.map((s, i) => (
//         <li key={s.label} className={s.done ? "done" : ""} onClick={() => onStep(s.tab)}>
//           <span className="n">{s.done ? "✓" : i + 1}</span>
//           <span><strong>{s.label}</strong><span className="small muted">{s.detail}</span></span>
//         </li>
//       ))}
//     </ol>
//   );
// }