import { useState } from "react";

import { api, type User } from "../api";
import { Beanie, Bodysuit, Booties, Dress, Sleepsuit, Sweatshirt } from "../components/BabyGarments";
import { Calculator, Coins, CostSheet, PriceTag, Threads } from "../components/CostingArt";

/** The clients along the bottom. A logo is a file in public/login/clients; without one the name is shown. */
const CLIENTS: { name: string; logo?: string }[] = [
  { name: "H&M", logo: "hm" },
  { name: "Next", logo: "next" },
  { name: "George" },
  { name: "Primark", logo: "primark" },
  { name: "Target", logo: "target" },
  { name: "Carter's", logo: "carters" },
  { name: "M&S", logo: "ms" },
  { name: "John Lewis" },
  { name: "Mothercare", logo: "mothercare" },
  { name: "Gerber Childrenswear" },
];

/** A photo from the First Steps website, as a print with a white border. */
const Photo = ({ name }: { name: string }) => <img className="login-photo" src={`/login/photos/${name}.jpg`} width={480} height={350} alt="" />;

/** An animation from scripts/make_login_gifs.py; a still picture for people who ask for less motion. */
function Gif({ name, phone, width, height }: { name: string; phone?: string; width: number; height: number }) {
  return (
    <picture>
      {phone && <source srcSet={`/login/${phone}.png`} media="(max-width: 560px) and (prefers-reduced-motion: reduce)" />}
      <source srcSet={`/login/${name}.png`} media="(prefers-reduced-motion: reduce)" />
      {phone && <source srcSet={`/login/${phone}.gif`} media="(max-width: 560px)" />}
      <img src={`/login/${name}.gif`} width={width} height={height} alt="" />
    </picture>
  );
}

/** Sign-in by email and password, over a background of garments, their costing and the clients First Steps makes them for. */
export default function SignInPage({ onSignedIn }: { onSignedIn: (user: User) => void }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [shown, setShown] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function signIn(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onSignedIn(await api.login(email, password));
    } catch (err) {
      const message = (err as Error).message;
      setError(message.charAt(0).toUpperCase() + message.slice(1) + ".");
      setBusy(false);
    }
  }

  return (
    <div className="login">
      <div className="login-art" aria-hidden="true">
        <div className="login-garment g1"><Sleepsuit id="p1" print="stars" ground="#ffffff" ink="#f16338" trim="#f16338" /></div>
        <div className="login-garment g2"><Dress id="p2" print="hearts" ground="#f16338" ink="#ffd9cb" trim="#ffffff" /></div>
        <div className="login-garment g3"><Beanie id="p3" print="stripes" ground="#d9dadb" ink="#8f9293" trim="#f16338" /></div>
        <div className="login-garment g4"><CostSheet /></div>
        <div className="login-garment g5"><Bodysuit id="p5" print="leaves" ground="#ffffff" ink="#8f9293" trim="#f16338" /></div>
        <div className="login-garment g6"><Sweatshirt id="p6" print="dots" ground="#fbd9cc" ink="#ffffff" trim="#f16338" /></div>
        <div className="login-garment g7"><Booties id="p7" print="dots" ground="#f16338" ink="#ffd9cb" trim="#d9dadb" /></div>
        <div className="login-garment g8"><Calculator /></div>
        <div className="login-garment g9"><Coins /></div>
        <div className="login-garment g10"><PriceTag /></div>
        <div className="login-garment g11"><Photo name="embroidery-hall" /></div>
        <div className="login-garment g12"><Photo name="fabric-store" /></div>
        <div className="login-garment g13"><Photo name="embroidery" /></div>
        <div className="login-garment g14"><Photo name="factory" /></div>
        <div className="login-garment g15"><Threads /></div>
      </div>

      <main className="login-center">
        <form className="login-card" onSubmit={signIn}>
          <div className="login-head">
            <img className="login-logo" src="/login/first-steps.png" width={242} height={100} alt="First Steps Babywear Pvt. Ltd." />
            <Gif name="sewing" width={130} height={90} />
          </div>
          <div className="login-about">Garment pre-costing, from tech pack to price</div>
          <h1>Sign in to continue</h1>
          {error && <div className="error" role="alert">{error}</div>}
          <label htmlFor="login-email">Email</label>
          <div className="login-input">
            <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2.500" /><path d="M3.500 7.500L12 13l8.500-5.500" /></svg>
            <input id="login-email" type="text" inputMode="email" autoComplete="username" autoCapitalize="none" spellCheck={false}
                   placeholder="name@firststeps.biz" autoFocus required value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <label htmlFor="login-password">Password</label>
          <div className="login-input">
            <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2.500" /><path d="M8 11V8a4 4 0 018 0v3" /></svg>
            <input id="login-password" type={shown ? "text" : "password"} autoComplete="current-password" required
                   value={password} onChange={(e) => setPassword(e.target.value)} />
            <button type="button" className="login-show" aria-pressed={shown} aria-label={shown ? "Hide password" : "Show password"}
                    onClick={() => setShown(!shown)}>{shown ? "Hide" : "Show"}</button>
          </div>
          <button className="login-submit" type="submit" disabled={busy}>
            {busy ? "Signing in…" : <>Sign in <span aria-hidden="true">→</span></>}
          </button>
        </form>
      </main>

      <footer className="login-clients">
        <div>
          <Gif name="steps" phone="steps-short" width={1280} height={58} />
          <span>Our clients</span>
          <ul>{CLIENTS.map(({ name, logo }) => (
          <li key={name}>{logo ? <img src={`/login/clients/${logo}.svg`} alt={name} /> : name}</li>
        ))}</ul>
        </div>
      </footer>
    </div>
  );
}
