import { useEffect, useRef, useState } from "react";
import { ask, MAX_QUESTION_LENGTH } from "./api.js";
import ChatMessage, { TypingIndicator } from "./components/ChatMessage.jsx";

const SUGGESTIONS = [
  "How many leave days do I get?",
  "What is the minimum password length?",
  "Do I need a receipt for a 40 USD expense?",
  "Within how long must I report a security incident?",
];

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState(null);
  const [loading, setLoading] = useState(false);
  const nextId = useRef(1);
  const bottomRef = useRef(null);
  const inputRef = useRef(null);

  // Keep the newest message in view.
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, loading]);

  // Grow the textarea with its content (up to the CSS max-height).
  useEffect(() => {
    const el = inputRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight}px`;
  }, [input]);

  function addMessage(role, text, citations = []) {
    const message = { id: nextId.current++, role, text, citations };
    setMessages((prev) => [...prev, message]);
  }

  async function send(question) {
    const q = question.trim();
    if (!q || loading) return;
    addMessage("user", q);
    setInput("");
    setLoading(true);
    try {
      const data = await ask(q, sessionId);
      if (data.sessionId) setSessionId(data.sessionId);
      addMessage("bot", data.answer || "(no answer)", data.citations || []);
    } catch (err) {
      addMessage("error", err.message);
    } finally {
      setLoading(false);
      inputRef.current?.focus();
    }
  }

  function onSubmit(e) {
    e.preventDefault();
    send(input);
  }

  function onKeyDown(e) {
    // Enter sends, Shift+Enter adds a new line.
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send(input);
    }
  }

  function newChat() {
    setMessages([]);
    setSessionId(null);
    setInput("");
    inputRef.current?.focus();
  }

  const empty = messages.length === 0;

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>AskDocs</h1>
          <p>Ask about company documents. Fictional Nimbus Dynamics sample data.</p>
        </div>
        <button type="button" className="ghost" onClick={newChat} disabled={empty && !input}>
          New chat
        </button>
      </header>

      <main className="messages" aria-live="polite">
        {empty && (
          <div className="welcome">
            <h2>What would you like to know?</h2>
            <p>Answers come only from the company documents, with sources.</p>
            <div className="suggestions">
              {SUGGESTIONS.map((s) => (
                <button key={s} type="button" className="chip" onClick={() => send(s)} disabled={loading}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => (
          <ChatMessage key={m.id} message={m} />
        ))}
        {loading && <TypingIndicator />}
        <div ref={bottomRef} />
      </main>

      <form className="composer" onSubmit={onSubmit}>
        <div className="composer-inner">
          <textarea
            ref={inputRef}
            rows={1}
            value={input}
            maxLength={MAX_QUESTION_LENGTH}
            placeholder="Ask a question... (Enter to send, Shift+Enter for a new line)"
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            aria-label="Your question"
          />
          <button type="submit" disabled={loading || !input.trim()}>
            Send
          </button>
        </div>
        <div className="counter">
          {input.length}/{MAX_QUESTION_LENGTH}
        </div>
      </form>
    </div>
  );
}
