import { getApiConfig, getMinConfidence, isMockMode } from "@/config/api.config";
import { categories, categoryOrder } from "@/data/categories.data";
import { hashString } from "@/utils/hash";
import { apiClient } from "./api.client";

/**
 * Layanan klasifikasi sampah.
 * Di sinilah respons backend "diterjemahkan" menjadi bentuk yang dipakai UI:
 *   { label, confidence (0..1), tips, scanId, raw }
 *
 * Mode demo (mock) dipakai selama backend/AI belum siap.
 */

/* Alias label dari model (Inggris / varian lain) -> id kategori UI. */
const LABEL_ALIASES = Object.freeze({
  plastic: "plastik",
  plastics: "plastik",
  bottle: "plastik",
  paper: "kertas",
  cardboard: "kertas",
  kardus: "kertas",
  glass: "kaca",
  kaca: "kaca",
  metal: "logam",
  aluminium: "logam",
  aluminum: "logam",
  can: "logam",
  organic: "organik",
  organik: "organik",
  food: "organik",
  compost: "organik",
  hazardous: "b3",
  b3: "b3",
  battery: "b3",
  chemical: "b3",
  ewaste: "b3",
  // Kelas validasi "bukan sampah" (orang, hewan, benda utuh).
  bukan_sampah: "bukan_sampah",
  bukan: "bukan_sampah",
  non_waste: "bukan_sampah",
  nonwaste: "bukan_sampah",
  not_waste: "bukan_sampah",
  no_waste: "bukan_sampah",
  negative: "bukan_sampah",
  negatif: "bukan_sampah",
});

function pickValue(raw, keys) {
  for (const key of keys) {
    if (raw[key] != null && raw[key] !== "") return raw[key];
  }
  return undefined;
}

function normalizeLabel(value) {
  const key = String(value ?? "").toLowerCase().trim().replace(/[\s-]+/g, "_");
  return LABEL_ALIASES[key] ?? key;
}

function pickLabel(raw) {
  const value =
    pickValue(raw, ["label", "class", "className", "category", "prediction"]) ??
    pickValue(raw.result ?? {}, ["label", "class"]) ??
    pickValue(raw.data ?? {}, ["label", "class"]) ??
    "";

  return normalizeLabel(value);
}

/** Status dari server: success / low_confidence / not_waste. */
function pickStatus(raw) {
  const value = pickValue(raw, ["status"]) ?? pickValue(raw.result ?? {}, ["status"]);
  return typeof value === "string" ? value.toLowerCase() : "";
}

/** Saran kategori (top-N) untuk layar "AI kurang yakin". */
function pickTopPredictions(raw) {
  const value =
    pickValue(raw, ["top_predictions", "topPredictions", "top"]) ??
    pickValue(raw.result ?? {}, ["top_predictions", "topPredictions"]);

  if (!Array.isArray(value)) return [];

  return value
    .map((item) => {
      if (!item || typeof item !== "object") return null;
      const label = normalizeLabel(
        pickValue(item, ["label", "class", "category", "prediction"]),
      );
      if (!label) return null;
      return { label, confidence: pickConfidence(item) };
    })
    .filter(Boolean);
}

function pickConfidence(raw) {
  let value =
    pickValue(raw, ["confidence", "score", "probability", "accuracy"]) ??
    pickValue(raw.result ?? {}, ["confidence", "score"]) ??
    pickValue(raw.data ?? {}, ["confidence"]) ??
    0;

  value = Number(value);
  if (!Number.isFinite(value)) return 0;
  if (value > 1) value /= 100;
  return Math.min(1, Math.max(0, value));
}

function pickTips(raw) {
  const value =
    pickValue(raw, ["tips", "recommendation", "recommendations"]) ??
    pickValue(raw.result ?? {}, ["tips"]) ??
    pickValue(raw.data ?? {}, ["tips"]);

  if (Array.isArray(value)) return value.filter(Boolean).join(" ");
  if (value && typeof value === "object") return Object.values(value).join(" ");
  return typeof value === "string" ? value : "";
}

/**
 * Normalisasi respons backend dengan bentuk apa pun yang wajar.
 * @throws {Error} jika respons bukan objek.
 */
export function normalizeResponse(raw) {
  if (!raw || typeof raw !== "object") {
    throw new Error("Format respons backend tidak dikenali.");
  }

  return {
    label: pickLabel(raw),
    confidence: pickConfidence(raw),
    tips: pickTips(raw),
    status: pickStatus(raw),
    top: pickTopPredictions(raw),
    scanId:
      pickValue(raw, ["scan_id", "scanId", "id"]) ??
      pickValue(raw.result ?? {}, ["id"]) ??
      null,
    raw,
  };
}

/* ------------------------------------------------------------
 *  Mode demo
 *  Skenario bisa dipaksa lewat query string:
 *    ?demo=low      -> simulasi AI kurang yakin
 *    ?demo=error    -> simulasi gagal koneksi
 *    ?demo=plastik  -> paksa kategori tertentu
 *    ?delay=800     -> percepat animasi (ms)
 * ---------------------------------------------------------- */
function readDemoOptions() {
  const params = new URLSearchParams(window.location.search);
  const demo = (params.get("demo") || "").toLowerCase();
  const delay = Number(params.get("delay")) || 2200;

  return { demo, delay: Math.min(Math.max(delay, 600), 6000) };
}

function mockClassify(file) {
  const { demo, delay } = readDemoOptions();

  return new Promise((resolve, reject) => {
    setTimeout(() => {
      if (demo === "error") {
        reject(new Error("Server sedang tidak dapat dihubungi (simulasi)."));
        return;
      }

      const seed = `${file?.name || "sampah"}${categoryOrder.length}`;
      const notWasteDemo = ["bukan", "bukan_sampah", "not-waste", "not_waste"].includes(demo);
      const forced = notWasteDemo
        ? "bukan_sampah"
        : categoryOrder.includes(demo)
          ? demo
          : null;
      const label = forced ?? categoryOrder[hashString(seed) % categoryOrder.length];
      const confidence =
        demo === "low"
          ? 0.48 + (hashString(seed) % 12) / 100
          : 0.88 + (hashString(seed) % 11) / 100;

      resolve({
        label,
        confidence: Math.min(confidence, 0.99),
        tips: "",
        scanId: `mock-${Date.now()}`,
        raw: null,
        mock: true,
      });
    }, delay);
  });
}

/**
 * Kirim foto ke backend (atau hasilkan contoh saat mode demo).
 * @param {File|Blob} file
 */
export async function classify(file) {
  if (!file) throw new Error("Belum ada foto untuk dipindai.");
  if (isMockMode()) return mockClassify(file);

  const raw = await apiClient.postImage(getApiConfig().endpoints.classify, file);
  return normalizeResponse(raw);
}

/** Kirim koreksi hasil AI (opsional, dipakai tombol feedback). */
export async function sendFeedback(scanId, correctLabel) {
  if (isMockMode() || !scanId) return { ok: true, mock: true };

  return apiClient.postJson(getApiConfig().endpoints.feedback, {
    scan_id: scanId,
    correct_label: correctLabel,
  });
}

/** Riwayat dari server (opsional; UI memakai localStorage). */
export async function fetchRemoteHistory() {
  if (isMockMode()) return [];
  return apiClient.get(getApiConfig().endpoints.history);
}

/** Cek koneksi backend — dipakai tombol "Uji koneksi" di Pengaturan. */
export async function checkHealth() {
  if (isMockMode()) {
    return {
      ok: true,
      mock: true,
      message: "Mode demo aktif, belum terhubung ke backend.",
    };
  }

  const started = performance.now();
  const raw = await apiClient.get(getApiConfig().endpoints.health);
  return { ok: true, mock: false, ms: Math.round(performance.now() - started), raw };
}

export { getMinConfidence, isMockMode };
export { categoryOrder, categories };
