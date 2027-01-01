# 3D scenes and solids

## Interactive 3D

Every run is asked to draw its result as a 3D scene of the data it computed (three axes that all vary), and paper2sim renders it as a **live scene** you can **drag to rotate, scroll to zoom, and right-drag to pan**. The renderer is a fixed [three.js viewer](../frontend/src/components/Scene3D.tsx) in the frontend (**no LLM**): the simulation just writes a small `scene.json` (points, lines, or trajectories) and the viewer does the rest.

The 3D tab shows the scene full-bleed with a small HUD; the screenshot is the offline mock provider's own output. A real run of **"Black hole shadow and wandering null geodesics"** (arXiv [2107.06551](https://arxiv.org/abs/2107.06551)) integrated photon geodesics around a Schwarzschild black hole and rendered them the same way.

![The 3D tab of a finished run: a point cloud in the full-width viewer next to the paper sheet](img/v2/3d-desktop.png)

The offline **mock** provider also emits a 3D scene (a Monte-Carlo point cloud of the unit sphere, with the unit-sphere octant drawn as a [solid](#solid-bodies-v3dprinter)), so `docker compose up` gives you an interactive 3D result with **no API key and no LLM at all**. The screenshot above shows the octant as the translucent body.

```json
// scene.json contract (optional artifact any run may emit)
{
  "type": "scene3d",
  "title": "Wandering null geodesics",
  "objects": [
    { "kind": "line",   "points": [[x, y, z], ...], "color": "#22d3ee" },
    { "kind": "points", "points": [[x, y, z], ...], "colors": [[r, g, b], ...], "size": 0.02 },
    { "kind": "solid",  "v3d": "sphere(r=1)", "center": [0, 0, 0], "opacity": 0.25 }
  ]
}
```

## Solid bodies (v3dprinter)

A simulation often has apparatus or a reference surface: an event horizon, the sphere a Monte Carlo sample lives in, a cylinder, a torus. Points and lines cannot show those well, so a scene may also contain up to **four `solid` objects**. A solid is a short source string in the language of [v3dprinter](https://github.com/ashw1nkumars/v3dprinter), the author's own Rust SDF modelling engine, plus where to put it:

```json
{ "kind": "solid",
  "v3d": "(sphere(r=1) |> at(0, 0, -1)) & (box(1, 1, 1) |> at(0.5, 0.5, 0))",
  "center": [0.5, 0.5, 0.5], "color": "#9ca3af", "opacity": 0.25, "label": "unit sphere octant" }
```

The sandbox never runs v3d. The simulation only writes the source into `scene.json`; the **worker meshes it after the run** ([`services/solids.py`](../backend/services/solids.py)), once per solid:

1. write `solid_<k>.v3d` and run `v3d check --json`; a parse error comes back with line and column and is shown in the viewer;
2. probe the shape with `v3d eval --json` at coarse to fine resolutions (100, 10, 1, 0.1, 0.01) until it finds a volume, to learn the bounding box;
3. `v3d export` a GLB at a resolution of the longest side divided by 64, then `v3d eval` again for the volume, surface area, triangle count and watertightness (v3d checks that every mesh is a closed manifold);
4. shift the mesh so the middle of its bounding box lands on `center`, and record the bounds so the viewer can frame the scene.

The result is written to `scene.resolved.json` next to `solid_<k>.glb`, and `execution.scene` is repointed at the resolved file. The three.js viewer draws each GLB as a translucent body (`opacity`), drawn after the points so they show through, and lists its volume, triangle count and watertightness in a small legend.

Two rules matter when writing a solid:

- **Build plate.** v3d works in mm with Z up, and every primitive sits on the build plate with its base at `z = 0`; the finished part is **cut at `z = 0`**. So `sphere(r=1) |> at(0, 0, -1)` keeps only the upper half of the sphere. The viewer reads raw vertices, so scene units equal v3d units.
- **`center`.** It is where the middle of the solid's bounding box goes in scene coordinates, so you can write a whole `sphere(r=2)` and still centre it on the origin.

Limits: 4 solids per scene (extras are dropped with a note), 4000 characters of source, 20 seconds per v3d call, and v3d runs with a stripped environment. A solid that cannot be meshed never fails the job; it shows its error in the legend and the rest of the scene still renders.

**The binary.** The worker finds v3d through the `V3D_BIN` setting (default `v3d`, looked up on `PATH`). If it is not installed, every solid gets the error `solids need the v3d binary on the worker; not installed` and the run is otherwise unaffected. The [backend Dockerfile](../backend/Dockerfile) builds the `v3d` CLI in a `rust:1-slim` stage at a pinned v3dprinter revision (`08ce7c059928f80ae6124e6a827239db70812817`) and copies it to `/usr/local/bin/v3d`, so `docker compose up --build` has it. For local runs, build [v3dprinter](https://github.com/ashw1nkumars/v3dprinter) and set `V3D_BIN=/path/to/v3d`.
