// Fixture jobs shaped like backend/models/job.py (JobRecord), used by shots.mjs to stub /api.
//
// Provenance:
//  - RECORDED runs (math, physics, cs): paper title, arXiv id, provider and verdict come from the
//    table of recorded runs in docs/runs/README.md; the claim text is transcribed from the repo's recorded UI
//    screenshots of those runs; the figure is the real docs/runs/*.png. Fields the record does not
//    state (timestamps, durations, code, logs, summary, plan) are left empty and the UI shows a dash.
//  - MOCK run: the real output of the backend pipeline on the deterministic mock provider
//    (make_mock_run.py runs run_pipeline). It feeds the Method, Checks, Reproduction, 3D, Code and
//    Log tabs.
//  - CONSTRUCTED run: the mock run with two measurements edited, judged by the real gate.judge, so
//    the script claims "supported" while the gate says "refuted". Not a real run.
//  - SAMPLE rows (running, failed, queued): invented states with generic titles, not results.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));

// Sample states use timestamps relative to this instant; shots.mjs pins the browser clock to it.
export const NOW = Date.parse("2026-12-23T14:30:00Z");
const ago = (sec) => new Date(NOW - sec * 1000).toISOString();

const mockRun = JSON.parse(readFileSync(join(here, "mock-run", "run.json"), "utf8"));
export const scene = JSON.parse(readFileSync(join(here, "mock-run", "scene.resolved.json"), "utf8"));
export const reproductionMd = readFileSync(join(here, "mock-run", "REPRODUCTION.md"), "utf8");
const constructedRecord = JSON.parse(readFileSync(join(here, "mock-run", "refuted.json"), "utf8"));

const blank = {
  paper_excerpt: "",
  code: "",
  execution: null,
  verdict: "",
  summary: "",
  error: null,
  analysis: null,
  llm_provider: "",
  created_at: "",
  updated_at: "",
};

// An execution record whose only known facts are "it succeeded and produced this figure".
const recordedExec = (artifact) => ({
  returncode: 0,
  stdout: "",
  stderr: "",
  duration_seconds: 0,
  artifacts: [artifact],
  scene: null,
  result_json: null,
  attempt: 1,
  timed_out: false,
});

const recorded = (id, ref, title, provider, verdict, claim, figure) => ({
  ...blank,
  id,
  status: "completed",
  source_kind: "arxiv",
  source_ref: ref,
  title,
  llm_provider: provider,
  verdict,
  analysis: { claim, why_it_matters: "", simulation_plan: "" },
  execution: recordedExec(`${id}/run_1/${figure}`),
});

export const recordedJobs = [
  recorded(
    "rec-math-semicircle",
    "1904.00397",
    "The semicircle law for matrices with ergodic entries",
    "google",
    "supported",
    "The empirical spectral distribution of normalized symmetric random matrices with ergodic entries converges weakly to the Wigner semicircle distribution if and only if the correlations between diagonal entries decay to zero as their distance increases.",
    "math_spectral_density.png",
  ),
  recorded(
    "rec-physics-pendulum",
    "2406.02200",
    "Dynamics and non-integrability of the double spring pendulum",
    "google",
    "inconclusive",
    "In the absence of gravitational potential (g = 0), the double spring pendulum exhibits a maximal Lyapunov exponent of zero for all initial conditions due to an additional conserved first integral, whereas introducing gravity (g > 0) yields positive maximal Lyapunov exponents for generic initial conditions.",
    "physics_analysis.png",
  ),
  recorded(
    "rec-cs-hyperloglog",
    "1702.01284",
    "New cardinality estimation algorithms for HyperLogLog sketches",
    "openrouter",
    "inconclusive",
    "The maximum likelihood approach provides more precise cardinality estimates for union, intersection, or relative complements of two sets represented by HyperLogLog sketches compared to the conventional inclusion-exclusion principle.",
    "cs_cardinality.png",
  ),
];

export const figureFiles = {
  "rec-math-semicircle/run_1/math_spectral_density.png": ["recorded/math_spectral_density.png", "image/png"],
  "rec-physics-pendulum/run_1/physics_analysis.png": ["recorded/physics_analysis.png", "image/png"],
  "rec-cs-hyperloglog/run_1/cs_cardinality.png": ["recorded/cs_cardinality.png", "image/png"],
  "mock-run/run_1/figure_1.png": ["mock-run/figure_1.png", "image/png"],
  "mock-run/run_1/figure_2.gif": ["mock-run/figure_2.gif", "image/gif"],
  "mock-run/run_1/figure_3.png": ["mock-run/figure_3.png", "image/png"],
  "mock-run/run_1/solid_0.glb": ["mock-run/solid_0.glb", "model/gltf-binary"],
  "mock-run/method.svg": ["mock-run/method.svg", "image/svg+xml"],
};

export const readFigure = (rel) => ({
  body: readFileSync(join(here, figureFiles[rel][0])),
  contentType: figureFiles[rel][1],
});

// Real output of the pipeline on the mock provider. Timestamps are blanked (the UI shows a dash).
const real = mockRun.job;
export const mockJob = { ...real, created_at: "", updated_at: "" };

// A constructed example, see the header: same spec and run, edited measurements, real gate.
export const constructedJob = {
  ...constructedRecord,
  title: "Pasted text (constructed example)",
  created_at: "",
  updated_at: "",
};

const sampleAnalysis = (claim) => ({ claim, why_it_matters: "", simulation_plan: "" });

// Sample states: generic titles and placeholder text on purpose.
export const sampleJobs = [
  {
    ...blank,
    id: "sample-running",
    status: "executing",
    source_kind: "arxiv",
    source_ref: "0000.00000",
    title: "Sample paper (running)",
    created_at: ago(121),
    updated_at: ago(38),
    llm_provider: "sample",
    analysis: sampleAnalysis("Sample claim. This run is placeholder data for the running state."),
    code: "# sample code\n",
  },
  {
    ...blank,
    id: "sample-failed",
    status: "failed",
    source_kind: "pdf",
    source_ref: "sample.pdf",
    title: "Sample paper (failed)",
    created_at: ago(900),
    updated_at: ago(861),
    llm_provider: "sample",
    analysis: sampleAnalysis("Sample claim. This run is placeholder data for the failed state."),
    verdict: "error",
    error: "ValueError: model response contained no Python code block after 3 attempts",
  },
  {
    ...blank,
    id: "sample-queued",
    status: "queued",
    source_kind: "text",
    source_ref: "sample.txt",
    title: "Sample paper (queued)",
    created_at: ago(6),
    updated_at: ago(6),
    llm_provider: "sample",
  },
];

// The list endpoint: three recorded runs plus the sample states.
export const jobs = [...recordedJobs, ...sampleJobs];
// Every job the detail endpoint can serve.
export const allJobs = [...jobs, mockJob, constructedJob];
