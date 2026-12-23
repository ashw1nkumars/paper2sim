import { useCallback, useEffect, useState } from "react";
import { ApiError, getJob, listJobs, submitPaper, type Job } from "./lib/api";
import { isTerminal } from "./lib/pipeline";
import { jobHref, jobIdFromHash } from "./lib/route";
import { IconRetry, Mark } from "./components/icons";
import JobList from "./components/JobList";
import Lab from "./components/Lab";
import PaperSheet, { SheetSkeleton } from "./components/PaperSheet";
import Pipeline from "./components/Pipeline";
import SubmitForm from "./components/SubmitForm";

type Load = "loading" | "ok" | "offline";

function useHashJobId(): string | null {
  const [id, setId] = useState(() => jobIdFromHash(window.location.hash));
  useEffect(() => {
    const on = () => setId(jobIdFromHash(window.location.hash));
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return id;
}

export default function App() {
  const selectedId = useHashJobId();
  const [jobs, setJobs] = useState<Job[]>([]);
  const [listLoad, setListLoad] = useState<Load>("loading");
  const [job, setJob] = useState<Job | null>(null);
  const [jobState, setJobState] = useState<"loading" | "ok" | "missing" | "offline">("loading");
  const [prefill, setPrefill] = useState<string | undefined>();
  const [retryError, setRetryError] = useState<string | null>(null);

  const refreshJobs = useCallback(async () => {
    try {
      setJobs(await listJobs());
      setListLoad("ok");
    } catch {
      setListLoad("offline");
    }
  }, []);

  useEffect(() => {
    void refreshJobs();
    const t = setInterval(refreshJobs, 3000);
    return () => clearInterval(t);
  }, [refreshJobs]);

  useEffect(() => {
    setJob(null);
    setRetryError(null);
    if (!selectedId) return;
    setJobState("loading");
    let active = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function tick() {
      try {
        const next = await getJob(selectedId as string);
        if (!active) return;
        setJob(next);
        setJobState("ok");
        if (!isTerminal(next)) timer = setTimeout(tick, 1500);
      } catch (err) {
        if (!active) return;
        if (err instanceof ApiError && err.status === 404) {
          setJobState("missing");
          return;
        }
        setJobState("offline");
        timer = setTimeout(tick, 3000);
      }
    }
    void tick();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [selectedId]);

  function open(id: string) {
    window.location.hash = jobHref(id);
    void refreshJobs();
  }

  async function retry(from: Job) {
    setRetryError(null);
    if (from.source_kind === "arxiv" && from.source_ref) {
      try {
        const { job_id } = await submitPaper({ arxiv: from.source_ref });
        open(job_id);
      } catch (err) {
        setRetryError(err instanceof Error ? err.message : "Could not start a new run");
      }
      return;
    }
    // A pasted text or PDF cannot be replayed from the record: go back to the box with what we kept.
    setPrefill(from.source_kind === "text" ? from.paper_excerpt : undefined);
    window.location.hash = "#/";
  }

  const offline = listLoad === "offline" || jobState === "offline";
  const onJob = !!selectedId;
  const sheetJob = job && job.id === selectedId ? job : null;

  return (
    <div className={`app${offline ? " has-banner" : ""}`}>
      <header className="topbar">
        <a className="brand" href="#/" aria-label="paper2sim, start screen">
          <Mark />
          <span>paper2sim</span>
        </a>
        <nav aria-label="Primary">
          <a href="#/" aria-current={!onJob ? "page" : undefined}>
            runs
          </a>
          <a href="https://github.com/ashw1nkumars/paper2sim" target="_blank" rel="noreferrer">
            GitHub
          </a>
        </nav>
      </header>

      {offline && (
        <div className="banner" role="alert">
          <span>Backend unreachable. Retrying every few seconds.</span>
          <button type="button" className="btn btn-ghost" onClick={() => void refreshJobs()}>
            <IconRetry /> Retry now
          </button>
        </div>
      )}

      <main className={`stage-grid${onJob ? " on-job" : ""}`}>
        <section className="sheet" aria-label="Paper">
          {!onJob ? (
            <div className="sheet-body sheet-start">
              <p className="eyebrow">New run</p>
              <h1 className="headline">
                <span>Give it a paper.</span> <span>Get an experiment.</span>
              </h1>
              <p className="sub">Math, CS and physics papers. It finds the claim, writes the simulation and runs it.</p>
              <SubmitForm onSubmitted={open} prefill={prefill} key={prefill ?? "fresh"} />
            </div>
          ) : jobState === "missing" ? (
            <div className="sheet-body sheet-start">
              <p className="eyebrow">Run not found</p>
              <h1 className="headline">That run does not exist.</h1>
              <p className="sub">It may have been cleared from the backend.</p>
              <a className="btn btn-paper" href="#/">
                Back to runs
              </a>
            </div>
          ) : sheetJob ? (
            <PaperSheet job={sheetJob} />
          ) : (
            <SheetSkeleton />
          )}
        </section>

        <div className="labcol">
          <Pipeline job={sheetJob} loading={onJob && jobState === "loading"} onRetry={sheetJob ? () => void retry(sheetJob) : undefined} />
          {retryError && (
            <p className="field-error lab-error" role="alert">
              {retryError}
            </p>
          )}
          {onJob ? (
            <Lab job={sheetJob} />
          ) : (
            <section className="lab" aria-label="Recent runs">
              <h2 className="eyebrow lab-heading">Recent runs</h2>
              <JobList jobs={jobs} load={listLoad} selectedId={selectedId} />
            </section>
          )}
        </div>
      </main>
    </div>
  );
}
