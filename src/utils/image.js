/**
 * Membuat thumbnail persegi kecil dari blob/data URL.
 * Dipakai untuk menyimpan riwayat tanpa menaruh foto asli di localStorage.
 */
export function makeThumbnail(source, size = 160, quality = 0.72) {
  return new Promise((resolve) => {
    const image = new Image();

    image.onload = () => {
      try {
        const canvas = document.createElement("canvas");
        const side = Math.min(image.width, image.height);
        canvas.width = size;
        canvas.height = size;

        const ctx = canvas.getContext("2d");
        ctx.drawImage(
          image,
          (image.width - side) / 2,
          (image.height - side) / 2,
          side,
          side,
          0,
          0,
          size,
          size,
        );

        resolve(canvas.toDataURL("image/jpeg", quality));
      } catch {
        resolve("");
      }
    };

    image.onerror = () => resolve("");
    image.src = source;
  });
}
