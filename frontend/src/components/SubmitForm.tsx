import { useEffect, useId, useRef, useState } from "react";
import { submitPaper } from "../lib/api";
import { detectSource } from "../lib/source";
import { IconArrow, IconClip, IconCross } from "./icons";

const SAMPLE = `Title: A Monte Carlo estimate of pi

We claim that estimating pi by sampling random points in the unit square and
counting those inside the quarter circle converges to the true value, with the
absolute error shrinking at a rate proportional to 1/sqrt(N).`;

const EXAMPLES = [
  { label: "1706.03762", note: "attention", value: "1706.03762" },
  { label: "2010.11929", note: "vit", value: "2010.11929" },
  { label: "sample claim", note: "pi by monte carlo", value: SAMPLE },
];

const KIND_LABEL = {
  empty: "waiting for a source",
  arxiv: "detected: arXiv id",
  text: "detected: pasted text",
  pdf: "detected: PDF upload",
} as const;

export default function SubmitForm({
  onSubmitted,
  prefill,
}: {
  onSubmitted: (id: string) => void;
  prefill?: string;
}) {
  const [value, setValue] = useState(prefill ?? "");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const area = useRef<HTMLTextAreaElement>(null);
  const picker = useRef<HTMLInputElement>(null);
  const id = useId();

  const kind = detectSource(value, file);
  const canSubmit = !busy && kind !== "empty";

  // Auto-grow the command line up to a cap, then scroll.
  useEffect(() => {
    const el = area.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 220)}px`;
  }, [value]);

  async function submit() {
    if (!canSubmit) return;
    setBusy(true);
    setError(null);
    try {
      const payload =
        kind === "pdf" ? { file } : kind === "arxiv" ? { arxiv: value.trim() } : { text: value };
      const { job_id } = await submitPaper(payload);
      setValue("");
      setFile(null);
      onSubmitted(job_id);
    } catch (err) {
      setError(
        err instanceof TypeError ? "Could not reach the backend. Check that it is running." : err instanceof Error ? err.message : "Something went wrong",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      className="command"
      onSubmit={(e) => {
        e.preventDefault();
        void submit();
      }}
    >
      <label className="eyebrow" htmlFor={id}>
        Source
      </label>
      <div className={`prompt${error ? " has-error" : ""}`}>
        <span className="prompt-glyph" aria-hidden="true">
          &gt;
        </span>
        {file ? (
          <div className="file-chip">
            <span>{file.name}</span>
            <button type="button" className="icon-btn" aria-label="Remove PDF" onClick={() => setFile(null)}>
              <IconCross />
            </button>
          </div>
        ) : (
          <textarea
            id={id}
            ref={area}
            rows={1}
            value={value}
            disabled={busy}
            placeholder="arXiv id, URL, or paste the text"
            aria-describedby={`${id}-hint`}
            aria-invalid={error ? true : undefined}
            spellCheck={false}
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void submit();
              }
            }}
          />
        )}
        <input
          ref={picker}
          type="file"
          accept="application/pdf"
          hidden
          onChange={(e) => {
            setFile(e.target.files?.[0] ?? null);
            e.target.value = "";
          }}
        />
        <button
          type="button"
          className="icon-btn"
          aria-label="Attach a PDF"
          disabled={busy}
          onClick={() => picker.current?.click()}
        >
          <IconClip />
        </button>
      </div>
      <p className="hint" id={`${id}-hint`} aria-live="polite">
        {error ? <span className="field-error">{error}</span> : KIND_LABEL[kind]}
      </p>

      <div className="chips" role="group" aria-label="Examples">
        <span className="chips-label">try</span>
        {EXAMPLES.map((ex) => (
          <button
            type="button"
            key={ex.label}
            className="chip"
            disabled={busy}
            title={ex.note}
            onClick={() => {
              setFile(null);
              setValue(ex.value);
              area.current?.focus();
            }}
          >
            {ex.label}
          </button>
        ))}
      </div>

      <button className="btn btn-paper" type="submit" disabled={!canSubmit} aria-busy={busy}>
        {busy ? (
          <>
            <span className="spinner" aria-hidden="true" /> Submitting
          </>
        ) : (
          <>
            Simulate <IconArrow />
          </>
        )}
      </button>
    </form>
  );
}
