import { verdictKind } from "../lib/pipeline";

const WORDS = { supported: "SUPPORTED", refuted: "REFUTED", inconclusive: "INCONCLUSIVE" } as const;

/** Rubber stamp of the judged verdict (the backend gate decides it; the script only claims): double border, mono caps, uneven ink through an SVG filter. Lands with a 180 ms scale-down. */
export default function Stamp({ verdict, claimed }: { verdict: string; claimed?: string }) {
  const kind = verdictKind(verdict);
  const showClaim = !!claimed && verdictKind(claimed) !== kind;
  return (
    <>
      <svg width="0" height="0" className="sr-only" aria-hidden="true" focusable="false">
        <filter id="stamp-ink" x="-5%" y="-5%" width="110%" height="110%">
          <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="4" result="noise" />
          <feColorMatrix
            in="noise"
            type="matrix"
            values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  4.5 0 0 0 -0.8"
            result="holes"
          />
          <feComposite in="SourceGraphic" in2="holes" operator="in" />
        </filter>
      </svg>
      <div className="stamp-stack">
        <div className={`stamp ${kind}`} role="img" aria-label={`Verdict: ${kind}`}>
          <span className="stamp-ring">{WORDS[kind]}</span>
        </div>
        {showClaim && <p className="stamp-claim">script claimed: {claimed}</p>}
      </div>
    </>
  );
}
