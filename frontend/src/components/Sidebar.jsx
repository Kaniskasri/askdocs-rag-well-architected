import { DOCS } from "../lib/docs.js";

export default function Sidebar({
  conversations,
  activeId,
  open,
  disabled,
  theme,
  onSelect,
  onNew,
  onAskDoc,
  onToggleTheme,
  onClose,
}) {
  return (
    <>
      {open && <div className="scrim" onClick={onClose} />}
      <nav className={`sidebar ${open ? "open" : ""}`} aria-label="Conversations and documents">
        <div className="brand">
          <span className="brand-logo" aria-hidden="true">📚</span>
          <div>
            <div className="brand-name">AskDocs</div>
            <div className="brand-sub">Nimbus Dynamics</div>
          </div>
        </div>

        <button type="button" className="new-chat" onClick={onNew}>
          ＋ New chat
        </button>

        <div className="side-section">
          <h4>This session</h4>
          <div className="conv-list">
            {conversations.map((c) => (
              <button
                key={c.id}
                type="button"
                className={`conv-item ${c.id === activeId ? "active" : ""}`}
                onClick={() => onSelect(c.id)}
              >
                <span aria-hidden="true">💬</span>
                <span className="conv-title">{c.title}</span>
              </button>
            ))}
          </div>
          <p className="side-hint">History is kept in this page only and clears on reload.</p>
        </div>

        <div className="side-section">
          <h4>Documents</h4>
          <div className="doc-list">
            {DOCS.map((d) => (
              <button
                key={d.file}
                type="button"
                className="doc-item"
                disabled={disabled}
                onClick={() => onAskDoc(d.prompt)}
                title={`Ask: ${d.prompt}`}
              >
                <span className="doc-item-icon" aria-hidden="true">{d.icon}</span>
                <span className="doc-item-text">
                  <span className="doc-item-title">{d.title}</span>
                  <span className={`badge small color-${d.color}`}>{d.category}</span>
                </span>
              </button>
            ))}
          </div>
        </div>

        <div className="side-footer">
          <button type="button" className="theme-toggle" onClick={onToggleTheme}>
            {theme === "dark" ? "☀️ Light mode" : "🌙 Dark mode"}
          </button>
          <p>Fictional sample data for demo purposes.</p>
        </div>
      </nav>
    </>
  );
}
