import { useEffect, useRef } from "react";
import type { Job } from "../lib/api";
import { STAGES, errorSummary, fmtDuration, isTerminal, stageStates, type StageState } from "../lib/pipeline";
import { useNow } from "../hooks/useNow";
import { IconCheck, IconCross, IconRetry } from "./icons";
import ThinkingOrb from "./ThinkingOrb";

interface Marks {
  id: string;
  start: (number | undefined)[];
  end: (number | undefined)[];
}

/** Stage times are not stored by the backend, so they are inferred from what this tab observed. */
function useStageMarks(job: Job | null, states: StageState[]): Marks {
  const ref = useRef<Marks>({ id: "", start: [], end: [] });
  if (job && ref.current.id !== job.id) ref.current = { id: job.id, start: [], end: [] };
  const marks = ref.current;

  useEffect(() => {
    if (!job) return;
    const updated = Date.parse(job.updated_at);
    const at = Number.isFinite(updated) ? Math.min(updated, Date.now()) : Date.now();
    const cur = states.findIndex((s) => s === "active");
    if (cur >= 0 && marks.start[cur] === undefined) marks.start[cur] = at;
    states.forEach((s, i) => {
      if (s === "done" && marks.start[i] !== undefined && marks.end[i] === undefined) marks.end[i] = at;
    });
  });
  return marks;
}

function Marker({ state }: { state: StageState }) {
  if (state === "active") return <ThinkingOrb size={28} />;
  if (state === "done")
    return (
      <span className="dot dot-done">
        <IconCheck size={14} />
      </span>
    );
  if (state === "failed")
    return (
      <span className="dot dot-failed">
        <IconCross size={14} />
      </span>
    );
  return <span className="dot dot-waiting" />;
}

export default function Pipeline({
  job,
  loading = false,
  onRetry,
}: {
  job: Job | null;
  loading?: boolean;
  onRetry?: () => void;
}) {
  const states = stageStates(job);
  const marks = useStageMarks(job, states);
  const live = !!job && !isTerminal(job);
  const now = useNow(live);
  const failedIdx = states.findIndex((s) => s === "failed");
  const repairing = job?.status === "repairing";
  const queued = job?.status === "queued";

  function elapsed(i: number): string {
    const st = states[i];
    if (st === "waiting") return "";
    if (st === "active") {
      const start = marks.start[i] ?? (job ? Date.parse(job.updated_at) : NaN);
      return Number.isFinite(start) ? fmtDuration((now - start) / 1000) : "";
    }
    if (STAGES[i].key === "run" && job?.execution && job.execution.duration_seconds > 0) return fmtDuration(job.execution.duration_seconds);
    if (st === "done" && marks.start[i] !== undefined && marks.end[i] !== undefined)
      return fmtDuration(((marks.end[i] as number) - (marks.start[i] as number)) / 1000);
    return "";
  }

  return (
    <div className="pipeline-wrap">
      <ol className="pipeline" aria-label="pipeline" aria-busy={live || loading}>
        {STAGES.map((s, i) => {
          const st = states[i];
          return (
            <li key={s.key} className={`stage ${st}`} aria-current={st === "active" ? "step" : undefined}>
              <span className="marker">
                <Marker state={st} />
              </span>
              <span className="stage-text">
                <span className="stage-label">
                  {s.label}
                  {st === "active" && (
                    <span className="ellipsis" aria-hidden="true">
                      <i>.</i>
                      <i>.</i>
                      <i>.</i>
                    </span>
                  )}
                </span>
                <span className="stage-meta">
                  {st === "active" && repairing && s.key === "run" ? "repairing, attempt " + (job?.execution?.attempt ?? 2) + " " : ""}
                  {st === "active" && queued ? "queued " : ""}
                  {st === "done" ? <span className="sr-only">done </span> : null}
                  {st === "failed" ? <span className="stage-failed-word">failed </span> : null}
                  {st === "waiting" ? <span className="sr-only">waiting</span> : null}
                  {elapsed(i)}
                </span>
              </span>
              <span className="connector" aria-hidden="true">
                <i />
              </span>
            </li>
          );
        })}
      </ol>
      {job && failedIdx >= 0 && (
        <div className="stage-error" role="alert">
          <p className="stage-error-title">
            <span>{STAGES[failedIdx].label} failed</span>
          </p>
          <p className="stage-error-text">{errorSummary(job.error)}</p>
          {onRetry && (
            <button type="button" className="btn btn-lab" onClick={onRetry}>
              <IconRetry /> Try again
            </button>
          )}
        </div>
      )}
    </div>
  );
}
