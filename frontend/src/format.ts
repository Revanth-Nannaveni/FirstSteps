const inr = new Intl.NumberFormat("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const usd = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 3 });

export const fmtInr = (n: number) => inr.format(n);
export const fmtFc = (n: number) => usd.format(n);
export const fmtPct = (n: number | null) => (n ? `${n}%` : "");
export const fmtDate = (s?: string) => (s ? new Date(s).toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" }) : "");

/** Parse a number input, treating blanks as 0. */
export const num = (v: string) => (v.trim() === "" ? 0 : Number(v));
