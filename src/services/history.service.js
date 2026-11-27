import { storage } from "@/core/storage";
import { categories } from "@/data/categories.data";
import { POINTS_PER_SCAN, resolveLevel } from "@/data/levels.data";
import { makeThumbnail } from "@/utils/image";

const HISTORY_KEY = "history";
const STATS_KEY = "stats";
const MAX_HISTORY = 40;

const EMPTY_STATS = Object.freeze({ scans: 0, streak: 0, last: "" });

function dayKey(date = new Date()) {
  return date.toDateString();
}

function isKnownCategory(id) {
  return Boolean(categories[id]);
}

/**
 * Statistik ringkas pengguna (semua tersimpan lokal di perangkat).
 */
export function getStats() {
  const value = storage.get(STATS_KEY, null);
  if (!value || typeof value !== "object") return { ...EMPTY_STATS };

  return {
    scans: Number(value.scans) || 0,
    streak: Number(value.streak) || 0,
    last: typeof value.last === "string" ? value.last : "",
  };
}

/**
 * Riwayat pindaian, terbaru lebih dulu. Entri rusak/kategori tak dikenal
 * otomatis dibuang supaya UI tidak pernah menampilkan data setengah jadi.
 */
export function getHistory() {
  const list = storage.get(HISTORY_KEY, []);
  if (!Array.isArray(list)) return [];

  return list
    .filter((entry) => entry && isKnownCategory(entry.label))
    .map((entry) => (entry.id ? entry : { ...entry, id: `h${entry.t || 0}` }));
}

export function findRecord(id) {
  return getHistory().find((entry) => entry.id === id) ?? null;
}

export function getPoints(stats = getStats()) {
  return stats.scans * POINTS_PER_SCAN;
}

export function getLevelInfo(stats = getStats()) {
  return resolveLevel(getPoints(stats));
}

/** Hitung komposisi kategori untuk kartu ringkasan riwayat. */
export function getComposition(records = getHistory()) {
  const counts = {};
  records.forEach((record) => {
    counts[record.label] = (counts[record.label] || 0) + 1;
  });

  return {
    total: records.length,
    counts,
  };
}

function updateStreak(stats) {
  const today = dayKey();
  const yesterday = dayKey(new Date(Date.now() - 86_400_000));

  if (stats.last === today) return stats;

  return {
    ...stats,
    streak: stats.last === yesterday ? stats.streak + 1 : 1,
    last: today,
  };
}

/**
 * Simpan satu hasil pindaian: perbarui statistik, tambahkan riwayat,
 * lalu buat thumbnail kecil dari foto (tanpa menyimpan foto asli).
 *
 * @param {{ id: string, label: string, conf: number, tips?: string, t?: number }} record
 * @param {string|null} previewUrl URL blob foto yang sedang dipindai
 * @returns {{ record: object, stats: object, history: object[] }}
 */
export function recordScan(record, previewUrl = null) {
  const entry = {
    id: record.id,
    label: record.label,
    conf: Number(record.conf) || 0,
    tips: record.tips || "",
    t: record.t || Date.now(),
    img: record.img || "",
  };

  const base = getStats();
  const stats = updateStreak({ ...base, scans: base.scans + 1 });
  storage.set(STATS_KEY, stats);

  const history = [entry, ...getHistory()].slice(0, MAX_HISTORY);
  storage.set(HISTORY_KEY, history);

  if (previewUrl) {
    makeThumbnail(previewUrl).then((img) => {
      if (!img) return;
      const current = getHistory();
      const target = current.find((item) => item.id === entry.id);
      if (!target) return;
      target.img = img;
      storage.set(HISTORY_KEY, current);
    });
  }

  return { record: entry, stats, history };
}

/** Hapus seluruh data aktivitas (riwayat + statistik). */
export function clearHistory() {
  storage.remove(HISTORY_KEY);
  storage.remove(STATS_KEY);
}

/** Urutan tampil kategori (untuk filter & layout). */
export const categoryOrder = ["organik", "plastik", "kertas", "kaca", "logam", "b3"];

/** Master data kategori (dipakai riwayat & panduan). */
export { categories };
