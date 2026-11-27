/** Level gamifikasi. Poin = 10 x jumlah pindaian. */
export const levels = Object.freeze([
  { min: 0, name: "Pemula Hijau" },
  { min: 100, name: "Pejuang Daur Ulang" },
  { min: 300, name: "Pahlawan Bumi" },
  { min: 600, name: "Duta Bumi" },
]);

export const POINTS_PER_SCAN = 10;

/**
 * Hitung level dari total poin.
 * @returns {{ level: object, next: object|null, points: number, percent: number }}
 */
export function resolveLevel(points) {
  let index = 0;
  levels.forEach((level, i) => {
    if (points >= level.min) index = i;
  });

  const level = levels[index];
  const next = levels[index + 1] ?? null;
  const percent = next
    ? Math.min(100, Math.round(((points - level.min) / (next.min - level.min)) * 100))
    : 100;

  return { level, next, points, percent };
}
