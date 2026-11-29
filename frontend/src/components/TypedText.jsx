import { useEffect, useRef, useState } from "react";

function prefersReducedMotion() {
  return typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
}

/**
 * Shows text, optionally revealing it progressively (typing effect).
 * Click while typing to show the full text. Calls onDone once when finished.
 */
export default function TypedText({ text, animate, onDone, onProgress }) {
  const run = animate && !prefersReducedMotion();
  const [shown, setShown] = useState(run ? 0 : text.length);
  const doneRef = useRef(false);

  useEffect(() => {
    if (!run) {
      if (animate && !doneRef.current) {
        doneRef.current = true;
        onDone?.();
      }
      return undefined;
    }
    const step = Math.max(2, Math.ceil(text.length / 120));
    const id = setInterval(() => setShown((n) => Math.min(text.length, n + step)), 16);
    return () => clearInterval(id);
  }, [run, text]); // onDone is intentionally not a dependency; it changes every render.

  useEffect(() => {
    onProgress?.();
    if (run && shown >= text.length && !doneRef.current) {
      doneRef.current = true;
      onDone?.();
    }
  }, [shown]); // runs on each typing step

  const typing = run && shown < text.length;
  return (
    <div
      className="bubble-text"
      onClick={typing ? () => setShown(text.length) : undefined}
      title={typing ? "Click to show the full answer" : undefined}
    >
      {text.slice(0, shown)}
      {typing && <span className="caret" aria-hidden="true" />}
    </div>
  );
}
