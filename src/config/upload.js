/** Batas & validasi berkas gambar yang boleh dipindai. */
export const uploadConfig = Object.freeze({
  accept: "image/*",
  maxBytes: 15 * 1024 * 1024,
});

/**
 * @returns {string|null} pesan kesalahan, atau null jika valid.
 */
export function validateImageFile(file) {
  if (!file) return "Belum ada foto untuk dipindai.";
  if (!file.type || !file.type.startsWith("image/")) {
    return "File harus berupa gambar (JPG/PNG).";
  }
  if (file.size > uploadConfig.maxBytes) {
    return `Ukuran foto terlalu besar (maks. ${Math.round(uploadConfig.maxBytes / 1024 / 1024)} MB).`;
  }
  return null;
}
