// Typed client for the paper2sim API. Uses same-origin relative URLs so it works
// behind the nginx proxy in Docker and the Vite dev proxy locally.

export type JobStatus =
  | "queued"
  | "ingesting"
  | "analyzing"
  | "generating"
  | "executing"
  | "repairing"
  | "summarizing"
  | "completed"
  | "failed";

export interface Check {
  id: string;
  statement: string;
  quantity: string;
  kind: "equals" | "less_than" | "greater_than" | "between" | string;
  expected: number | null;
  tolerance: number | null;
  bounds: number[] | null;
  null_value: number | null;
  quote: string;
}

export interface ReportedNumber {
  id: string;
  quantity: string;
  value: number;
  unit: string;
  tolerance: number | null;
  where: string;
  quote: string;
}

export interface OpenChoice {
  id: string;
  question: string;
  quote: string;
}

export interface Analysis {
  claim: string;
  why_it_matters: string;
  simulation_plan: string;
  // The fields below are absent on jobs created before the verdict gate.
  checks?: Check[];
  control_hint?: string;
  reported_numbers?: ReportedNumber[];
  open_choices?: OpenChoice[];
}

export interface SpecIssue {
  severity: "error" | "warning";
  check_id: string;
  message: string;
}

export type CheckStatus = "pass" | "fail" | "underpowered" | "borderline" | "not_covered";

export interface CheckRow {
  id: string;
  statement: string;
  quantity: string;
  rule: string;
  status: CheckStatus;
  measured: number | null;
  stderr: number | null;
  flags: string[];
}

export interface ControlRow {
  name: string;
  measured: number | null;
  known: number | null;
  tol: number | null;
  stderr: number | null;
  passed: boolean;
  valid: boolean;
  flags: string[];
}

export interface Judgement {
  verdict: "supported" | "refuted" | "inconclusive";
  reasons: string[];
  rows: CheckRow[];
  controls: ControlRow[];
}

export type ReproStatus = "match" | "mismatch" | "unclear" | "not_measured" | "not_comparable";

export interface ReproRow {
  id: string;
  quantity: string;
  unit: string;
  where: string;
  paper_value: number;
  tolerance: number;
  default_tolerance: boolean;
  measured: number | null;
  stderr: number | null;
  diff: number | null;
  rel_diff: number | null;
  status: ReproStatus;
  untraced: boolean;
  note: string;
}

export interface ReproChoice {
  id: string;
  question: string;
  decided: boolean;
  choice: string;
  reason: string;
}

export interface ReproDeviation {
  text: string;
  reason: string;
  comparable: boolean;
}

export interface Reproduction {
  headline: string;
  rows: ReproRow[];
  choices: ReproChoice[];
  extra_decisions: ReproChoice[];
  deviations: ReproDeviation[];
}

export interface ExecutionResult {
  returncode: number;
  stdout: string;
  stderr: string;
  duration_seconds: number;
  artifacts: string[];
  scene: string | null;
  result_json: Record<string, unknown> | null;
  checks?: Record<string, unknown> | null;
  attempt: number;
  timed_out: boolean;
}

export interface Scene3D {
  type: string;
  title?: string;
  objects: Scene3DObject[];
  notes?: string[];
}

export interface SolidStats {
  volume?: number | null;
  surface_area?: number | null;
  triangles?: number | null;
  watertight?: boolean | null;
}

export interface Scene3DObject {
  kind: "points" | "line" | "solid";
  points: [number, number, number][];
  color?: string;
  colors?: [number, number, number][];
  size?: number;
  // solid: meshed by the worker; glb is relative to the artifacts dir
  glb?: string;
  offset?: [number, number, number];
  bounds?: { min: [number, number, number]; max: [number, number, number] };
  opacity?: number;
  label?: string;
  error?: string;
  stats?: SolidStats;
}

export type FigureKind = "input" | "process" | "model" | "output" | "data" | "check";

export interface FigureComponent {
  id: string;
  label: string;
  kind: FigureKind;
  group?: string | null;
  quote: string;
}

export interface FigureSpec {
  direction: "LR" | "TB";
  components: FigureComponent[];
  relations: { source: string; target: string; label: string }[];
  groups: { id: string; label: string }[];
}

export interface Job {
  id: string;
  status: JobStatus;
  source_kind: string;
  source_ref: string;
  title: string;
  created_at: string;
  updated_at: string;
  llm_provider: string;
  error: string | null;
  paper_excerpt: string;
  analysis: Analysis | null;
  code: string;
  execution: ExecutionResult | null;
  verdict: string;
  summary: string;
  spec_hash?: string;
  spec_frozen_at?: string;
  spec_issues?: SpecIssue[];
  verdict_claimed?: string;
  judgement?: Judgement | null;
  reproduction?: Reproduction | null;
  figure_spec?: FigureSpec | null;
  figure?: string | null;
  figure_issues?: string[];
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export const TERMINAL: JobStatus[] = ["completed", "failed"];

export interface SubmitInput {
  arxiv?: string;
  text?: string;
  title?: string;
  file?: File | null;
}

export async function submitPaper(input: SubmitInput): Promise<{ job_id: string }> {
  const form = new FormData();
  if (input.file) form.append("file", input.file);
  if (input.arxiv) form.append("arxiv", input.arxiv);
  if (input.text) form.append("text", input.text);
  if (input.title) form.append("title", input.title);

  const resp = await fetch("/api/papers", { method: "POST", body: form });
  if (!resp.ok) {
    const detail = await resp.json().catch(() => ({}));
    throw new Error((detail as { detail?: string }).detail || `Request failed (${resp.status})`);
  }
  return resp.json();
}

export async function listJobs(): Promise<Job[]> {
  const resp = await fetch("/api/jobs");
  if (!resp.ok) throw new ApiError(`Failed to load jobs (${resp.status})`, resp.status);
  return resp.json();
}

export async function getJob(id: string): Promise<Job> {
  const resp = await fetch(`/api/jobs/${id}`);
  if (!resp.ok) throw new ApiError(`Failed to load job (${resp.status})`, resp.status);
  return resp.json();
}

export function artifactUrl(relPath: string): string {
  return `/api/artifacts/${relPath}`;
}

export function reproductionUrl(jobId: string): string {
  return `/api/jobs/${jobId}/reproduction.md`;
}
