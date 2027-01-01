# Method figure

Each run also gets a diagram of **the paper's method** (not of the simulation): boxes for its components and arrows for how data flows between them. It shows in the **Method** tab and is saved as `method.svg`.

![The method figure of the mock run: random points, an inside test, a fraction, a running estimate, an error curve and a slope check](img/v2/method-figure.svg)

![The Method tab of the mock run: the figure, a download link and the list of components with their quotes](img/v2/method-desktop.png)

**The LLM only names the parts.** It returns a `TASK: figure` spec ([`prompts.FIGURE_SYSTEM`](../backend/services/llm/prompts.py)):

```json
{
  "direction": "LR",
  "components": [
    {"id": "c1", "label": "Random points in the unit square", "kind": "input", "group": "g1",
     "quote": "sampling random points in the unit square"},
    {"id": "c2", "label": "Test x^2 + y^2 <= 1", "kind": "process", "group": "g1", "quote": "..."}
  ],
  "relations": [{"from": "c1", "to": "c2", "label": "each point"}],
  "groups": [{"id": "g1", "label": "Monte Carlo estimator"}]
}
```

`kind` is one of `input`, `process`, `model`, `output`, `data`, `check` and sets the box style; `group` draws a dashed frame around related boxes; every component carries a verbatim `quote` from the paper (an untraced quote is a warning). The prompt asks for 3 to 12 components of about five words each.

**A fixed renderer draws it.** [`services/figure/render.py`](../backend/services/figure/render.py) is deterministic code with no LLM in it: a layered layout (cycles are broken, boxes ordered within a layer by their neighbours' positions), labels wrapped to at most three lines, everything snapped to a 4 px grid. The same spec gives the same bytes.

**A hard gate checks it.** [`services/figure/gate.py`](../backend/services/figure/gate.py) checks the spec (2 to 16 components, unique ids, labels present, relations and groups that exist) and then the SVG against the spec: it must parse, hold no `script`, `foreignObject`, `image`, `iframe` or `use` element, no event attribute and no external link; it needs a valid `viewBox`; and **every component must be in the SVG** with exactly its label text, exactly one rect, inside the `viewBox` and overlapping no other box. A spec error triggers one re-ask. A figure that fails the gate is not saved, the reasons are kept in `figure_issues` and shown in the tab, and the job still completes.

**Editable.** The output is plain SVG, one group per part, so it opens in any SVG editor or a text editor: components are `<g id="c-<id>" class="component kind-<kind>">` with one `<rect>` and a `<text>`, relations are `<g class="relation" id="e-<from>-<to>-<n>">`, groups are `<g class="group" id="g-<id>">`. Each box has a `<title>` tooltip with its label and the paper quote, and the root has a `<title>` and `<desc>`. The tab offers a **Download SVG** link. On a phone the figure scrolls inside its card and opens full size on tap.
