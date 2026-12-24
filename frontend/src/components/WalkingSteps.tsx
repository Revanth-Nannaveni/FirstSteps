import Gif from "./Gif";

/** A baby's footprint walking to the right, as drawn in scripts/make_login_gifs.py. */
function Footprint({ x, left, state }: { x: number; left: boolean; state: "done" | "next" | "ahead" }) {
  return (
    <g className={`step ${state}`} transform={`translate(${x} ${left ? 18 : 40}) scale(1 ${left ? 1 : -1})`}>
      <ellipse cx="-9" rx="6.6" ry="6" /><ellipse cx="-2" cy="-.8" rx="9" ry="5.8" /><ellipse cx="5" rx="7.500" ry="8" />
      <circle cx="16.4" cy="5.4" r="3.5" /><circle cx="17.6" cy=".2" r="2.6" /><circle cx="16.6" cy="-3.8" r="2.3" />
      <circle cx="14.4" cy="-7" r="2.1" /><circle cx="11.4" cy="-9.4" r="1.8" />
    </g>
  );
}

function Path({ percent, steps, className }: { percent: number; steps: number; className: string }) {
  const done = Math.floor((percent / 100) * steps);
  return (
    <svg className={className} viewBox={`0 0 ${steps * 51} 58`} aria-hidden="true">
      {Array.from({ length: steps }, (_, i) => (
        <Footprint key={i} x={20 + i * 51} left={i % 2 === 1} state={i < done ? "done" : i === done ? "next" : "ahead"} />
      ))}
    </svg>
  );
}

/** The loading bar: the sign-in page's baby footprints, walked as far as the work is, with what is happening below.
 *  Without a percentage they just keep walking. */
export default function WalkingSteps({ percent, children }: { percent: number | null; children: string }) {
  return (
    <div className="walking-steps">
      <div className="walking-row" role="progressbar" aria-label="Working" aria-valuemin={0} aria-valuemax={100}
           aria-valuenow={percent ?? undefined}>
        {percent == null
          ? <Gif name="steps" phone="steps-short" width={1280} height={58} />
          : <><Path percent={percent} steps={20} className="wide" /><Path percent={percent} steps={10} className="narrow" /><b>{percent}%</b></>}
      </div>
      <div className="small muted">{children}</div>
    </div>
  );
}
