import SourceList from "./SourceList.jsx";

export default function ChatMessage({ message }) {
  const { role, text, citations } = message;
  return (
    <div className={`row ${role === "user" ? "row-user" : "row-bot"}`}>
      <div className={`bubble bubble-${role}`}>
        <div className="bubble-text">{text}</div>
        {role === "bot" && <SourceList citations={citations} />}
      </div>
    </div>
  );
}

export function TypingIndicator() {
  return (
    <div className="row row-bot" aria-label="Assistant is typing">
      <div className="bubble bubble-bot typing">
        <span className="dot" />
        <span className="dot" />
        <span className="dot" />
      </div>
    </div>
  );
}
