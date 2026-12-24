// // Typed client for the FastAPI backend (proxied at /api by Vite).

// export interface Customer { id: number; code: string; name: string; currency: string }

// export interface Terms {
//   basis: "markup" | "margin";
//   fx_rate: number;
//   overhead_pct: number;
//   profit_pct: number;
//   freight_pct: number;
//   commission_pct: number;
//   trade_discount_pct: number;
//   retro_discount_pct: number;
//   admin_pct: number;
//   handling_india_pct: number;
//   overseas_handling_pct: number;
//   note?: string;
// }

// export interface Versioned { id: number; version: number; effective_from: string; note: string; created_at?: string }
// export interface TermsOut extends Omit<Terms, "note">, Versioned { customer_id: number }

// export interface YarnPrice extends Versioned { code: string; description: string; season: string; price_per_kg: number }
// export interface FabricProcess extends Versioned { code: string; short_code: string; name: string; rate_per_kg: number }
// export interface Trim extends Versioned {
//   code: string; category: "sewing" | "packing"; group: string; description: string; uom: string; rate: number; wastage_pct: number;
// }
// export interface CpmRate extends Versioned { product_category: string; efficiency_pct: number; cpm: number }

// export interface ShadeRate extends Versioned { code: string; treatment: "bleaching" | "dyeing"; shade: string; rate_per_kg: number }
// export interface CurrencyRate extends Versioned { code: string; season: string; inr_per_unit: number }

// export interface BlockComponent { sequence: number; component: string; fabric: string; consumption_g: number }
// export interface BlockOperation { sequence: number; operation: string; standard_minutes: number; cost: number | null }
// export const BLOCK_ATTRIBUTES = [
//   ["product_category", "Product category"], ["collar", "Collar"], ["sleeve", "Sleeve"], ["placket", "Placket"],
//   ["construction", "Construction"], ["embellishment", "Print / embroidery"],
// ] as const;
// export type BlockAttributes = Record<(typeof BLOCK_ATTRIBUTES)[number][0], string>;
// export interface BlockIn extends BlockAttributes {
//   block_no: string; description: string; note: string; components: BlockComponent[]; operations: BlockOperation[];
// }
// export interface Block extends BlockIn { id: number; images: { id: number; filename: string }[] }
// export interface BlockMatch { block: Block; confidence: number; matched: string[]; mismatched: string[] }

// export interface TemplateStep { sequence: number; process_code: string; loss_pct: number; charged_on: "input" | "output" }
// export interface ProcessTemplate { id: number; name: string; color_type: string; base_type: string; steps: TemplateStep[] }

// export interface FabricRateResult {
//   yarn_qty: number; yarn_amount: number; process_amount: number; rate: number;
//   steps: { process_code: string; name: string; loss_pct: number; rate: number; input_qty: number; amount: number }[];
// }

// export type Role = "maker" | "checker" | "admin";
// export interface User { id: number; username: string; name: string; role: Role; active: boolean; customer_ids: number[] }
// export type UserIn = Omit<User, "id">;
// export interface UserRef { id: number; username: string; name: string }

// /** What an enquiry is for. Flags only; no workflow behind them. */
// export interface StyleFlags { costing_enquiry: boolean; submission_3d: boolean; sample_development: boolean }
// export const STYLE_FLAGS: [keyof StyleFlags, string][] = [
//   ["costing_enquiry", "Costing enquiry"], ["submission_3d", "3D submission"], ["sample_development", "Sample development"],
// ];

// /** Tech pack analysis, per First Steps' checklist (sections A-H). */
// export interface Garment {
//   name: string; product_category: string;
//   fabric_composition: string; fabric_construction: string; gsm: number | null; yarn_count: string;
//   fabric_classification: string; shade: string;
//   aop_colours: number | null; aop_repeat_size: string; aop_coverage_pct: number | null; aop_ground_colour: string; aop_technique: string;
//   yarn_colours: number | null; stripe_width: string; stripe_repeat: string;
//   finishes: string[]; neck: string; opening: string; features: string[];
//   embellishments: string[]; print_technique: string; print_size: string; print_colours: number | null;
//   print_position: string; print_coverage: string;
//   embroidery_type: string; embroidery_stitch_count: number | null; embroidery_size: string; embroidery_colours: number | null;
//   trims: string[];
// }
// /** One fabric line of the tech pack, as read from it. */
// export interface TechPackFabricLine {
//   garment: string; part: string; fabric_code: string; composition: string; construction: string; gsm: number | null;
//   colour_code: string; colour_name: string; print_reference: string; print_technique: string; line_text: string;
// }
// export interface ProductData {
//   pack_type: string; garments: Garment[]; fabric_lines?: TechPackFabricLine[];
//   style_no?: string; customer_season?: string; country_of_origin?: string;
// }
// export interface TechPackExtract { pack_description: string; customer: string; product_data: ProductData; uncertain: string[]; sources?: string[] }
// export type ProductDataOptions = Record<string, string[]>;
// export const BLANK_GARMENT: Garment = {
//   name: "", product_category: "", fabric_composition: "", fabric_construction: "", gsm: null, yarn_count: "",
//   fabric_classification: "", shade: "", aop_colours: null, aop_repeat_size: "", aop_coverage_pct: null,
//   aop_ground_colour: "", aop_technique: "", yarn_colours: null, stripe_width: "", stripe_repeat: "", finishes: [],
//   neck: "", opening: "", features: [], embellishments: [], print_technique: "", print_size: "", print_colours: null,
//   print_position: "", print_coverage: "", embroidery_type: "", embroidery_stitch_count: null, embroidery_size: "",
//   embroidery_colours: null, trims: [],
// };

// export type InquiryStatus = "draft" | "sent" | "confirmed" | "lost";
// export const INQUIRY_STATUSES: InquiryStatus[] = ["draft", "sent", "confirmed", "lost"];

// export interface Style extends StyleFlags {
//   id: number; fsb_ref: string; customer_id: number; customer: Customer;
//   department: string; line: string; season: string; phase: string; pack_description: string; created_at?: string;
//   inquiry_date: string | null; reference_no: string; inquiry_status: InquiryStatus;
//   block_id: number | null; block: { id: number; block_no: string; description: string } | null; cloned_from_id: number | null;
//   product_data: ProductData | null; missing: string[];
// }
// export type StyleIn = Omit<Style, "id" | "fsb_ref" | "customer" | "created_at" | "block" | "cloned_from_id" | "product_data" | "missing">;
// export type StyleUpdate = Partial<Pick<Style, keyof StyleFlags | "inquiry_date" | "reference_no" | "inquiry_status" | "block_id" | "pack_description" | "product_data">>;

// export interface SimilarProduct {
//   style: Style; score: number; differences: string[]; revision: number | null; landed_fc: number | null; production_cost: number | null;
// }

// export interface StyleDocument { id: number; kind: string; filename: string; uploaded_at?: string }

// export interface FabricLine {
//   description: string; consumption_kg: number; rate_per_kg: number; process_template_id?: number | null;
//   component?: string; base_rate_per_kg?: number | null; shade_code?: string | null;
// }
// export interface MaterialLine { description: string; consumption: number; rate: number; wastage_pct: number; trim_id?: number | null }
// export interface SamLine { article: string; sam: number }
// export interface OperationLine { operation: string; standard_minutes: number; cost: number | null }

// export interface CostingInput {
//   fabrics: FabricLine[];
//   fabric_wastage_pct: number;
//   trims: MaterialLine[];
//   packing: MaterialLine[];
//   sam: SamLine[];
//   operations?: OperationLine[];
//   cpm: number;
//   cpm_rate_id?: number | null;
//   applique_emb: number;
//   print: number;
//   testing: number;
//   cmt_special: number;
//   misc: number;
//   terms?: Terms | null;
//   terms_id?: number | null;
//   quoted_price_fc?: number | null;
//   base_style_id?: number | null;
//   base_revision?: number | null;
// }

// export interface CostLine { key: string; label: string; amount: number; amount_fc: number; pct: number | null; is_total: boolean }
// export interface CostingResult {
//   lines: CostLine[]; fabric_rates?: { description: string; rate_per_kg: number; shade_rate: number }[]; fx_rate: number; terms_id: number | null; basis: string;
//   total_sam: number; fob: number; fob_fc: number; landed: number; landed_fc: number;
// }

// export type CostingStatus = "draft" | "submitted" | "approved" | "rejected" | "released";
// export interface Costing {
//   id: number; style_id: number; revision: number; status: CostingStatus; note: string;
//   inputs: CostingInput; result: CostingResult; fob: number; landed_fc: number; created_at?: string;
//   created_by: UserRef | null; reviewed_by: UserRef | null; reviewed_at: string | null; review_note: string; change_reason: string;
// }

// export interface CompareColumn {
//   style: Style; revision: number | null; status: CostingStatus | null; currency: string;
//   total_sam: number; fabric_kg: number; amounts: Record<string, number>; landed_fc: number | null;
// }
// export interface CompareOut { lines: [string, string, boolean][]; columns: CompareColumn[] }

// export class ApiError extends Error {}

// // Development sign-in: the backend identifies the caller by username in the X-User header.
// const USER_KEY = "fs-costing-user";
// let username: string | null = null;
// try { username = localStorage.getItem(USER_KEY); } catch { /* storage unavailable */ }
// let onSignedOut: () => void = () => {};

// export const session = {
//   get username() { return username; },
//   set(name: string | null) {
//     username = name;
//     try { if (name) localStorage.setItem(USER_KEY, name); else localStorage.removeItem(USER_KEY); } catch { /* ignore */ }
//   },
//   onSignedOut(handler: () => void) { onSignedOut = handler; },
// };

// async function fetchApi(path: string, init?: RequestInit): Promise<Response> {
//   const headers = new Headers(init?.headers);
//   if (username) headers.set("X-User", username);
//   const res = await fetch(`/api${path}`, { ...init, headers });
//   if (res.status === 401) {
//     session.set(null);
//     onSignedOut();
//   }
//   if (!res.ok) {
//     let detail = res.statusText;
//     try {
//       const body = await res.json();
//       detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
//     } catch { /* non-JSON error */ }
//     throw new ApiError(detail);
//   }
//   return res;
// }

// async function request<T>(path: string, init?: RequestInit): Promise<T> {
//   return (await fetchApi(path, init)).json() as Promise<T>;
// }

// /** Download a file from the API (with the sign-in header) and save it in the browser. */
// async function download(path: string, fallbackName: string) {
//   const res = await fetchApi(path);
//   const name = /filename="([^"]+)"/.exec(res.headers.get("Content-Disposition") ?? "")?.[1] ?? fallbackName;
//   const url = URL.createObjectURL(await res.blob());
//   const a = Object.assign(document.createElement("a"), { href: url, download: name });
//   a.click();
//   URL.revokeObjectURL(url);
// }


// const get = <T,>(path: string) => request<T>(path);
// const send = <T,>(method: string, path: string, body: unknown) =>
//   request<T>(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

// export const api = {
//   me: () => get<User>("/me"),
//   users: () => get<User[]>("/users"),
//   createUser: (u: UserIn) => send<User>("POST", "/users", u),
//   updateUser: (id: number, u: UserIn) => send<User>("PUT", `/users/${id}`, u),

//   customers: () => get<Customer[]>("/customers"),
//   createCustomer: (c: Omit<Customer, "id">) => send<Customer>("POST", "/customers", c),
//   terms: (customerId: number) => get<TermsOut[]>(`/customers/${customerId}/terms`),
//   addTerms: (customerId: number, t: Terms) => send<TermsOut>("POST", `/customers/${customerId}/terms`, t),

//   masterList: <T,>(path: string, allVersions = false) => get<T[]>(`${path}${allVersions ? "?all_versions=true" : ""}`),
//   masterCreate: <T,>(path: string, body: unknown) => send<T>("POST", path, body),
//   masterHistory: <T,>(path: string, id: number) => get<T[]>(`${path}/${id}/history`),

//   templates: () => get<ProcessTemplate[]>("/process-templates"),
//   fabricRate: (body: { yarn_price: number; template_id: number; rate_overrides?: Record<string, number> }) =>
//     send<FabricRateResult>("POST", "/fabric-rate", body),

//   styles: (status = "") => get<Style[]>(`/styles${status ? `?status=${status}` : ""}`),
//   style: (id: number) => get<Style>(`/styles/${id}`),
//   createStyle: (s: StyleIn) => send<Style>("POST", "/styles", s),
//   updateStyle: (id: number, changes: StyleUpdate) => send<Style>("PATCH", `/styles/${id}`, changes),
//   cloneStyle: (id: number, body: { pack_description?: string; reference_no?: string }) =>
//     send<Style>("POST", `/styles/${id}/clone`, body),
//   compare: (ids: number[]) => get<CompareOut>(`/compare?${ids.map((i) => `ids=${i}`).join("&")}`),
//   exportCosting: (styleId: number, revision: number, currency = "") =>
//     download(`/styles/${styleId}/costings/${revision}/export.xlsx${currency ? `?currency=${currency}` : ""}`, "cost-sheet.xlsx"),

//   blocks: (q = "") => get<Block[]>(`/blocks${q ? `?q=${encodeURIComponent(q)}` : ""}`),
//   block: (id: number) => get<Block>(`/blocks/${id}`),
//   createBlock: (b: BlockIn) => send<Block>("POST", "/blocks", b),
//   updateBlock: (id: number, b: BlockIn) => send<Block>("PUT", `/blocks/${id}`, b),
//   suggestBlocks: (attrs: Partial<BlockAttributes>) => send<BlockMatch[]>("POST", "/blocks/suggest", attrs),
//   uploadBlockImage: (blockId: number, file: File) => {
//     const form = new FormData();
//     form.append("file", file);
//     return request<Block>(`/blocks/${blockId}/images`, { method: "POST", body: form });
//   },
//   /** An object URL for a block image (fetched with the sign-in header); revoke it when done. */
//   blockImageUrl: async (blockId: number, imageId: number) =>
//     URL.createObjectURL(await (await fetchApi(`/blocks/${blockId}/images/${imageId}`)).blob()),
//   documents: (styleId: number) => get<StyleDocument[]>(`/styles/${styleId}/documents`),
//   uploadDocument: (styleId: number, file: File, kind: string) => {
//     const form = new FormData();
//     form.append("file", file);
//     form.append("kind", kind);
//     return request<StyleDocument>(`/styles/${styleId}/documents`, { method: "POST", body: form });
//   },

//   previewCosting: (styleId: number, inputs: CostingInput) =>
//     send<CostingResult>("POST", `/styles/${styleId}/costings/preview`, inputs),
//   priceLog: (styleId: number) => get<Costing[]>(`/styles/${styleId}/costings`),
//   saveCosting: (styleId: number, inputs: CostingInput, note: string, change_reason = "") =>
//     send<Costing>("POST", `/styles/${styleId}/costings`, { inputs, note, change_reason }),
//   reprice: (styleId: number, inputs: CostingInput) =>
//     send<{ inputs: CostingInput; changes: string[] }>("POST", `/styles/${styleId}/costings/reprice`, inputs),
//   extract: (styleId: number, documentIds: number[] = []) =>
//     send<TechPackExtract>("POST", `/styles/${styleId}/extract`, { document_ids: documentIds }),
//   similar: (styleId: number) => get<SimilarProduct[]>(`/styles/${styleId}/similar`),
//   productDataOptions: () => get<ProductDataOptions>("/product-data/options"),
//   setStatus: (styleId: number, revision: number, status: Exclude<CostingStatus, "draft">, note = "") =>
//     send<Costing>("PATCH", `/styles/${styleId}/costings/${revision}`, { status, note }),
// };

// Typed client for the FastAPI backend (proxied at /api by Vite).

export interface Customer { id: number; code: string; name: string; currency: string }

export interface Terms {
  basis: "markup" | "margin";
  fx_rate: number;
  overhead_pct: number;
  profit_pct: number;
  freight_pct: number;
  commission_pct: number;
  trade_discount_pct: number;
  retro_discount_pct: number;
  admin_pct: number;
  handling_india_pct: number;
  overseas_handling_pct: number;
  note?: string;
}

export interface Versioned { id: number; version: number; effective_from: string; note: string; created_at?: string }
export interface TermsOut extends Omit<Terms, "note">, Versioned { customer_id: number }

export interface YarnPrice extends Versioned { code: string; description: string; season: string; price_per_kg: number }
export interface FabricProcess extends Versioned { code: string; short_code: string; name: string; rate_per_kg: number }
export interface Trim extends Versioned {
  code: string; category: "sewing" | "packing"; group: string; description: string; uom: string; rate: number; wastage_pct: number;
}
export interface CpmRate extends Versioned { product_category: string; efficiency_pct: number; cpm: number }

export interface ShadeRate extends Versioned { code: string; treatment: "bleaching" | "dyeing"; shade: string; rate_per_kg: number }
export interface CurrencyRate extends Versioned { code: string; season: string; inr_per_unit: number }

export interface BlockComponent { sequence: number; component: string; fabric: string; consumption_g: number }
export interface BlockOperation { sequence: number; operation: string; standard_minutes: number; cost: number | null }
export const BLOCK_ATTRIBUTES = [
  ["product_category", "Product category"], ["collar", "Collar"], ["sleeve", "Sleeve"], ["placket", "Placket"],
  ["construction", "Construction"], ["embellishment", "Print / embroidery"],
] as const;
export type BlockAttributes = Record<(typeof BLOCK_ATTRIBUTES)[number][0], string>;
export interface BlockIn extends BlockAttributes {
  block_no: string; description: string; note: string; components: BlockComponent[]; operations: BlockOperation[];
}
export interface Block extends BlockIn { id: number; images: { id: number; filename: string }[] }
export interface BlockMatch { block: Block; confidence: number; matched: string[]; mismatched: string[] }

export interface TemplateStep { sequence: number; process_code: string; loss_pct: number; charged_on: "input" | "output" }
export interface ProcessTemplate { id: number; name: string; color_type: string; base_type: string; steps: TemplateStep[] }

export interface FabricRateResult {
  yarn_qty: number; yarn_amount: number; process_amount: number; rate: number;
  steps: { process_code: string; name: string; loss_pct: number; rate: number; input_qty: number; amount: number }[];
}

export type Role = "maker" | "checker" | "admin";
export interface User { id: number; username: string; email: string | null; has_password: boolean; name: string; role: Role; active: boolean; customer_ids: number[] }
export type UserIn = Omit<User, "id" | "has_password"> & { password?: string };
export interface UserRef { id: number; username: string; name: string }

/** What an enquiry is for. Flags only; no workflow behind them. */
export interface StyleFlags { costing_enquiry: boolean; submission_3d: boolean; sample_development: boolean }
export const STYLE_FLAGS: [keyof StyleFlags, string][] = [
  ["costing_enquiry", "Costing enquiry"], ["submission_3d", "3D submission"], ["sample_development", "Sample development"],
];

/** Tech pack analysis, per First Steps' checklist (sections A-H). */
/** A costed item the checklist's tick boxes don't size or count (badge, buttons, tape, elastic, label...). */
export interface Component { kind: string; item: string; quantity: string; size: string; specification: string }
export const BLANK_COMPONENT: Component = { kind: "", item: "", quantity: "", size: "", specification: "" };

export interface Garment {
  name: string; product_category: string;
  /** Set / outfit in the pack (blank for a single garment), colourway and block, as written. */
  set_name: string; colour: string; block: string;
  /** GSM as written: "200", or a range such as "280-300". */
  fabric_composition: string; fabric_construction: string; gsm: string; yarn_count: string;
  fabric_classification: string; shade: string;
  aop_colours: number | null; aop_repeat_size: string; aop_coverage_pct: number | null; aop_ground_colour: string; aop_technique: string;
  yarn_colours: number | null; stripe_width: string; stripe_repeat: string;
  finishes: string[]; neck: string; opening: string; features: string[];
  embellishments: string[]; print_technique: string; print_size: string; print_colours: number | null;
  print_position: string; print_coverage: string;
  embroidery_type: string; embroidery_stitch_count: number | null; embroidery_size: string; embroidery_colours: number | null;
  trims: string[];
  components: Component[]; notes: string;
  /** Details the user added that have no field of their own, e.g. "Care label" = "3 languages". */
  custom_fields: CustomField[];
  /** The garment's picture in the tech pack: which uploaded file and page (from 0), the area on it as
   *  "x0,y0,x1,y1" in thousandths of the page, and a caption. Blank when the AI found no picture. */
  picture: string; picture_box: string; picture_caption: string;
  picture_source: string; picture_member: string; picture_page: number | null;
}
export interface CustomField { name: string; value: string }
/** One fabric line of the tech pack, as read from it. */
export interface TechPackFabricLine {
  garment: string; part: string; fabric_code: string; composition: string; construction: string; gsm: string;
  colour_code: string; colour_name: string; print_reference: string; print_technique: string; line_text: string;
}
export interface ProductData {
  pack_type: string; pack_units?: string; garments: Garment[]; fabric_lines?: TechPackFabricLine[];
  style_no?: string; customer_season?: string; country_of_origin?: string;
  department?: string; gender_age?: string; size_range?: string; notes?: string;
}
export interface TechPackExtract { pack_description: string; customer: string; product_data: ProductData; uncertain: string[]; sources?: string[] }
/** The latest AI reading and unsaved edits, kept on the server until the product data is saved. */
/** How the latest AI reading of a style's tech pack is going. */
export interface Reading { status: "none" | "running" | "done" | "failed"; seconds: number; percent: number | null; finished_at: string | null; error: string }
export interface ProductDraft { product_data: ProductData; read: Omit<TechPackExtract, "product_data"> | null; saved_at?: string }
export const BLANK_FABRIC_LINE: TechPackFabricLine = {
  garment: "", part: "", fabric_code: "", composition: "", construction: "", gsm: "", colour_code: "", colour_name: "",
  print_reference: "", print_technique: "", line_text: "",
};
export type ProductDataOptions = Record<string, string[]>;
export const BLANK_GARMENT: Garment = {
  name: "", product_category: "", set_name: "", colour: "", block: "",
  fabric_composition: "", fabric_construction: "", gsm: "", yarn_count: "",
  fabric_classification: "", shade: "", aop_colours: null, aop_repeat_size: "", aop_coverage_pct: null,
  aop_ground_colour: "", aop_technique: "", yarn_colours: null, stripe_width: "", stripe_repeat: "", finishes: [],
  neck: "", opening: "", features: [], embellishments: [], print_technique: "", print_size: "", print_colours: null,
  print_position: "", print_coverage: "", embroidery_type: "", embroidery_stitch_count: null, embroidery_size: "",
  embroidery_colours: null, trims: [], components: [], notes: "", custom_fields: [],
  picture: "", picture_box: "", picture_caption: "", picture_source: "", picture_member: "", picture_page: null,
};

export type InquiryStatus = "draft" | "sent" | "confirmed" | "lost";
export const INQUIRY_STATUSES: InquiryStatus[] = ["draft", "sent", "confirmed", "lost"];

export interface Style extends StyleFlags {
  id: number; fsb_ref: string; customer_id: number; customer: Customer;
  department: string; line: string; season: string; phase: string; pack_description: string; created_at?: string;
  inquiry_date: string | null; reference_no: string; inquiry_status: InquiryStatus;
  block_id: number | null; block: { id: number; block_no: string; description: string } | null; cloned_from_id: number | null;
  product_data: ProductData | null; product_draft?: ProductDraft | null; missing: string[];
}
export type StyleIn = Omit<Style, "id" | "fsb_ref" | "customer" | "created_at" | "block" | "cloned_from_id" | "product_data" | "product_draft" | "missing">;
export type StyleUpdate = Partial<Pick<Style, keyof StyleFlags | "inquiry_date" | "reference_no" | "inquiry_status" | "block_id" | "pack_description" | "product_data">>
  & { product_draft?: Omit<ProductDraft, "saved_at"> | null };

export interface SimilarProduct {
  style: Style; score: number; differences: string[]; revision: number | null; landed_fc: number | null; production_cost: number | null;
  /** Reaches the minimum match of the matching settings. */
  similar: boolean;
}
/** How similar products are found: garment fields compared, pack type, GSM tolerance, minimum match (0-1). */
export interface MatchingSettings { criteria: string[]; pack_type: boolean; gsm_tolerance: number; min_score: number; limit: number }

export interface StyleDocument { id: number; kind: string; filename: string; uploaded_at?: string }

export interface FabricLine {
  description: string; consumption_kg: number; rate_per_kg: number; process_template_id?: number | null;
  component?: string; base_rate_per_kg?: number | null; shade_code?: string | null;
}
export interface MaterialLine { description: string; consumption: number; rate: number; wastage_pct: number; trim_id?: number | null }
export interface SamLine { article: string; sam: number }
export interface OperationLine { operation: string; standard_minutes: number; cost: number | null }

export interface CostingInput {
  fabrics: FabricLine[];
  fabric_wastage_pct: number;
  trims: MaterialLine[];
  packing: MaterialLine[];
  sam: SamLine[];
  operations?: OperationLine[];
  cpm: number;
  cpm_rate_id?: number | null;
  applique_emb: number;
  print: number;
  testing: number;
  cmt_special: number;
  misc: number;
  terms?: Terms | null;
  terms_id?: number | null;
  quoted_price_fc?: number | null;
  base_style_id?: number | null;
  base_revision?: number | null;
}

export interface CostLine { key: string; label: string; amount: number; amount_fc: number; pct: number | null; is_total: boolean }
export interface CostingResult {
  lines: CostLine[]; fabric_rates?: { description: string; rate_per_kg: number; shade_rate: number }[]; fx_rate: number; terms_id: number | null; basis: string;
  total_sam: number; fob: number; fob_fc: number; landed: number; landed_fc: number;
}

export type CostingStatus = "draft" | "submitted" | "approved" | "rejected" | "released";
export interface Costing {
  id: number; style_id: number; revision: number; status: CostingStatus; note: string;
  inputs: CostingInput; result: CostingResult; fob: number; landed_fc: number; created_at?: string;
  created_by: UserRef | null; reviewed_by: UserRef | null; reviewed_at: string | null; review_note: string; change_reason: string;
}

export interface CompareColumn {
  style: Style; revision: number | null; status: CostingStatus | null; currency: string;
  total_sam: number; fabric_kg: number; amounts: Record<string, number>; landed_fc: number | null;
}
export interface CompareOut { lines: [string, string, boolean][]; columns: CompareColumn[] }

export class ApiError extends Error {}

// Signed in by a cookie the browser sends by itself and scripts cannot read; see backend/app/auth.py.
let onSignedOut: () => void = () => {};

export const session = {
  onSignedOut(handler: () => void) { onSignedOut = handler; },
};

/** One value the server refused, as "password: string should have at most 200 characters". What was typed is left out. */
const invalidField = ({ loc, msg }: { loc: (string | number)[]; msg: string }) =>
  `${loc.slice(1).join(" ")}: ${msg.charAt(0).toLowerCase()}${msg.slice(1)}`;

const fetchApi = async (path: string, init?: RequestInit) => checked(await fetch(`/api${path}`, init));

async function checked(res: Response): Promise<Response> {
  if (res.status === 401) onSignedOut();
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail
        : Array.isArray(body.detail) ? body.detail.map(invalidField).join("; ") : JSON.stringify(body.detail);
    } catch { /* non-JSON error */ }
    throw new ApiError(detail);
  }
  return res;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  return (await fetchApi(path, init)).json() as Promise<T>;
}

/** Send a form with files; `onSent` hears how much of it (0 to 1) has gone, which fetch cannot tell. */
async function sendForm<T>(path: string, form: FormData, onSent: (part: number) => void): Promise<T> {
  const res = await new Promise<Response>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `/api${path}`);
    xhr.upload.onprogress = (e) => { if (e.lengthComputable) onSent(e.loaded / e.total); };
    xhr.onload = () => resolve(new Response(xhr.responseText, { status: xhr.status, statusText: xhr.statusText }));
    xhr.onerror = () => reject(new Error("could not reach the server"));
    xhr.send(form);
  });
  return (await checked(res)).json() as Promise<T>;
}

/** Upload files one after another. `onProgress` gets the percentage of all their bytes sent and the file's number
 *  (from 0). Returns what could not be uploaded, as "name (reason)". */
export async function uploadAll(styleId: number, files: File[], kind: string,
                                onProgress: (percent: number, n: number) => void): Promise<string[]> {
  const total = files.reduce((sum, f) => sum + f.size, 0) || 1;
  const failed: string[] = [];
  let before = 0;
  for (const [n, f] of files.entries()) {
    // 100% is for when the server has stored the last file.
    const report = (part: number) => onProgress(Math.min(99, Math.floor((100 * (before + part * f.size)) / total)), n);
    report(0);
    try {
      await api.uploadDocument(styleId, f, kind, report);
    } catch (e) {
      failed.push(`${f.name} (${(e as Error).message})`);
    }
    before += f.size;
  }
  return failed;
}

/** Download a file from the API (with the sign-in header) and save it in the browser. */
async function download(path: string, fallbackName: string) {
  const res = await fetchApi(path);
  const name = /filename="([^"]+)"/.exec(res.headers.get("Content-Disposition") ?? "")?.[1] ?? fallbackName;
  const url = URL.createObjectURL(await res.blob());
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  a.click();
  URL.revokeObjectURL(url);
}


const get = <T,>(path: string) => request<T>(path);
const send = <T,>(method: string, path: string, body: unknown) =>
  request<T>(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

export const api = {
  me: () => get<User>("/me"),
  login: (email: string, password: string) => send<User>("POST", "/login", { email, password }),
  logout: () => fetchApi("/logout", { method: "POST" }),
  users: () => get<User[]>("/users"),
  createUser: (u: UserIn) => send<User>("POST", "/users", u),
  updateUser: (id: number, u: UserIn) => send<User>("PUT", `/users/${id}`, u),

  customers: () => get<Customer[]>("/customers"),
  createCustomer: (c: Omit<Customer, "id">) => send<Customer>("POST", "/customers", c),
  terms: (customerId: number) => get<TermsOut[]>(`/customers/${customerId}/terms`),
  addTerms: (customerId: number, t: Terms) => send<TermsOut>("POST", `/customers/${customerId}/terms`, t),

  masterList: <T,>(path: string, allVersions = false) => get<T[]>(`${path}${allVersions ? "?all_versions=true" : ""}`),
  masterCreate: <T,>(path: string, body: unknown) => send<T>("POST", path, body),
  masterHistory: <T,>(path: string, id: number) => get<T[]>(`${path}/${id}/history`),

  templates: () => get<ProcessTemplate[]>("/process-templates"),
  fabricRate: (body: { yarn_price: number; template_id: number; rate_overrides?: Record<string, number> }) =>
    send<FabricRateResult>("POST", "/fabric-rate", body),

  styles: (status = "") => get<Style[]>(`/styles${status ? `?status=${status}` : ""}`),
  style: (id: number) => get<Style>(`/styles/${id}`),
  createStyle: (s: StyleIn) => send<Style>("POST", "/styles", s),
  updateStyle: (id: number, changes: StyleUpdate) => send<Style>("PATCH", `/styles/${id}`, changes),
  cloneStyle: (id: number, body: { pack_description?: string; reference_no?: string }) =>
    send<Style>("POST", `/styles/${id}/clone`, body),
  compare: (ids: number[]) => get<CompareOut>(`/compare?${ids.map((i) => `ids=${i}`).join("&")}`),
  exportCosting: (styleId: number, revision: number, currency = "") =>
    download(`/styles/${styleId}/costings/${revision}/export.xlsx${currency ? `?currency=${currency}` : ""}`, "cost-sheet.xlsx"),

  blocks: (q = "") => get<Block[]>(`/blocks${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  block: (id: number) => get<Block>(`/blocks/${id}`),
  createBlock: (b: BlockIn) => send<Block>("POST", "/blocks", b),
  updateBlock: (id: number, b: BlockIn) => send<Block>("PUT", `/blocks/${id}`, b),
  suggestBlocks: (attrs: Partial<BlockAttributes>) => send<BlockMatch[]>("POST", "/blocks/suggest", attrs),
  uploadBlockImage: (blockId: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<Block>(`/blocks/${blockId}/images`, { method: "POST", body: form });
  },
  /** An object URL for a block image (fetched with the sign-in header); revoke it when done. */
  blockImageUrl: async (blockId: number, imageId: number) =>
    URL.createObjectURL(await (await fetchApi(`/blocks/${blockId}/images/${imageId}`)).blob()),
  /** An uploaded document's file, fetched with the sign-in header: shown in the browser where it can be, else a
   *  download. */
  documentFile: async (styleId: number, documentId: number) =>
    (await fetchApi(`/styles/${styleId}/documents/${documentId}/file`)).blob(),
  /** An object URL for a garment's picture cut from its tech pack page (fetched with the sign-in header); revoke
   *  it when done. Null when the garment has no picture. */
  garmentPictureUrl: async (styleId: number, g: Garment): Promise<string | null> => {
    if (!g.picture_source) return null;
    const q = new URLSearchParams({ source: g.picture_source, page: String(g.picture_page ?? 0),
                                    member: g.picture_member ?? "", box: g.picture_box ?? "" });
    return URL.createObjectURL(await (await fetchApi(`/styles/${styleId}/garment-picture?${q}`)).blob());
  },
  documents: (styleId: number) => get<StyleDocument[]>(`/styles/${styleId}/documents`),
  uploadDocument: (styleId: number, file: File, kind: string, onSent: (part: number) => void) => {
    const form = new FormData();
    form.append("file", file);
    form.append("kind", kind);
    return sendForm<StyleDocument>(`/styles/${styleId}/documents`, form, onSent);
  },

  previewCosting: (styleId: number, inputs: CostingInput) =>
    send<CostingResult>("POST", `/styles/${styleId}/costings/preview`, inputs),
  priceLog: (styleId: number) => get<Costing[]>(`/styles/${styleId}/costings`),
  saveCosting: (styleId: number, inputs: CostingInput, note: string, change_reason = "") =>
    send<Costing>("POST", `/styles/${styleId}/costings`, { inputs, note, change_reason }),
  reprice: (styleId: number, inputs: CostingInput) =>
    send<{ inputs: CostingInput; changes: string[] }>("POST", `/styles/${styleId}/costings/reprice`, inputs),
  /** Start the AI reading; it runs on the server. Follow it with `reading`; the result is the style's product_draft. */
  startReading: (styleId: number) => send<Reading>("POST", `/styles/${styleId}/extract`, {}),
  reading: (styleId: number) => get<Reading>(`/styles/${styleId}/extract`),
  similar: (styleId: number) => get<SimilarProduct[]>(`/styles/${styleId}/similar`),
  /** A first costing sheet for a new product, prepared from the product data and priced from the masters. */
  newProductCosting: (styleId: number) =>
    send<{ inputs: CostingInput; changes: string[] }>("POST", `/styles/${styleId}/costings/new-product`, {}),
  matchingSettings: () => get<MatchingSettings>("/matching-settings"),
  setMatchingSettings: (body: MatchingSettings) => send<MatchingSettings>("PUT", "/matching-settings", body),
  productDataOptions: () => get<ProductDataOptions>("/product-data/options"),
  setStatus: (styleId: number, revision: number, status: Exclude<CostingStatus, "draft">, note = "") =>
    send<Costing>("PATCH", `/styles/${styleId}/costings/${revision}`, { status, note }),
};