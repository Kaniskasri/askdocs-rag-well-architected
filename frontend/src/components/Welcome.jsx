import { DOCS } from "../lib/docs.js";

const BLURBS = {
  "hr_leave_policy.pdf": "Leave, sick days, parental leave",
  "it_security_policy.pdf": "Passwords, MFA, incidents",
  "expense_policy.pdf": "Meals, travel, receipts, approvals",
  "salary_bands_confidential.pdf": "Salary bands and executive pay",
};

export default function Welcome({ onAsk, disabled }) {
  return (
    <div className="welcome">
      <div className="welcome-badge" aria-hidden="true">📚</div>
      <h2>What would you like to know?</h2>
      <p>Ask in plain English. Answers come from company documents, with sources you can open.</p>

      <div className="card-grid">
        {DOCS.map((d) => (
          <button
            key={d.file}
            type="button"
            className={`quick-card color-${d.color}`}
            disabled={disabled}
            onClick={() => onAsk(d.prompt)}
          >
            <span className="quick-icon" aria-hidden="true">{d.icon}</span>
            <span className="quick-title">{d.category === "Confidential" ? "Compensation" : d.category}</span>
            <span className="quick-text">{BLURBS[d.file]}</span>
            <span className="quick-prompt">“{d.prompt}”</span>
          </button>
        ))}
      </div>
    </div>
  );
}
