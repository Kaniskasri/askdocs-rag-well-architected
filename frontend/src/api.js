// Set by config.js on CloudFront, or by VITE_API_URL during local development.
const API_URL = window.ASKDOCS_API_URL || import.meta.env.VITE_API_URL || "";

export const MAX_QUESTION_LENGTH = 1000;

/**
 * Ask a question. Resolves to { answer, sessionId, citations }.
 * Rejects with an Error whose message is safe to show to the user.
 */
export async function ask(question, sessionId) {
  if (!API_URL) {
    throw new Error(
      "The API URL is not configured. Set VITE_API_URL in frontend/.env.local for local use."
    );
  }

  let res;
  try {
    res = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, sessionId }),
    });
  } catch {
    throw new Error("Could not reach the API. Check your connection and try again.");
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed (HTTP ${res.status}).`);
  }
  return data;
}
