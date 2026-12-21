// import type { Costing, StyleDocument, Style } from "../api";
import type { StyleDocument, Style } from "../api";

interface Props {
  style: Style;
  documents: StyleDocument[] | null;
  // log: Costing[] | null;
  // basedOn: string | null;
  // onStep: (tab: "product" | "costing" | "log" | "documents") => void;
  onStep: (tab: "product" | "documents") => void;
}

/**
 * Where this inquiry is in First Steps' costing flow. For now only the first two steps are shown:
 * upload the tech pack, then read it and review the product data. The later steps are switched off.
 */
// /** Where this inquiry is in First Steps' costing flow, from tech pack to confirmed costing. */
// export default function FlowSteps({ style, documents, log, basedOn, onStep }: Props) {
export default function FlowSteps({ style, documents, onStep }: Props) {
  // const latest = log?.[0];
  const steps: { label: string; detail: string; done: boolean; tab: Parameters<Props["onStep"]>[0] }[] = [
    // The tech pack is uploaded and read on the product data tab itself.
    {
      label: "Read tech pack", tab: "product",
      detail: style.product_draft || style.product_data ? `read · ${documents?.length ?? 0} file(s)` : documents?.length ? `${documents.length} file(s), not read` : "not yet",
      done: !!(style.product_draft || style.product_data),
    },
    {
      label: "Product data", tab: "product",
      detail: style.product_draft ? "draft, not saved" : style.product_data ? (style.missing.length ? `${style.missing.length} missing` : "complete") : "not entered",
      done: !style.product_draft && !!style.product_data && style.missing.length === 0,
    },
    // Later steps, switched off for now:
    // { label: "Similar product", detail: basedOn ?? (latest ? "costed" : "not chosen"), done: !!basedOn || !!latest, tab: "product" },
    // { label: "Costing sheet", detail: latest ? `revision ${latest.revision}` : "not saved", done: !!latest, tab: "costing" },
    // {
    //   label: "Confirm", tab: "log",
    //   detail: latest ? latest.status : "–",
    //   done: !!latest && ["approved", "released"].includes(latest.status),
    // },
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