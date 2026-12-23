import { verdictKind } from "../lib/pipeline";

const WORDS = { supported: "SUPPORTED", refuted: "REFUTED", inconclusive: "INCONCLUSIVE" } as const;

/** Rubber stamp: double border, mono caps, uneven ink through an SVG filter. Lands with a 180 ms scale-down. */
export default function Stamp({ verdict }: { verdict: string }) {
  const kind = verdictKind(verdict);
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
      <div className={`stamp ${kind}`} role="img" aria-label={`Verdict: ${kind}`}>
        <span className="stamp-ring">{WORDS[kind]}</span>
      </div>
    </>
  );
}
