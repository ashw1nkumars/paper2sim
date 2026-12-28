import type { Job } from "../lib/api";
import { clockTime } from "../lib/source";
import { IconExternal } from "./icons";
import Stamp from "./Stamp";

function sourceLabel(job: Job): { text: string; href?: string } {
  if (job.source_kind === "arxiv") {
    const id = job.source_ref.replace(/^arxiv:/i, "").trim();
    const m = id.match(/arxiv\.org\/(?:abs|pdf)\/(.+?)(?:\.pdf)?$/i);
    const clean = m ? m[1] : id;
    return { text: `arXiv:${clean}`, href: `https://arxiv.org/abs/${clean}` };
  }
  return { text: job.source_ref || job.source_kind };
}

export function SheetSkeleton() {
  return (
    <div className="sheet-body" aria-busy="true" aria-label="Loading run">
      <p className="eyebrow">Paper</p>
      <div className="skel skel-title" />
      <div className="claim-block">
        <div className="skel" />
        <div className="skel" />
        <div className="skel skel-short" />
      </div>
    </div>
  );
}

export default function PaperSheet({ job }: { job: Job }) {
  const src = sourceLabel(job);
  const claim = job.analysis?.claim;
  const done = job.status === "completed" && !!job.verdict;
  return (
    <div className="sheet-body">
      <p className="eyebrow">Paper</p>
      <h1 className="paper-title">{job.title || job.id}</h1>

      <figure className="claim-block">
        <figcaption className="eyebrow">The claim</figcaption>
        {claim ? (
          <blockquote className="claim">{claim}</blockquote>
        ) : (
          <p className="claim claim-pending">
            {job.status === "failed" ? "No claim was extracted." : "Reading the paper to find its central claim"}
          </p>
        )}
      </figure>

      <dl className="meta">
        <div>
          <dt>source</dt>
          <dd>
            {src.href ? (
              <a href={src.href} target="_blank" rel="noreferrer">
                {src.text} <IconExternal size={12} />
              </a>
            ) : (
              src.text
            )}
          </dd>
        </div>
        <div>
          <dt>provider</dt>
          <dd>{job.llm_provider || "unknown"}</dd>
        </div>
        <div>
          <dt>started</dt>
          <dd>{clockTime(job.created_at)}</dd>
        </div>
        <div>
          <dt>run</dt>
          <dd>{job.id}</dd>
        </div>
      </dl>

      <div className="stamp-slot">{done && <Stamp key={job.id + job.verdict} verdict={job.verdict} claimed={job.verdict_claimed} />}</div>
    </div>
  );
}
