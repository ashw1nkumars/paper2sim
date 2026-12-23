// Inline icons: 1.5px stroke, currentColor, 16px by default.
type P = { size?: number };

const base = (size: number) => ({
  width: size,
  height: size,
  viewBox: "0 0 16 16",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.5,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  "aria-hidden": true,
});

export const IconCheck = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="M3.5 8.5l3 3 6-7" />
  </svg>
);

export const IconCross = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="M4 4l8 8M12 4l-8 8" />
  </svg>
);

export const IconClip = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="M12.5 7.5l-4.6 4.6a2.5 2.5 0 01-3.5-3.5l5-5a1.7 1.7 0 012.4 2.4l-5 5a.8.8 0 01-1.2-1.2l4.4-4.4" />
  </svg>
);

export const IconCopy = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <rect x="5.5" y="5.5" width="8" height="8" rx="1.5" />
    <path d="M10.5 5.5v-1a1.5 1.5 0 00-1.5-1.5H4.5A1.5 1.5 0 003 4.5V9a1.5 1.5 0 001.5 1.5h1" />
  </svg>
);

export const IconArrow = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="M3 8h10M9 4l4 4-4 4" />
  </svg>
);

export const IconRetry = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="M13 8a5 5 0 11-1.6-3.7M13 2.5v3h-3" />
  </svg>
);

export const IconExternal = ({ size = 16 }: P) => (
  <svg {...base(size)}>
    <path d="M6.5 3.5h-2a1 1 0 00-1 1v7a1 1 0 001 1h7a1 1 0 001-1v-2M9 3h4v4M13 3L7.5 8.5" />
  </svg>
);

export function Mark({ size = 20 }: P) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <circle cx="10" cy="10" r="7" stroke="currentColor" strokeOpacity="0.35" strokeWidth="1.5" />
      <path d="M10 3a7 7 0 016.1 3.6" stroke="var(--accent)" strokeWidth="1.5" strokeLinecap="round" />
      <circle cx="10" cy="10" r="1.8" fill="var(--accent)" />
      <circle cx="16" cy="6.6" r="1.4" fill="currentColor" />
    </svg>
  );
}
