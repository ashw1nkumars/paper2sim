import { useRef, useState } from "react";
import { artifactUrl, reproductionUrl, type CheckStatus, type Job, type ReproStatus } from "../lib/api";
import { isTerminal, verdictKind } from "../lib/pipeline";
import CodeView, { type CodeLine } from "./CodeView";
import Scene3D from "./Scene3D";

type Tab = "result" | "method" | "checks" | "repro" | "3d" | "code" | "log";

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

const STATUS_TEXT: Record<CheckStatus, string> = {
  pass: "pass",
  fail: "fail",
  underpowered: "underpowered",
  borderline: "borderline",
  not_covered: "not covered",
};

function num(x: number | null | undefined, digits = 6): string {
  return x == null ? "n/a" : Number(x.toPrecision(digits)).toString();
}

// Value and 2s error bar, both rounded to the error bar's second significant digit.
function withError(value: number | null | undefined, stderr: number | null | undefined): string {
  if (value == null) return "n/a";
  const err = 2 * Math.abs(stderr ?? 0);
  if (!(err > 0)) return num(value);
  const decimals = Math.min(10, Math.max(0, 1 - Math.floor(Math.log10(err))));
  return `${value.toFixed(decimals)} \u00b1 ${err.toFixed(decimals)}`;
}

function StatusChip({ status }: { status: CheckStatus }) {
  return <span className={`badge badge-${status}`}>{STATUS_TEXT[status]}</span>;
}

function flagText(flags: string[]): string {
  return flags.map((f) => f.replace(/_/g, " ")).join(", ");
}

function Checks({ job }: { job: Job }) {
  const j = job.judgement;
  if (!j) return <Empty title="No checks">This run predates the verdict gate.</Empty>;
  const kind = verdictKind(j.verdict);
  const claimed = job.verdict_claimed;
  return (
    <div className="checks">
      <section aria-labelledby="checks-verdict">
        <h2 className="eyebrow" id="checks-verdict">
          Judged verdict
        </h2>
        <p className="checks-verdict">
          <span className={`badge badge-verdict badge-${kind}`}>{j.verdict}</span>
          {claimed && verdictKind(claimed) !== kind && (
            <span className="checks-claimed">script claimed: {claimed}</span>
          )}
        </p>
        {j.reasons.length > 0 && (
          <ul className="checks-reasons">
            {j.reasons.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="checks-table">
        <h2 className="eyebrow" id="checks-table">
          Checks
        </h2>
        <div className="table-scroll" tabIndex={0} role="region" aria-label="Checks table">
          <table className="checks-table">
            <caption className="sr-only">Spec checks and what the simulation measured</caption>
            <thead>
              <tr>
                <th scope="col">Id</th>
                <th scope="col">Statement</th>
                <th scope="col">Quantity</th>
                <th scope="col">Rule</th>
                <th scope="col">Measured (2s)</th>
                <th scope="col">Status</th>
                <th scope="col">Flags</th>
              </tr>
            </thead>
            <tbody>
              {j.rows.map((r) => (
                <tr key={r.id}>
                  <th scope="row">{r.id}</th>
                  <td className="wrap" data-label="Statement">{r.statement}</td>
                  <td data-label="Quantity">{r.quantity}</td>
                  <td data-label="Rule">{r.rule}</td>
                  <td className="num" data-label="Measured (2s)">
                    {r.measured == null ? "not measured" : withError(r.measured, r.stderr)}
                  </td>
                  <td data-label="Status">
                    <StatusChip status={r.status} />
                  </td>
                  <td className="wrap" data-label="Flags">{flagText(r.flags) || "none"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section aria-labelledby="checks-controls">
        <h2 className="eyebrow" id="checks-controls">
          Controls
        </h2>
        {j.controls.length === 0 ? (
          <p className="checks-note">No control was recorded.</p>
        ) : (
          <div className="table-scroll" tabIndex={0} role="region" aria-label="Controls table">
            <table className="checks-table">
              <caption className="sr-only">Positive controls: the same code on a case with a known answer</caption>
              <thead>
                <tr>
                  <th scope="col">Control</th>
                  <th scope="col">Known</th>
                  <th scope="col">Tolerance</th>
                  <th scope="col">Measured (2s)</th>
                  <th scope="col">Status</th>
                  <th scope="col">Flags</th>
                </tr>
              </thead>
              <tbody>
                {j.controls.map((c) => (
                  <tr key={c.name}>
                    <th scope="row">{c.name}</th>
                    <td className="num" data-label="Known">{num(c.known)}</td>
                    <td className="num" data-label="Tolerance">{num(c.tol, 3)}</td>
                    <td className="num" data-label="Measured (2s)">
                      {withError(c.measured, c.stderr)}
                    </td>
                    <td data-label="Status">
                      <span className={`badge ${c.valid ? (c.passed ? "badge-pass" : "badge-fail") : "badge-borderline"}`}>
                        {c.valid ? (c.passed ? "pass" : "fail") : "not valid"}
                      </span>
                    </td>
                    <td className="wrap" data-label="Flags">{flagText(c.flags) || "none"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {job.spec_hash && (
        <p className="checks-frozen">
          spec frozen <code>{job.spec_hash.slice(0, 12)}</code>
          {job.spec_frozen_at && <> at {job.spec_frozen_at.replace("T", " ").slice(0, 19)} UTC</>}
        </p>
      )}
    </div>
  );
}

const REPRO_TEXT: Record<ReproStatus, string> = {
  match: "match",
  mismatch: "mismatch",
  unclear: "unclear",
  not_measured: "not measured",
  not_comparable: "not comparable",
};

function signed(x: number): string {
  return `${x > 0 ? "+" : ""}${num(x, 4)}`;
}

function Reproduction({ job }: { job: Job }) {
  const rep = job.reproduction;
  if (!rep) return <Empty title="No reproduction report">This run predates the reproduction report.</Empty>;
  return (
    <div className="checks">
      <section aria-labelledby="repro-headline">
        <h2 className="eyebrow" id="repro-headline">
          Reproduction
        </h2>
        <p className="repro-headline">{rep.headline}</p>
        <p>
          <a className="repro-download" href={reproductionUrl(job.id)} download>
            Download REPRODUCTION.md
          </a>
        </p>
      </section>

      <section aria-labelledby="repro-table">
        <h2 className="eyebrow" id="repro-table">
          Paper vs measured
        </h2>
        {rep.rows.length === 0 ? (
          <p className="checks-note">The paper reported no numbers the simulation could reproduce.</p>
        ) : (
          <div className="table-scroll" tabIndex={0} role="region" aria-label="Reproduction table">
            <table className="checks-table">
              <caption className="sr-only">Numbers the paper reports next to what the simulation measured</caption>
              <thead>
                <tr>
                  <th scope="col">Quantity</th>
                  <th scope="col">Paper</th>
                  <th scope="col">Ours (2s)</th>
                  <th scope="col">Difference</th>
                  <th scope="col">Status</th>
                  <th scope="col">Where</th>
                </tr>
              </thead>
              <tbody>
                {rep.rows.map((r) => (
                  <tr key={r.id}>
                    <th scope="row">
                      {r.id} {r.quantity}
                    </th>
                    <td className="num" data-label="Paper">
                      {num(r.paper_value)}
                      {r.unit && ` ${r.unit}`}
                    </td>
                    <td className="num" data-label="Ours (2s)">
                      {r.measured == null ? "not measured" : withError(r.measured, r.stderr)}
                    </td>
                    <td className="num" data-label="Difference">
                      {r.diff == null
                        ? "n/a"
                        : `${signed(r.diff)}${r.rel_diff == null ? "" : ` (${signed(r.rel_diff * 100)}%)`}`}
                    </td>
                    <td data-label="Status">
                      <span className="cell-stack">
                        <span className={`badge badge-${r.status}`}>{REPRO_TEXT[r.status]}</span>
                        <span className="repro-note">
                          tolerance {num(r.tolerance, 3)}
                          {r.default_tolerance && " (default)"}
                          {r.untraced && ", untraced quote"}
                          {r.note && `, ${r.note}`}
                        </span>
                      </span>
                    </td>
                    <td className="wrap" data-label="Where">{r.where || "n/a"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section aria-labelledby="repro-choices">
        <h2 className="eyebrow" id="repro-choices">
          Open choices and decisions
        </h2>
        {rep.choices.length === 0 && rep.extra_decisions.length === 0 ? (
          <p className="checks-note">The paper left no choices open.</p>
        ) : (
          <ul className="repro-list">
            {rep.choices.map((c, i) => (
              <li key={c.id}>
                <p>
                  <strong>{c.id}</strong> {c.question}
                </p>
                <p className="repro-decision">
                  <span aria-hidden="true">{"\u2192"}</span> <strong>D{i + 1}</strong>{" "}
                  {c.decided ? (
                    <>
                      {c.choice}
                      {c.reason && <span className="repro-reason">, {c.reason}</span>}
                    </>
                  ) : (
                    <span className="badge badge-unclear">undecided</span>
                  )}
                </p>
              </li>
            ))}
            {rep.extra_decisions.map((c) => (
              <li key={c.id}>
                <p>
                  <strong>{c.id}</strong> extra decision (no matching open choice)
                </p>
                <p className="repro-decision">
                  {c.choice}
                  {c.reason && <span className="repro-reason">, {c.reason}</span>}
                </p>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="repro-deviations">
        <h2 className="eyebrow" id="repro-deviations">
          Deviations
        </h2>
        {rep.deviations.length === 0 ? (
          <p className="checks-note">No deviations were recorded.</p>
        ) : (
          <ul className="repro-list">
            {rep.deviations.map((d, i) => (
              <li key={`${i}-${d.text}`}>
                <p>
                  {d.text}{" "}
                  <span className={`badge ${d.comparable ? "badge-match" : "badge-not_comparable"}`}>
                    {d.comparable ? "comparable" : "not comparable"}
                  </span>
                </p>
                {d.reason && <p className="repro-reason">{d.reason}</p>}
              </li>
            ))}
          </ul>
        )}
      </section>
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

function Method({ job }: { job: Job }) {
  const spec = job.figure_spec;
  const comps = spec?.components ?? [];
  const reading = comps.map((c) => c.label);
  const issues = job.figure_issues ?? [];
  if (!job.figure) {
    return (
      <Empty title="No method figure">
        {issues.length ? "The figure could not be drawn for this run." : "This run predates the method figure."}
      </Empty>
    );
  }
  return (
    <div className="checks">
      <section aria-labelledby="method-fig">
        <h2 className="eyebrow" id="method-fig">
          Method
        </h2>
        <div className="method-card" tabIndex={0} role="region" aria-label="Method figure">
          <a href={artifactUrl(job.figure)} target="_blank" rel="noreferrer" title="Open the figure at full size">
            <img
              src={artifactUrl(job.figure)}
              alt={`Method figure: ${reading.join(", ")}`}
              className="method-img"
            />
          </a>
        </div>
        <p>
          <a className="repro-download" href={artifactUrl(job.figure)} download={`method-${job.id}.svg`}>
            Download SVG
          </a>
        </p>
        {issues.length > 0 && (
          <ul className="checks-note method-issues">
            {issues.map((m, i) => (
              <li key={i}>{m}</li>
            ))}
          </ul>
        )}
      </section>
      <section aria-labelledby="method-parts">
        <h2 className="eyebrow" id="method-parts">
          Components
        </h2>
        <ul className="repro-list">
          {comps.map((c) => (
            <li key={c.id}>
              <p>
                <strong>{c.id}</strong> {c.label} <span className="repro-reason">({c.kind})</span>
              </p>
              {c.quote && <p className="repro-decision repro-reason">&ldquo;{c.quote}&rdquo;</p>}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

export default function Lab({ job }: { job: Job | null }) {
  const [tab, setTab] = useState<Tab>("result");
  const refs = useRef<Record<string, HTMLButtonElement | null>>({});
  const scene = job?.execution?.scene ?? null;

  const tabs: { id: Tab; label: string; enabled: boolean }[] = [
    { id: "result", label: "Result", enabled: true },
    { id: "method", label: "Method", enabled: !!job?.figure },
    { id: "checks", label: "Checks", enabled: !!job?.judgement },
    { id: "repro", label: "Reproduction", enabled: !!job?.reproduction },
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
        ) : active === "method" ? (
          <Method job={job} />
        ) : active === "checks" ? (
          <Checks job={job} />
        ) : active === "repro" ? (
          <Reproduction job={job} />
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
