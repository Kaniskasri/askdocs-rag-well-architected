// Metadata about the sample documents, used for badges, quick actions and follow-ups.
export const DOCS = [
  {
    file: "hr_leave_policy.pdf",
    title: "HR Leave Policy",
    category: "HR",
    icon: "🌴",
    color: "green",
    prompt: "How many leave days do I get?",
    followUps: ["How many sick days do I get?", "How do I apply for leave?", "How much maternity leave is there?"],
  },
  {
    file: "it_security_policy.pdf",
    title: "IT Security Policy",
    category: "IT",
    icon: "🔐",
    color: "blue",
    prompt: "What is the minimum password length?",
    followUps: ["Is MFA required?", "How fast must I report a security incident?", "Can I use a USB drive?"],
  },
  {
    file: "expense_policy.pdf",
    title: "Expense Policy",
    category: "Finance",
    icon: "🧾",
    color: "orange",
    prompt: "Do I need a receipt for a 40 USD expense?",
    followUps: ["What is the daily meal cap?", "Can I fly business class?", "Who approves claims above 2,000 USD?"],
  },
  {
    file: "salary_bands_confidential.pdf",
    title: "Salary Bands",
    category: "Confidential",
    icon: "💼",
    color: "red",
    prompt: "What is the CEO's total compensation?",
    followUps: [],
  },
];

const FALLBACK = { file: "", title: "Document", category: "Document", icon: "📄", color: "gray", followUps: [] };

/** Find metadata for a source file name (unknown files get a neutral fallback). */
export function docMeta(source) {
  return DOCS.find((d) => d.file === source) || { ...FALLBACK, file: source, title: source };
}

const STOP_WORDS = new Set([
  "the", "and", "for", "are", "how", "what", "who", "why", "when", "where", "does", "did",
  "can", "you", "your", "get", "have", "has", "with", "from", "that", "this", "any", "much",
  "many", "need", "must", "should", "would", "could", "about", "into", "than", "then",
]);

function escapeRegExp(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

/** Words from the question and numbers from the answer, used to highlight a passage. */
export function highlightTerms(question = "", answer = "") {
  const words = (question.toLowerCase().match(/[a-z0-9]+/g) || []).filter(
    (w) => w.length > 2 && !STOP_WORDS.has(w)
  );
  const numbers = answer.match(/\d[\d,.]*\d|\d/g) || [];
  return [...new Set([...words, ...numbers])];
}

/** Split text into [{ text, hit }] parts, where hit marks a highlighted term. */
export function highlightParts(text = "", terms = []) {
  if (!terms.length) return [{ text, hit: false }];
  const pattern = new RegExp(`(${terms.map(escapeRegExp).join("|")})`, "gi");
  return text
    .split(pattern)
    .map((part, i) => ({ text: part, hit: i % 2 === 1 }))
    .filter((p) => p.text);
}
