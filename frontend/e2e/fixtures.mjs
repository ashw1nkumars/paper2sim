// Fixture jobs that follow backend/models/job.py (JobRecord). Used by shots.mjs to stub /api.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));

// Every timestamp is relative to this instant; shots.mjs pins the browser clock to it.
export const NOW = Date.parse("2026-12-23T14:30:00Z");
const ago = (sec) => new Date(NOW - sec * 1000).toISOString();

const attnCode = `import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import json

rng = np.random.default_rng(7)
dks = [8, 16, 32, 64, 128, 256, 512]

def logit_std(d, scaled):
    q = rng.standard_normal((4000, d))
    k = rng.standard_normal((4000, d))
    z = (q * k).sum(axis=1)
    return z.std() / (np.sqrt(d) if scaled else 1.0)

raw = [logit_std(d, False) for d in dks]
scaled = [logit_std(d, True) for d in dks]

plt.figure(figsize=(8, 5))
plt.loglog(dks, raw, "o-", label="unscaled")
plt.loglog(dks, scaled, "s-", label="scaled")
plt.legend()
plt.savefig("figure_1.png")

slope = np.polyfit(np.log(dks), np.log(raw), 1)[0]
print("fitted exponent", round(float(slope), 3))
print("RESULT_JSON " + json.dumps({"verdict": "supported", "exponent": float(slope)}))
`;

const primeCode = `import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import json

N = 2_000_000
sieve = np.ones(N + 1, bool)
sieve[:2] = False
for i in range(2, int(N ** 0.5) + 1):
    if sieve[i]:
        sieve[i * i :: i] = False
primes = np.nonzero(sieve)[0]
partial = np.cumsum(1.0 / primes)

plt.semilogx(primes, partial)
plt.axhline(3.0, color="gray")
plt.savefig("figure_1.png")

print("sum at N =", N, "is", round(float(partial[-1]), 4))
print("RESULT_JSON " + json.dumps({"verdict": "refuted", "final_sum": float(partial[-1])}))
`;

const sceneFor = () => {
  const pts = [];
  const cols = [];
  let s = 11;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 420; i++) {
    const dk = rnd() * 6 + 3;
    const std = Math.sqrt(Math.exp(dk)) * (0.9 + rnd() * 0.25);
    const mx = 1 - Math.exp(-std / 6) * (0.8 + rnd() * 0.2);
    pts.push([dk - 6, Math.log(std) - 3, (mx - 0.5) * 6 + (rnd() - 0.5) * 1.6]);
    const t = (dk - 3) / 6;
    cols.push([0.25 + 0.5 * t, 0.8 - 0.2 * t, 0.95]);
  }
  const fit = [];
  for (let dk = 3; dk <= 9; dk += 0.25) fit.push([dk - 6, dk / 2 - 3, (1 - Math.exp(-Math.exp(dk / 2) / 6) - 0.5) * 6]);
  return {
    type: "scene3d",
    title: "logit spread vs d_k vs max softmax weight",
    objects: [
      { kind: "points", points: pts, colors: cols, size: 0.02 },
      { kind: "line", points: fit, color: "#67e8f9" },
    ],
  };
};
export const scene = sceneFor();

const base = {
  paper_excerpt: "",
  code: "",
  execution: null,
  verdict: "",
  summary: "",
  error: null,
  analysis: null,
  llm_provider: "google/gemini-3.6-flash",
};

export const jobs = [
  {
    ...base,
    id: "a41f09c2e7b3",
    status: "completed",
    source_kind: "arxiv",
    source_ref: "1706.03762",
    title: "Attention Is All You Need",
    created_at: ago(1380),
    updated_at: ago(1318),
    paper_excerpt: "The dominant sequence transduction models are based on complex recurrent or convolutional neural networks...",
    analysis: {
      claim:
        "Scaling dot-product attention logits by 1/sqrt(d_k) keeps their variance near one, which stops the softmax from saturating as the key dimension grows.",
      why_it_matters:
        "Without the scaling, large key dimensions push the softmax into regions with vanishing gradients, so training stalls long before the model is useful.",
      simulation_plan:
        "Draw random queries and keys for d_k from 8 to 512, measure the spread of q.k with and without the scale, and track how peaked the softmax becomes.",
    },
    code: attnCode,
    execution: {
      returncode: 0,
      stdout:
        "fitted exponent 0.503\nunscaled std at d_k=512: 22.61\nscaled std at d_k=512: 0.999\nRESULT_JSON {\"verdict\": \"supported\", \"exponent\": 0.503}\n",
      stderr: "",
      duration_seconds: 14.2,
      artifacts: ["a41f09c2e7b3/run_1/figure_1.png", "a41f09c2e7b3/run_1/figure_2.png"],
      scene: "a41f09c2e7b3/run_1/scene.json",
      result_json: { verdict: "supported", exponent: 0.503 },
      attempt: 1,
      timed_out: false,
    },
    verdict: "supported",
    summary:
      "The simulation supports the claim. Unscaled logit spread grows with an exponent of 0.503 against d_k, matching the square root law, while the scaled version stays at about 1.0 for every key dimension. The softmax saturation histogram shows the unscaled attention collapsing onto a single key at d_k of 512.",
  },
  {
    ...base,
    id: "b7c2d5e18f40",
    status: "completed",
    source_kind: "text",
    source_ref: "pasted.txt",
    title: "A bounded sum of prime reciprocals",
    created_at: ago(5400),
    updated_at: ago(5352),
    paper_excerpt: "We show that the sum of 1/p over all primes p is bounded above by 3...",
    analysis: {
      claim: "The sum of the reciprocals of all primes up to N stays below 3 for every N.",
      why_it_matters: "A finite bound would contradict the classical divergence result and change how prime density is estimated.",
      simulation_plan: "Sieve the primes up to two million, accumulate the reciprocal sum, and compare it with log log N.",
    },
    code: primeCode,
    execution: {
      returncode: 0,
      stdout: "sum at N = 2000000 is 2.9195\nRESULT_JSON {\"verdict\": \"refuted\", \"final_sum\": 2.9195}\n",
      stderr: "",
      duration_seconds: 4.8,
      artifacts: ["b7c2d5e18f40/run_1/figure_1.png"],
      scene: null,
      result_json: { verdict: "refuted", final_sum: 2.9195 },
      attempt: 2,
      timed_out: false,
    },
    verdict: "refuted",
    summary:
      "The partial sums follow log log N plus a constant and keep growing past every fixed level. They are still below 3 at two million, but the curve has not flattened and the fit predicts the bound is crossed near ten to the fortieth, so a universal bound of 3 does not hold.",
  },
  {
    ...base,
    id: "c93e60ab5d12",
    status: "executing",
    source_kind: "arxiv",
    source_ref: "2010.11929",
    title: "An Image is Worth 16x16 Words",
    created_at: ago(121),
    updated_at: ago(38),
    paper_excerpt: "While the Transformer architecture has become the de-facto standard for natural language processing tasks...",
    analysis: {
      claim:
        "Splitting an image into 16 by 16 patches and feeding them to a plain Transformer gives accuracy that rises with the amount of pretraining data.",
      why_it_matters: "It would show that convolutional inductive bias is optional once the data is large enough.",
      simulation_plan: "Train a tiny patch Transformer on synthetic texture classes at three dataset sizes and compare test accuracy.",
    },
    code: attnCode,
    llm_provider: "openrouter/deepseek-chat",
  },
  {
    ...base,
    id: "d05b7e31a9c8",
    status: "failed",
    source_kind: "pdf",
    source_ref: "mean_field_limits.pdf",
    title: "Mean-field limits of interacting particle systems",
    created_at: ago(900),
    updated_at: ago(861),
    paper_excerpt: "We study the propagation of chaos for a class of interacting diffusions...",
    analysis: {
      claim: "The empirical measure of N interacting diffusions converges to the McKean-Vlasov limit at rate 1/sqrt(N).",
      why_it_matters: "The rate sets how many particles a numerical scheme needs for a given accuracy.",
      simulation_plan: "Simulate N particles with pairwise attraction for increasing N and measure Wasserstein distance to the limit.",
    },
    verdict: "error",
    error: "ValueError: model response contained no Python code block after 3 attempts",
  },
  {
    ...base,
    id: "e18d2c77f6a0",
    status: "completed",
    source_kind: "arxiv",
    source_ref: "1412.6980",
    title: "Adam: A Method for Stochastic Optimization",
    created_at: ago(9800),
    updated_at: ago(9741),
    analysis: {
      claim: "Adam's bias-corrected moment estimates reach the same loss as SGD with momentum on a convex quadratic in fewer steps.",
      why_it_matters: "",
      simulation_plan: "",
    },
    execution: { returncode: 0, stdout: "", stderr: "", duration_seconds: 9.6, artifacts: [], scene: null, result_json: null, attempt: 1, timed_out: false },
    verdict: "inconclusive",
    summary: "Both optimizers converge; the gap is within seed noise.",
  },
  {
    ...base,
    id: "f2a96b0d4c35",
    status: "queued",
    source_kind: "text",
    source_ref: "pasted.txt",
    title: "arXiv:2201.11903",
    created_at: ago(6),
    updated_at: ago(6),
  },
];

export const figureFiles = {
  "a41f09c2e7b3/run_1/figure_1.png": "attn_variance.png",
  "a41f09c2e7b3/run_1/figure_2.png": "attn_saturation.png",
  "b7c2d5e18f40/run_1/figure_1.png": "prime_reciprocals.png",
};

export const readFigure = (rel) => readFileSync(join(here, "figures", figureFiles[rel]));
