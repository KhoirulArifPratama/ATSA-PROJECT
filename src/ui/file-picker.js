import { uploadConfig } from "@/config/upload";

/**
 * Buka pemilih berkas bawaan browser.
 * @param {{ capture?: boolean }} options capture=true memakai kamera perangkat
 * @returns {Promise<File|null>}
 */
export function pickImage({ capture = false } = {}) {
  return new Promise((resolve) => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = uploadConfig.accept;
    input.hidden = true;
    if (capture) input.setAttribute("capture", "environment");

    let settled = false;

    const finish = (file) => {
      if (settled) return;
      settled = true;
      window.removeEventListener("focus", onFocus);
      input.remove();
      resolve(file);
    };

    const onFocus = () => {
      /* Pengguna menutup dialog tanpa memilih file. */
      window.setTimeout(() => {
        if (!input.files || input.files.length === 0) finish(null);
      }, 600);
    };

    input.addEventListener("change", () => {
      finish(input.files?.[0] ?? null);
    });

    document.body.appendChild(input);
    window.addEventListener("focus", onFocus);
    input.click();
  });
}
