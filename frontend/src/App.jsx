import { useEffect, useRef, useState } from "react";
import { ask, MAX_QUESTION_LENGTH } from "./api.js";
import Sidebar from "./components/Sidebar.jsx";
import Welcome from "./components/Welcome.jsx";
import ChatMessage, { TypingIndicator } from "./components/ChatMessage.jsx";
import SourcePanel from "./components/SourcePanel.jsx";

let counter = 0;
const uid = () => `${Date.now().toString(36)}-${(counter++).toString(36)}`;

function newConversation() {
  return { id: uid(), title: "New chat", sessionId: null, messages: [] };
}

function initialTheme() {
  try {
    const saved = localStorage.getItem("askdocs-theme");
    if (saved === "dark" || saved === "light") return saved;
  } catch {
    /* storage unavailable */
  }
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export default function App() {
  const [conversations, setConversations] = useState(() => [newConversation()]);
  const [activeId, setActiveId] = useState(() => conversations[0].id);
  const [input, setInput] = useState("");
  const [loadingId, setLoadingId] = useState(null);
  const [panel, setPanel] = useState(null); // { convId, msgId, index }
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [theme, setTheme] = useState(initialTheme);

  const scrollRef = useRef(null);
  const inputRef = useRef(null);

  const active = conversations.find((c) => c.id === activeId) || conversations[0];
  const loading = loadingId !== null;

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("askdocs-theme", theme);
    } catch {
      /* storage unavailable */
    }
  }, [theme]);

  function scrollToBottom() {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }

  useEffect(scrollToBottom, [active.messages.length, loadingId, activeId]);

  // Grow the textarea with its content (capped by CSS max-height).
  useEffect(() => {
    const el = inputRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight}px`;
  }, [input]);

  function updateConversation(id, fn) {
    setConversations((prev) => prev.map((c) => (c.id === id ? fn(c) : c)));
  }

  function addMessage(convId, message) {
    updateConversation(convId, (c) => ({ ...c, messages: [...c.messages, { id: uid(), ...message }] }));
  }

  async function send(question) {
    const q = question.trim();
    if (!q || loading) return;
    const convId = active.id;
    const sessionId = active.sessionId;

    updateConversation(convId, (c) => ({
      ...c,
      title: c.messages.length === 0 ? (q.length > 40 ? `${q.slice(0, 40)}…` : q) : c.title,
      messages: [...c.messages, { id: uid(), role: "user", text: q }],
    }));
    setInput("");
    setLoadingId(convId);

    try {
      const data = await ask(q, sessionId);
      updateConversation(convId, (c) => ({ ...c, sessionId: data.sessionId || c.sessionId }));
      addMessage(convId, {
        role: "bot",
        text: data.answer || "(no answer)",
        citations: data.citations || [],
        question: q,
        animate: true,
        feedback: null,
      });
    } catch (err) {
      addMessage(convId, { role: "error", text: err.message });
    } finally {
      setLoadingId(null);
      inputRef.current?.focus();
    }
  }

  function finishTyping(msgId) {
    updateConversation(active.id, (c) => ({
      ...c,
      messages: c.messages.map((m) => (m.id === msgId ? { ...m, animate: false } : m)),
    }));
  }

  function setFeedback(msgId, value) {
    updateConversation(active.id, (c) => ({
      ...c,
      messages: c.messages.map((m) =>
        m.id === msgId ? { ...m, feedback: m.feedback === value ? null : value } : m
      ),
    }));
  }

  function startNewChat() {
    if (active.messages.length === 0) {
      setSidebarOpen(false);
      inputRef.current?.focus();
      return;
    }
    const conv = newConversation();
    setConversations((prev) => [conv, ...prev]);
    setActiveId(conv.id);
    setPanel(null);
    setInput("");
    setSidebarOpen(false);
  }

  function selectConversation(id) {
    setActiveId(id);
    setPanel(null);
    setSidebarOpen(false);
  }

  function askFromSidebar(prompt) {
    setSidebarOpen(false);
    send(prompt);
  }

  function onKeyDown(e) {
    // Enter sends, Shift+Enter adds a new line.
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send(input);
    }
  }

  const panelMessage =
    panel && panel.convId === active.id ? active.messages.find((m) => m.id === panel.msgId) : null;
  const lastBotId = [...active.messages].reverse().find((m) => m.role === "bot")?.id;
  const empty = active.messages.length === 0;

  return (
    <div className={`layout ${panelMessage ? "with-panel" : ""}`}>
      <Sidebar
        conversations={conversations}
        activeId={active.id}
        open={sidebarOpen}
        disabled={loading}
        theme={theme}
        onSelect={selectConversation}
        onNew={startNewChat}
        onAskDoc={askFromSidebar}
        onToggleTheme={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
        onClose={() => setSidebarOpen(false)}
      />

      <section className="chat">
        <header className="topbar">
          <button type="button" className="icon-btn menu-btn" onClick={() => setSidebarOpen(true)} aria-label="Open menu">
            ☰
          </button>
          <div className="topbar-title">
            <h1>{empty ? "AskDocs" : active.title}</h1>
            <span className="status">
              <span className="status-dot" /> Knowledge base online
            </span>
          </div>
          <button
            type="button"
            className="icon-btn"
            onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
            aria-label="Toggle dark mode"
            title="Toggle dark mode"
          >
            {theme === "dark" ? "☀️" : "🌙"}
          </button>
        </header>

        <main className="messages" ref={scrollRef} aria-live="polite">
          <div className="messages-inner">
            {empty && <Welcome onAsk={send} disabled={loading} />}
            {active.messages.map((m) => (
              <ChatMessage
                key={m.id}
                message={m}
                isLast={m.id === lastBotId}
                disabled={loading}
                activeSourceIndex={panelMessage?.id === m.id ? panel.index : null}
                onOpenSource={(msgId, index) => setPanel({ convId: active.id, msgId, index })}
                onDone={finishTyping}
                onProgress={scrollToBottom}
                onFeedback={setFeedback}
                onFollowUp={send}
              />
            ))}
            {loadingId === active.id && <TypingIndicator />}
          </div>
        </main>

        <form
          className="composer"
          onSubmit={(e) => {
            e.preventDefault();
            send(input);
          }}
        >
          <div className="composer-box">
            <textarea
              ref={inputRef}
              rows={1}
              value={input}
              maxLength={MAX_QUESTION_LENGTH}
              placeholder="Ask about leave, security, expenses…"
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={onKeyDown}
              aria-label="Your question"
            />
            <button type="submit" className="send-btn" disabled={loading || !input.trim()} aria-label="Send">
              ➤
            </button>
          </div>
          <div className="composer-foot">
            <span>Enter to send · Shift+Enter for a new line</span>
            <span>
              {input.length}/{MAX_QUESTION_LENGTH}
            </span>
          </div>
        </form>
      </section>

      <SourcePanel
        message={panelMessage}
        index={panel?.index ?? 0}
        onSelect={(index) => setPanel((p) => ({ ...p, index }))}
        onClose={() => setPanel(null)}
      />
    </div>
  );
}
