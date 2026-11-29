import { docMeta, highlightParts, highlightTerms } from "../lib/docs.js";

/** Right-hand panel showing the retrieved passage behind an answer. */
export default function SourcePanel({ message, index, onSelect, onClose }) {
  const open = Boolean(message);
  const citations = message?.citations || [];
  const citation = citations[index];

  let body = null;
  if (open && citation) {
    const meta = docMeta(citation.source);
    const terms = highlightTerms(message.question, message.text);
    const parts = highlightParts(citation.snippet, terms);

    body = (
      <>
        <div className={`doc-card color-${meta.color}`}>
          <div className="doc-icon" aria-hidden="true">{meta.icon}</div>
          <div>
            <div className="doc-title">{meta.title}</div>
            <div className="doc-file">{citation.source}</div>
          </div>
          <span className={`badge color-${meta.color}`}>{meta.category}</span>
        </div>

        <div className="panel-meta">
          <span>Page</span>
          <strong>{citation.page != null ? citation.page : "not available"}</strong>
        </div>

        <h4 className="panel-heading">Retrieved passage</h4>
        <blockquote className="passage">
          {parts.map((p, i) => (p.hit ? <mark key={i}>{p.text}</mark> : <span key={i}>{p.text}</span>))}
          {citation.snippet.length >= 300 ? "…" : ""}
        </blockquote>
        <p className="panel-note">
          Highlighted words come from your question and the answer. Only the first 300 characters of the passage are shown.
        </p>

        {citations.length > 1 && (
          <>
            <h4 className="panel-heading">All sources for this answer</h4>
            <div className="panel-list">
              {citations.map((c, i) => {
                const m = docMeta(c.source);
                return (
                  <button
                    key={`${c.source}-${c.page}-${i}`}
                    type="button"
                    className={`panel-item ${i === index ? "active" : ""}`}
                    onClick={() => onSelect(i)}
                  >
                    <span aria-hidden="true">{m.icon}</span>
                    <span className="panel-item-name">{m.title}</span>
                    <span className="panel-item-page">{c.page != null ? `p.${c.page}` : ""}</span>
                  </button>
                );
              })}
            </div>
          </>
        )}
      </>
    );
  }

  return (
    <aside className={`panel ${open ? "open" : ""}`} aria-hidden={!open} aria-label="Source viewer">
      <div className="panel-inner">
        <div className="panel-header">
          <h3>Source viewer</h3>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close source viewer">
            ✕
          </button>
        </div>
        {body}
      </div>
    </aside>
  );
}
