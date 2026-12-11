/**
 * Membaca konfigurasi dari environment Vite (.env).
 * Semua nilai punya default yang aman untuk mode demo.
 */
const raw = import.meta.env ?? {};

const clamp01 = (value) => Math.min(1, Math.max(0, value));

function readText(value, fallback) {
  const text = String(value ?? "").trim();
  return text || fallback;
}

function readNumber(value, fallback) {
  const number = Number(value);
  return Number.isFinite(number) ? number : fallback;
}

function readBoolean(value, fallback) {
  if (value == null || value === "") return fallback;
  return String(value).toLowerCase() !== "false";
}

export const envConfig = Object.freeze({
  apiBaseUrl: readText(raw.VITE_API_BASE_URL, ""),
  useMock: readBoolean(raw.VITE_USE_MOCK, true),
  minConfidence: clamp01(readNumber(raw.VITE_MIN_CONFIDENCE, 0.55)),
  timeoutMs: Math.max(1000, readNumber(raw.VITE_API_TIMEOUT_MS, 15000)),
  endpoints: Object.freeze({
    classify: readText(raw.VITE_API_CLASSIFY_PATH, "/api/classify"),
    health: readText(raw.VITE_API_HEALTH_PATH, "/api/health"),
    feedback: readText(raw.VITE_API_FEEDBACK_PATH, "/api/feedback"),
    history: readText(raw.VITE_API_HISTORY_PATH, "/api/history"),
  }),
});
