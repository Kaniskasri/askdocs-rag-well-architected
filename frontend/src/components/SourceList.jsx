import { useState } from "react";

function SourceCard({ source }) {
  const [open, setOpen] = useState(false);
  const label = source.page != null ? `${source.source} (page ${source.page})` : source.source;

  return (
    <div className="source-card">
      <button
        type="button"
        className="source-header"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
      >
        <span className="source-icon" aria-hidden="true">📄</span>
        <span className="source-name">{label}</span>
        <span className="source-chevron" aria-hidden="true">{open ? "▲" : "▼"}</span>
      </button>
      {open && <p className="source-snippet">{source.snippet}</p>}
    </div>
  );
}

export default function SourceList({ citations }) {
  if (!citations || citations.length === 0) return null;
  return (
    <div className="sources">
      <h4>Sources ({citations.length})</h4>
      {citations.map((c, i) => (
        <SourceCard key={`${c.source}-${c.page}-${i}`} source={c} />
      ))}
    </div>
  );
}
