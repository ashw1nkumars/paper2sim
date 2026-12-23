export type SourceKind = "empty" | "arxiv" | "text" | "pdf";

const ARXIV_ID = /^(?:arxiv:)?\s*(\d{4}\.\d{4,5}(?:v\d+)?|[a-z-]+(?:\.[A-Z]{2})?\/\d{7}(?:v\d+)?)\s*$/i;
const ARXIV_URL = /^https?:\/\/(?:www\.)?arxiv\.org\/(?:abs|pdf)\/\S+$/i;

/** One box accepts an arXiv id, an arXiv URL or pasted text; a file always wins. */
export function detectSource(value: string, file: File | null): SourceKind {
  if (file) return "pdf";
  const v = value.trim();
  if (!v) return "empty";
  if (!v.includes("\n") && (ARXIV_ID.test(v) || ARXIV_URL.test(v))) return "arxiv";
  return "text";
}

export function relativeTime(iso: string, now: number): string {
  if (!Number.isFinite(Date.parse(iso))) return "-";
  const diff = Math.max(0, Math.round((now - Date.parse(iso)) / 1000));
  if (diff < 45) return "just now";
  if (diff < 3600) return `${Math.round(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.round(diff / 3600)}h ago`;
  return `${Math.round(diff / 86400)}d ago`;
}

/** Missing or unparsable timestamps show a dash rather than an invented value. */
export function clockTime(iso: string): string {
  if (!Number.isFinite(Date.parse(iso))) return "-";
  const d = new Date(iso);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(d.getUTCHours())}:${p(d.getUTCMinutes())}:${p(d.getUTCSeconds())} UTC`;
}
