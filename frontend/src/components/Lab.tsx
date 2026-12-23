import { useRef, useState } from "react";
import { artifactUrl, type Job } from "../lib/api";
import { isTerminal } from "../lib/pipeline";
import CodeView, { type CodeLine } from "./CodeView";
import Scene3D from "./Scene3D";

type Tab = "result" | "3d" | "code" | "log";

function Empty({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="lab-empty">
      <p className="lab-empty-title">{title}</p>
      {children && <p>{children}</p>}
    </div>
  );
}

function Result({ job }: { job: Job }) {
  const artifacts = job.execution?.artifacts ?? [];
  const finished = isTerminal(job);
  if (artifacts.length === 0 && !job.summary) {
    if (job.status === "failed") return <Empty title="No output">The run stopped before the sandbox produced any figures.</Empty>;
    return (
      <Empty title="Waiting for results">Figures and the conclusion appear here as soon as the sandbox finishes.</Empty>
    );
  }
  return (
    <div className="result">
      {artifacts.map((a, i) => (
        <figure className="figure" key={a}>
          <a href={artifactUrl(a)} target="_blank" rel="noreferrer" aria-label={`Open figure ${i + 1} in a new tab`}>
            <img src={artifactUrl(a)} alt={`Figure ${i + 1} of ${artifacts.length}: ${a.split("/").pop()}`} />
          </a>
          <figcaption>
            <span>
              fig {i + 1}/{artifacts.length}
            </span>
            <span>{a.split("/").pop()}</span>
          </figcaption>
        </figure>
      ))}
      {job.summary && (
        <section className="prose">
          <h2 className="eyebrow">Conclusion</h2>
          <p>{job.summary}</p>
        </section>
      )}
      {job.analysis?.why_it_matters && (
        <section className="prose prose-quiet">
          <h2 className="eyebrow">Why it matters</h2>
          <p>{job.analysis.why_it_matters}</p>
        </section>
      )}
      {job.analysis?.simulation_plan && (
        <section className="prose prose-quiet">
          <h2 className="eyebrow">Simulation plan</h2>
          <p>{job.analysis.simulation_plan}</p>
        </section>
      )}
      {!finished && <p className="live-note">still running</p>}
    </div>
  );
}

function Code({ job }: { job: Job }) {
  if (!job.code) return <Empty title="No code yet">The simulation script shows up once it has been written.</Empty>;
  const lines: CodeLine[] = job.code.replace(/\n$/, "").split("\n").map((text) => ({ text }));
  return (
    <CodeView
      lines={lines}
      title={`simulation.py  /  ${lines.length} lines`}
      copyText={job.code}
      label="Generated simulation code"
    />
  );
}

function Log({ job }: { job: Job }) {
  const ex = job.execution;
  if (!ex) return <Empty title="No output yet">Sandbox output streams in after the first execution.</Empty>;
  const lines: CodeLine[] = [];
  ex.stdout.replace(/\n$/, "").split("\n").forEach((text) => text && lines.push({ text }));
  if (ex.stderr.trim()) {
    lines.push({ text: "" });
    lines.push({ text: "--- stderr ---", kind: "err" });
    ex.stderr.replace(/\n$/, "").split("\n").forEach((text) => lines.push({ text, kind: "err" }));
  }
  if (lines.length === 0) lines.push({ text: "(no output)" });
  const status = ex.timed_out ? "timed out" : ex.returncode === 0 ? "exit 0" : `exit ${ex.returncode}`;
  return (
    <CodeView
      lines={lines}
      title={`sandbox  /  attempt ${ex.attempt}  /  ${status}${ex.duration_seconds > 0 ? `  /  ${ex.duration_seconds.toFixed(1)}s` : ""}`}
      copyText={[ex.stdout, ex.stderr].filter(Boolean).join("\n")}
      label="Sandbox output"
    />
  );
}

export default function Lab({ job }: { job: Job | null }) {
  const [tab, setTab] = useState<Tab>("result");
  const refs = useRef<Record<string, HTMLButtonElement | null>>({});
  const scene = job?.execution?.scene ?? null;

  const tabs: { id: Tab; label: string; enabled: boolean }[] = [
    { id: "result", label: "Result", enabled: true },
    { id: "3d", label: "3D", enabled: !!scene },
    { id: "code", label: "Code", enabled: !!job?.code },
    { id: "log", label: "Log", enabled: !!(job?.execution?.stdout || job?.execution?.stderr) },
  ];
  const active = tabs.find((t) => t.id === tab && t.enabled) ? tab : "result";

  function onKey(e: React.KeyboardEvent) {
    const order = tabs.filter((t) => t.enabled);
    const i = order.findIndex((t) => t.id === active);
    let next = -1;
    if (e.key === "ArrowRight") next = (i + 1) % order.length;
    if (e.key === "ArrowLeft") next = (i - 1 + order.length) % order.length;
    if (e.key === "Home") next = 0;
    if (e.key === "End") next = order.length - 1;
    if (next < 0) return;
    e.preventDefault();
    setTab(order[next].id);
    refs.current[order[next].id]?.focus();
  }

  return (
    <section className="lab" aria-label="Lab">
      <div className="tabs" role="tablist" aria-label="Lab views" onKeyDown={onKey}>
        {tabs.map((t) => (
          <button
            key={t.id}
            ref={(el) => {
              refs.current[t.id] = el;
            }}
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={active === t.id}
            aria-controls={`panel-${t.id}`}
            aria-disabled={!t.enabled || undefined}
            disabled={!t.enabled}
            tabIndex={active === t.id ? 0 : -1}
            className="tab"
            onClick={() => setTab(t.id)}
            title={t.enabled ? undefined : "not available for this run"}
          >
            {t.label}
          </button>
        ))}
      </div>
      <div
        className={`panel panel-${active}`}
        role="tabpanel"
        id={`panel-${active}`}
        aria-labelledby={`tab-${active}`}
        key={`${job?.id}-${active}`}
      >
        {!job ? (
          <Empty title="Loading run" />
        ) : active === "result" ? (
          <Result job={job} />
        ) : active === "3d" && scene ? (
          <Scene3D url={artifactUrl(scene)} />
        ) : active === "code" ? (
          <Code job={job} />
        ) : (
          <Log job={job} />
        )}
      </div>
    </section>
  );
}
