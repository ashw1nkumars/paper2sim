import { useState } from "react";
import { IconCheck, IconCopy } from "./icons";

export interface CodeLine {
  text: string;
  kind?: "err";
}

const WINDOW = 300;

/** Mono listing with line numbers. Long listings are windowed to the first 300 lines until expanded. */
export default function CodeView({
  lines,
  title,
  copyText,
  label,
}: {
  lines: CodeLine[];
  title: string;
  copyText: string;
  label: string;
}) {
  const [copied, setCopied] = useState(false);
  const [all, setAll] = useState(false);
  const shown = all ? lines : lines.slice(0, WINDOW);

  async function copy() {
    try {
      await navigator.clipboard.writeText(copyText);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = copyText;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  }

  return (
    <div className="codeview">
      <div className="codeview-bar">
        <span>{title}</span>
        <button type="button" className="btn btn-ghost" onClick={copy} aria-live="polite">
          {copied ? <IconCheck /> : <IconCopy />}
          {copied ? "copied" : "copy"}
        </button>
      </div>
      <pre className="codeview-body" tabIndex={0} aria-label={label}>
        {shown.map((l, i) => (
          <div className={`code-line${l.kind === "err" ? " err" : ""}`} key={i}>
            <span className="ln" aria-hidden="true">
              {i + 1}
            </span>
            <code>{l.text || " "}</code>
          </div>
        ))}
      </pre>
      {lines.length > shown.length && (
        <button type="button" className="btn btn-ghost more" onClick={() => setAll(true)}>
          show remaining {lines.length - shown.length} lines
        </button>
      )}
    </div>
  );
}
