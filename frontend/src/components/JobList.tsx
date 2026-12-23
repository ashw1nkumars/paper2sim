import type { Job } from "../lib/api";
import { fmtDuration, isTerminal, verdictKind } from "../lib/pipeline";
import { jobHref } from "../lib/route";
import { useNow } from "../hooks/useNow";

type Load = "loading" | "ok" | "offline";

function duration(job: Job, now: number): string {
  const start = Date.parse(job.created_at);
  const end = isTerminal(job) ? Date.parse(job.updated_at) : now;
  return Number.isFinite(start) && Number.isFinite(end) ? fmtDuration((end - start) / 1000) : "-";
}

function verdictCell(job: Job) {
  if (job.status === "failed") return <span className="v-error">error</span>;
  if (job.status !== "completed" || !job.verdict) return <span className="v-none">pending</span>;
  const k = verdictKind(job.verdict);
  return <span className={`v-${k}`}>{k}</span>;
}

function statusWord(job: Job) {
  if (job.status === "completed") return "done";
  if (job.status === "failed") return "failed";
  if (job.status === "queued") return "queued";
  return "running";
}

export default function JobList({ jobs, load, selectedId }: { jobs: Job[]; load: Load; selectedId: string | null }) {
  const live = jobs.some((j) => !isTerminal(j));
  const now = useNow(live);

  if (load === "loading")
    return (
      <div className="ledger" aria-busy="true" aria-label="Loading runs">
        {[0, 1, 2, 3].map((i) => (
          <div className="ledger-row skeleton" key={i}>
            <span className="skel" />
          </div>
        ))}
      </div>
    );

  if (jobs.length === 0)
    return (
      <div className="ledger-empty">
        {load === "offline" ? (
          <>
            <p className="ledger-empty-title">Backend unreachable</p>
            <p>Runs will appear here once the API answers.</p>
          </>
        ) : (
          <>
            <p className="ledger-empty-title">No runs yet</p>
            <p>Paste a paper on the left. Finished runs stay here with their verdicts.</p>
          </>
        )}
      </div>
    );

  return (
    <table className="ledger">
      <caption className="sr-only">Recent runs</caption>
      <thead>
        <tr>
          <th scope="col">status</th>
          <th scope="col">paper</th>
          <th scope="col">verdict</th>
          <th scope="col" className="num">
            time
          </th>
        </tr>
      </thead>
      <tbody>
        {jobs.map((job) => (
          <tr key={job.id} className={job.id === selectedId ? "selected" : undefined}>
            <td className="c-status">
              <span className={`status-dot s-${statusWord(job)}`} aria-hidden="true" />
              {statusWord(job)}
            </td>
            <td className="c-title">
              <a href={jobHref(job.id)} aria-current={job.id === selectedId ? "page" : undefined}>
                {job.title || job.id}
              </a>
            </td>
            <td className="c-verdict">{verdictCell(job)}</td>
            <td className="c-time num">{duration(job, now)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
