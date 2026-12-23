import type { Job, JobStatus } from "./api";

export const STAGES = [
  { key: "extract", label: "extract claim" },
  { key: "write", label: "write simulation" },
  { key: "run", label: "run in sandbox" },
  { key: "verdict", label: "verdict" },
] as const;

export type StageState = "done" | "active" | "waiting" | "failed";
export type VerdictKind = "supported" | "refuted" | "inconclusive";

/** Index of the pipeline stage a live status belongs to (4 means everything is done, -1 means queued). */
export function stageIndexForStatus(status: JobStatus): number {
  switch (status) {
    case "queued":
      return -1;
    case "ingesting":
    case "analyzing":
      return 0;
    case "generating":
      return 1;
    case "executing":
    case "repairing":
      return 2;
    case "summarizing":
      return 3;
    default:
      return 4;
  }
}

/** The record has no "failed at" field, so infer the stage from what the worker managed to save. */
export function failedStageIndex(job: Job): number {
  if (!job.analysis || !job.analysis.claim) return 0;
  if (!job.code) return 1;
  if (!job.execution || job.execution.returncode !== 0 || job.execution.timed_out) return 2;
  return 3;
}

export function stageStates(job: Job | null): StageState[] {
  if (!job) return STAGES.map(() => "waiting");
  if (job.status === "failed") {
    const f = failedStageIndex(job);
    return STAGES.map((_, i) => (i < f ? "done" : i === f ? "failed" : "waiting"));
  }
  const cur = stageIndexForStatus(job.status);
  return STAGES.map((_, i) => (i < cur ? "done" : i === cur ? "active" : "waiting"));
}

export function isTerminal(job: Job | null): boolean {
  return !!job && (job.status === "completed" || job.status === "failed");
}

/** Models may answer with free text; fold it into the three stamps. */
export function verdictKind(verdict: string): VerdictKind {
  const v = verdict.toLowerCase();
  if (v.includes("refut") || v.includes("contradict") || v.includes("false")) return "refuted";
  if (v.includes("inconclusive") || v.includes("partial") || v.includes("unclear")) return "inconclusive";
  if (v.includes("support") || v.includes("confirm") || v.includes("true")) return "supported";
  return "inconclusive";
}

export function fmtDuration(seconds: number): string {
  const s = Math.max(0, Math.round(seconds));
  if (s < 60) return `${s}s`;
  const m = Math.floor(s / 60);
  const r = s % 60;
  if (m < 60) return `${m}m ${String(r).padStart(2, "0")}s`;
  return `${Math.floor(m / 60)}h ${String(m % 60).padStart(2, "0")}m`;
}

/** First line of an error, trimmed to something that fits under a stage. */
export function errorSummary(error: string | null | undefined): string {
  const first = (error ?? "").trim().split("\n")[0];
  if (!first) return "The run stopped without a message.";
  return first.length > 180 ? `${first.slice(0, 177)}...` : first;
}
