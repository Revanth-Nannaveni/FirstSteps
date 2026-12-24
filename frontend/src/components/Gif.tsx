/** An animation from scripts/make_login_gifs.py; a still picture for people who ask for less motion. */
export default function Gif({ name, phone, width, height }: { name: string; phone?: string; width: number; height: number }) {
  return (
    <picture>
      {phone && <source srcSet={`/login/${phone}.png`} media="(max-width: 560px) and (prefers-reduced-motion: reduce)" />}
      <source srcSet={`/login/${name}.png`} media="(prefers-reduced-motion: reduce)" />
      {phone && <source srcSet={`/login/${phone}.gif`} media="(max-width: 560px)" />}
      <img src={`/login/${name}.gif`} width={width} height={height} alt="" />
    </picture>
  );
}

/** The loading bar: the sign-in page's baby footprints walking across, with what is happening below them. */
export function WalkingSteps({ children }: { children: string }) {
  return (
    <div className="walking-steps">
      <div role="progressbar" aria-label="Working"><Gif name="steps" phone="steps-short" width={1280} height={58} /></div>
      <div className="small muted">{children}</div>
    </div>
  );
}
