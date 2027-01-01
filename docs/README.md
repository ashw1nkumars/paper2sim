# paper2sim documentation

The [project README](../README.md) is the short front page with the pictures and videos. The pages below hold the details, in reading order.

1. [Getting started](getting-started.md): Docker quickstart, running the backend and frontend locally, regenerating the UI screenshots.
2. [How it works](how-it-works.md): what paper2sim does, the five pipeline stages, the job lifecycle and the `JobRecord` fields.
3. [How a verdict is judged](verdict-gate.md): the frozen spec, the `p2s` instruments, the per-check rules, controls, typed-in numbers and what the gate cannot do.
4. [Reproduction report](reproduction-report.md): paper numbers next to measured ones, open choices, deviations, the `REPRODUCTION.md` download.
5. [Method figure](method-figure.md): the diagram of the paper's method, its spec, the fixed renderer and the hard gate.
6. [3D scenes and solids](3d-and-solids.md): the three.js viewer, the `scene.json` contract and solid bodies meshed by v3dprinter.
7. [Example runs](runs/README.md): the recorded runs on real papers, round by round, with the verdicts and what each exposed.
8. [Architecture](architecture.md): services, how Redis is used, rate limiting.
9. [Security](security.md): the sandbox, secrets, production hardening.
10. [LLM providers](llm-providers.md): the provider interface, the supported providers, the mock provider.
11. [API reference](api.md): the HTTP endpoints.
12. [Configuration](configuration.md): every environment variable.
13. [Frontend](frontend.md): the React app, its tabs and source map.
14. [Development](development.md): tests, CI, project layout, extending paper2sim, roadmap.
15. [Troubleshooting](troubleshooting.md): symptoms and fixes.

Other material in this folder:

- [identity/](identity/README.md): the identity reels and how they were made.
- [img/](img): UI screenshots.
- [runs/](runs): artifacts of the recorded runs (scripts, `checks.json`, reports, videos).
