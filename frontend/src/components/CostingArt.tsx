/** Costing pictures for the sign-in page, in the same flat style as BabyGarments. The amounts are made up. */
import type { ReactNode } from "react";

const INK = "#212121", ORANGE = "#f16338", PEACH = "#fbd9cc", GREY = "#d9dadb", CHARCOAL = "#5d6163";

const Art = ({ box, children }: { box: string; children: ReactNode }) => (
  <svg viewBox={box} role="presentation">
    <g stroke={INK} strokeWidth="2.2" strokeLinejoin="round" strokeLinecap="round" fill="none">{children}</g>
  </svg>
);

const text = { stroke: "none", fill: INK, fontFamily: "inherit" } as const;

const LINES: [string, number][] = [["Fabric", 92], ["Trims", 14], ["CMT", 38], ["Packing", 6]];

/** A cost sheet that fills in line by line and ends with the total (animated in styles.css). */
export const CostSheet = () => (
  <Art box="0 0 180 226">
    <rect x="10" y="16" width="160" height="204" rx="10" fill="#fff" />
    <path fill={ORANGE} d="M10 54V26Q10 16 20 16H160Q170 16 170 26V54Z" />
    <rect x="62" y="6" width="56" height="20" rx="6" fill={GREY} />
    <text {...text} x="90" y="46" fontSize="15" fontWeight="700" textAnchor="middle" style={{ fill: "#fff" }}>Cost sheet</text>
    {LINES.map(([name, amount], i) => (
      <g key={name} className="cost-line" style={{ animationDelay: `${i * 0.9}s` }}>
        <text {...text} x="24" y={80 + i * 25} fontSize="14">{name}</text>
        <text {...text} x="156" y={80 + i * 25} fontSize="14" textAnchor="end">₹ {amount}</text>
        <path d={`M24 ${87 + i * 25}H156`} strokeWidth="1" stroke={GREY} />
      </g>
    ))}
    <g className="cost-line" style={{ animationDelay: `${LINES.length * 0.9}s` }}>
      <rect x="20" y="174" width="140" height="32" rx="7" fill={PEACH} strokeWidth="1.6" />
      <text {...text} x="30" y="195" fontSize="15" fontWeight="700">Total</text>
      <text {...text} x="150" y="195" fontSize="16" fontWeight="700" textAnchor="end">₹ {LINES.reduce((sum, [, amount]) => sum + amount, 0)}</text>
    </g>
  </Art>
);

export const Calculator = () => (
  <Art box="0 0 160 216">
    <rect x="8" y="8" width="144" height="200" rx="16" fill={CHARCOAL} />
    <rect x="22" y="24" width="116" height="42" rx="7" fill="#fff" />
    <text {...text} x="130" y="54" fontSize="25" fontWeight="700" textAnchor="end">150.00</text>
    {["7", "8", "9", "÷", "4", "5", "6", "×", "1", "2", "3", "−", "0", "%", "=", "+"].map((key, i) => {
      const x = 22 + (i % 4) * 30, y = 80 + Math.floor(i / 4) * 30, accent = i % 4 === 3 || key === "=";
      return (
        <g key={key}>
          <rect x={x} y={y} width="26" height="24" rx="6" fill={accent ? ORANGE : "#f4f4f4"} strokeWidth="1.6" />
          <text {...text} x={x + 13} y={y + 17} fontSize="14" fontWeight="700" textAnchor="middle" style={{ fill: accent ? "#fff" : INK }}>{key}</text>
        </g>
      );
    })}
  </Art>
);

export const Coins = () => (
  <Art box="0 0 180 130">
    {[[54, 4], [118, 2]].map(([x, count]) => Array.from({ length: count }, (_, i) => {
      const y = 104 - i * 15;
      return (
        <g key={`${x}-${i}`}>
          <path fill={ORANGE} d={`M${x - 36} ${y}V${y + 13}A36 11 0 0 0 ${x + 36} ${y + 13}V${y}Z`} />
          <ellipse cx={x} cy={y} rx="36" ry="11" fill={PEACH} />
        </g>
      );
    }))}
    <text {...text} x="54" y="64" fontSize="13" fontWeight="700" textAnchor="middle">₹</text>
    <circle cx="142" cy="52" r="24" fill="#fff" /><circle cx="142" cy="52" r="17" strokeWidth="1.4" stroke={ORANGE} />
    <text {...text} x="142" y="60" fontSize="23" fontWeight="700" textAnchor="middle">$</text>
  </Art>
);

export const PriceTag = () => (
  <Art box="0 0 180 130">
    <path d="M44 62C20 50 14 26 34 10" stroke={ORANGE} />
    <path fill="#fff" d="M34 66L64 34H156Q166 34 166 44V88Q166 98 156 98H64Z" />
    <path fill={ORANGE} d="M34 66L64 34H76V98H64Z" />
    <circle cx="54" cy="66" r="6" fill="#fff" />
    <text {...text} x="121" y="62" fontSize="13" textAnchor="middle">FOB</text>
    <text {...text} x="121" y="84" fontSize="20" fontWeight="700" textAnchor="middle">$ 1.70</text>
  </Art>
);

/** Spools of sewing thread. */
export const Threads = () => (
  <Art box="0 0 180 130">
    {[[14, ORANGE], [68, GREY], [122, PEACH]].map(([x, thread]) => (
      <g key={x} transform={`translate(${x} ${x === 68 ? 4 : 16})`}>
        <rect x="6" y="14" width="32" height="76" fill={thread as string} />
        {[26, 38, 50, 62, 74].map((y) => <path key={y} d={`M6 ${y + 4}L38 ${y - 3}`} strokeWidth="1.3" />)}
        <rect x="0" y="4" width="44" height="12" rx="4" fill="#fff" /><rect x="0" y="88" width="44" height="12" rx="4" fill="#fff" />
      </g>
    ))}
  </Art>
);
