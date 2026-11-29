import { useState } from "react";
import TypedText from "./TypedText.jsx";
import { docMeta } from "../lib/docs.js";

export function TypingIndicator() {
  return (
    <div className="row row-bot" aria-label="Assistant is typing">
      <div className="avatar avatar-bot" aria-hidden="true">🤖</div>
      <div className="bubble bubble-bot typing">
        <span className="dot" />
        <span className="dot" />
        <span className="dot" />
      </div>
    </div>
  );
}

function SourceChips({ citations, activeIndex, onOpen }) {
  if (!citations || citations.length === 0) return null;
  return (
    <div className="chips-row">
      <span className="chips-label">Sources</span>
      {citations.map((c, i) => {
        const meta = docMeta(c.source);
        const page = c.page != null ? ` · p.${c.page}` : "";
        return (
          <button
            key={`${c.source}-${c.page}-${i}`}
            type="button"
            className={`source-chip color-${meta.color} ${activeIndex === i ? "active" : ""}`}
            onClick={() => onOpen(i)}
            title="Open the source passage"
          >
            <span aria-hidden="true">{meta.icon}</span> {meta.title}
            {page}
          </button>
        );
      })}
    </div>
  );
}

function Actions({ message, onFeedback }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(message.text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      /* clipboard may be unavailable; ignore */
    }
  }

  return (
    <div className="actions">
      <button type="button" onClick={copy} title="Copy answer">
        {copied ? "✓ Copied" : "📋 Copy"}
      </button>
      <button
        type="button"
        className={message.feedback === "up" ? "on" : ""}
        onClick={() => onFeedback(message.id, "up")}
        title="Helpful (stored only in this page)"
        aria-pressed={message.feedback === "up"}
      >
        👍
      </button>
      <button
        type="button"
        className={message.feedback === "down" ? "on" : ""}
        onClick={() => onFeedback(message.id, "down")}
        title="Not helpful (stored only in this page)"
        aria-pressed={message.feedback === "down"}
      >
        👎
      </button>
    </div>
  );
}

function followUpsFor(citations) {
  const seen = new Set();
  const out = [];
  for (const c of citations || []) {
    for (const q of docMeta(c.source).followUps) {
      if (!seen.has(q)) {
        seen.add(q);
        out.push(q);
      }
    }
  }
  return out.slice(0, 3);
}

export default function ChatMessage({
  message,
  isLast,
  disabled,
  activeSourceIndex,
  onOpenSource,
  onDone,
  onProgress,
  onFeedback,
  onFollowUp,
}) {
  const { role, text, citations } = message;

  if (role === "user") {
    return (
      <div className="row row-user">
        <div className="bubble bubble-user">
          <div className="bubble-text">{text}</div>
        </div>
        <div className="avatar avatar-user" aria-hidden="true">🙂</div>
      </div>
    );
  }

  if (role === "error") {
    return (
      <div className="row row-bot">
        <div className="avatar avatar-bot" aria-hidden="true">⚠️</div>
        <div className="bubble bubble-error">
          <div className="bubble-text">{text}</div>
        </div>
      </div>
    );
  }

  const typing = Boolean(message.animate);
  const followUps = !typing && isLast ? followUpsFor(citations) : [];

  return (
    <div className="row row-bot">
      <div className="avatar avatar-bot" aria-hidden="true">🤖</div>
      <div className="bubble-wrap">
        <div className="bubble bubble-bot">
          <TypedText
            text={text}
            animate={typing}
            onDone={() => onDone(message.id)}
            onProgress={onProgress}
          />
        </div>
        {!typing && (
          <div className="fade-in">
            <SourceChips
              citations={citations}
              activeIndex={activeSourceIndex}
              onOpen={(i) => onOpenSource(message.id, i)}
            />
            <Actions message={message} onFeedback={onFeedback} />
            {followUps.length > 0 && (
              <div className="chips-row">
                <span className="chips-label">Try next</span>
                {followUps.map((q) => (
                  <button key={q} type="button" className="chip small" disabled={disabled} onClick={() => onFollowUp(q)}>
                    {q}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
