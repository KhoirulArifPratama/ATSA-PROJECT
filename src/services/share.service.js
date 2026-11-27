/**
 * Bagikan hasil pindaian lewat Web Share API,
 * dengan fallback menyalin teks ke clipboard.
 *
 * @returns {Promise<"shared"|"copied"|"cancelled"|"failed">}
 */
export async function shareResult({ category, confidence }) {
  if (!category) return "failed";

  const percent = Math.round((Number(confidence) || 0) * 100);
  const text =
    `Sampah ini terdeteksi sebagai ${category.name} (${percent}% yakin). ` +
    `Buang ke tempat sampah ${category.bin.name} (${category.bin.type}). ` +
    "Dipindai dengan ATSA.";

  try {
    if (navigator.share) {
      await navigator.share({ title: "Hasil ATSA", text });
      return "shared";
    }

    if (!navigator.clipboard?.writeText) return "failed";
    await navigator.clipboard.writeText(text);
    return "copied";
  } catch (error) {
    if (error?.name === "AbortError") return "cancelled";
    return "failed";
  }
}
