/** Baby garments drawn as flat sketches for the sign-in page. Our own drawings, not customers' artwork. */
import type { ReactNode } from "react";

const INK = "#212121";

type Print = "stars" | "stripes" | "dots" | "hearts" | "check" | "leaves";

/** A repeating print in one garment's colours. `id` must be unique on the page. */
function PrintFill({ id, print, ground, ink }: { id: string; print: Print; ground: string; ink: string }) {
  const motif: Record<Print, ReactNode> = {
    stars: <path d="M12 5l1.8 4.2 4.5.4-3.4 3 1 4.4-3.9-2.3-3.9 2.3 1-4.4-3.4-3 4.5-.4z" fill={ink} />,
    stripes: <rect y="0" width="28" height="7" fill={ink} />,
    dots: <><circle cx="7" cy="7" r="2.6" fill={ink} /><circle cx="21" cy="21" r="2.6" fill={ink} /></>,
    hearts: <path d="M14 20C6 14 6 8 10 8c2 0 3.500 1.200 4 3 .5-1.800 2-3 4-3 4 0 4 6-4 12z" fill={ink} />,
    check: <><rect x="0" width="5" height="28" fill={ink} opacity=".55" /><rect y="0" width="28" height="5" fill={ink} opacity=".55" /></>,
    leaves: <><path d="M6 14C6 7 11 5 14 4c1 5-1 10-8 10z" fill={ink} /><path d="M18 26c0-6 4-8 7-9 1 5-1 9-7 9z" fill={ink} /></>,
  };
  const size = print === "stripes" ? 14 : 28;
  return (
    <pattern id={id} width={size} height={size} patternUnits="userSpaceOnUse">
      <rect width={size} height={size} fill={ground} />
      {motif[print]}
    </pattern>
  );
}

interface GarmentProps { id: string; print: Print; ground: string; ink: string; trim: string }

function Sketch({ children, label, ...p }: GarmentProps & { children: (fill: string) => ReactNode; label: string }) {
  return (
    <svg viewBox="0 0 200 220" role="presentation" data-garment={label}>
      <defs><PrintFill id={p.id} print={p.print} ground={p.ground} ink={p.ink} /></defs>
      <g stroke={INK} strokeWidth="2.200" strokeLinejoin="round" strokeLinecap="round" fill="none">{children(`url(#${p.id})`)}</g>
    </svg>
  );
}

const Snaps = ({ at }: { at: [number, number][] }) => (
  <>{at.map(([x, y]) => <circle key={`${x}-${y}`} cx={x} cy={y} r="2.600" fill="#fff" strokeWidth="1.400" />)}</>
);

export const Bodysuit = (p: GarmentProps) => (
  <Sketch {...p} label="bodysuit">{(fill) => (
    <>
      <path fill={fill} d="M70 24Q100 50 130 24L152 34 186 76 162 98 147 84 147 148Q142 172 118 186L114 202 86 202 82 186Q58 172 53 148L53 84 38 98 14 76 48 34Z" />
      <path stroke={p.trim} strokeWidth="7" d="M70 25Q100 51 130 25" />
      <path d="M66 26Q100 60 134 26M70 24Q100 46 130 24" />
      <path stroke={p.trim} strokeWidth="6" d="M54 150Q60 172 82 185M146 150Q140 172 118 185M18 78L38 95M182 78L162 95" />
      <path d="M60 144Q66 166 88 180M140 144Q134 166 112 180M84 192H116" />
      <Snaps at={[[91, 197], [100, 197], [109, 197]]} />
    </>
  )}</Sketch>
);

export const Sleepsuit = (p: GarmentProps) => (
  <Sketch {...p} label="sleepsuit">{(fill) => (
    <>
      <path fill={fill} d="M74 16Q100 36 126 16L148 26 190 92 170 104 146 74 147 126 156 194Q156 210 140 210L122 210Q112 210 111 200L103 142 97 142 89 200Q88 210 78 210L60 210Q44 210 44 194L53 126 54 74 30 104 10 92 52 26Z" />
      <path stroke={p.trim} strokeWidth="6" d="M74 17Q100 37 126 17M14 93L30 102M186 93L170 102" />
      <path d="M70 18Q100 45 130 18M103 34L103 120Q106 150 128 208" />
      <path d="M48 186Q68 178 90 188M152 186Q132 178 110 188" />
      <Snaps at={[[103, 48], [103, 66], [103, 84], [103, 102], [105, 124], [110, 150], [116, 174]]} />
    </>
  )}</Sketch>
);

export const Dress = (p: GarmentProps) => (
  <Sketch {...p} label="dress">{(fill) => (
    <>
      <path fill={fill} d="M74 20Q100 44 126 20L144 28Q172 34 172 58L150 72 138 62 138 92 180 184Q160 194 140 187T100 188 60 187 20 184L62 92 62 62 50 72 28 58Q28 34 56 28Z" />
      <path stroke={p.trim} strokeWidth="6" d="M74 21Q100 45 126 21M63 93Q100 103 137 93" />
      <path d="M70 22Q100 53 130 22M62 88Q100 98 138 88M61 98Q100 108 139 98M30 166Q60 176 100 170T170 166" />
      <path d="M78 106L70 160M100 108L100 162M122 106L130 160" strokeWidth="1.300" opacity=".6" />
      <path fill={p.trim} d="M100 96C88 84 78 88 80 97S90 106 100 98C110 106 118 106 120 97S112 84 100 96ZM98 99L90 118 98 114 100 102 102 114 110 118 102 99Z" />
    </>
  )}</Sketch>
);

export const Sweatshirt = (p: GarmentProps) => (
  <Sketch {...p} label="sweatshirt">{(fill) => (
    <>
      <path fill={fill} d="M70 28Q100 48 130 28L154 38 190 128 164 140 147 96 147 164 53 164 53 96 36 140 10 128 46 38Z" />
      <path fill={p.trim} d="M53 162H147V178H53ZM10 128L36 140 32 152 5 139ZM190 128L164 140 168 152 195 139ZM70 28Q100 48 130 28L136 31Q100 60 64 31Z" />
      <path d="M64 164V177M76 164V177M88 164V177M100 164V177M112 164V177M124 164V177M136 164V177" strokeWidth="1.200" />
      <circle cx="82" cy="88" r="9" fill="#fff" /><circle cx="118" cy="88" r="9" fill="#fff" />
      <circle cx="100" cy="106" r="25" fill="#fff" />
      <circle cx="91" cy="102" r="2" fill={INK} /><circle cx="109" cy="102" r="2" fill={INK} />
      <path d="M96 111H104L100 115ZM100 115V119Q96 123 92 120M100 119Q104 123 108 120" strokeWidth="1.600" fill={INK} fillOpacity="0" />
    </>
  )}</Sketch>
);

export const Beanie = (p: GarmentProps) => (
  <Sketch {...p} label="beanie">{(fill) => (
    <>
      <circle cx="54" cy="68" r="19" fill={p.trim} /><circle cx="146" cy="68" r="19" fill={p.trim} />
      <path fill={fill} d="M36 146Q34 56 100 54 166 56 164 146Z" />
      <rect x="28" y="140" width="144" height="34" rx="12" fill={p.trim} />
      <path d="M46 142V172M64 142V172M82 142V172M100 142V172M118 142V172M136 142V172M154 142V172" strokeWidth="1.300" />
    </>
  )}</Sketch>
);

export const Booties = (p: GarmentProps) => (
  <Sketch {...p} label="booties">{(fill) => (
    <>
      {[[0, 0], [84, 34]].map(([x, y]) => (
        <g key={x} transform={`translate(${x} ${y})`}>
          <path fill={fill} d="M22 62H72V104Q108 108 108 134 108 146 96 146H34Q22 146 22 134Z" />
          <path fill={p.trim} d="M17 46H77V66H17ZM22 136H108Q107 148 96 148H34Q23 148 22 136Z" />
          <path d="M29 47V65M41 47V65M53 47V65M65 47V65" strokeWidth="1.300" />
          <path fill={p.trim} d="M72 88C62 78 54 82 57 89S66 96 72 90C78 96 86 96 87 89S82 78 72 88Z" />
        </g>
      ))}
    </>
  )}</Sketch>
);
