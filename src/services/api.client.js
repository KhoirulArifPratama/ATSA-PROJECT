import { getApiConfig } from "@/config/api.config";
import { getDeviceId } from "@/core/device-id";

/**
 * Klien HTTP tipis untuk backend ATSA.
 * Tidak tahu apa pun soal kategori atau UI — hanya kirim/terima JSON.
 * Semua alamat & batas waktu berasal dari src/config/api.config.js.
 */

const ABSOLUTE_URL = /^https?:\/\//i;

function buildUrl(path) {
  if (ABSOLUTE_URL.test(path)) return path;

  const base = String(getApiConfig().baseUrl || "").replace(/\/+$/, "");
  if (!base) {
    throw new Error(
      "Alamat backend belum diisi. Buka Pengaturan untuk mengisi alamat API.",
    );
  }
  return base + path;
}

async function request(path, options = {}) {
  const { timeoutMs } = getApiConfig();
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(buildUrl(path), {
      ...options,
      headers: {
        ...(options.headers || {}),
        /* Identitas perangkat anonim (tanpa login). */
        "X-Device-Id": getDeviceId(),
      },
      signal: controller.signal,
    });

    if (!response.ok) {
      let message = `Backend membalas ${response.status}. Coba lagi sebentar.`;
      try {
        const payload = await response.json();
        const detail = payload?.detail;
        if (typeof detail === "string") message = detail;
        else if (detail?.message) message = detail.message;
      } catch {
        /* respons bukan JSON; pakai pesan umum */
      }
      throw new Error(message);
    }

    const type = response.headers.get("content-type") || "";
    if (type.includes("application/json")) return await response.json();
    return await response.text();
  } catch (error) {
    if (error?.name === "AbortError") {
      throw new Error("Koneksi ke server terlalu lama. Coba lagi.");
    }
    if (error instanceof TypeError) {
      throw new Error(
        "Tidak bisa terhubung ke server. Periksa koneksi atau alamat backend.",
      );
    }
    throw error;
  } finally {
    clearTimeout(timer);
  }
}

/*
 * Vercel membatasi body request 4,5 MB. Foto dari galeri ponsel sering lebih
 * besar, jadi perkecil dulu di browser sebelum dikirim ke backend.
 */
const UPLOAD_MAX_BYTES = 3.5 * 1024 * 1024;

async function shrinkForUpload(file) {
  if (typeof Blob === "undefined" || !(file instanceof Blob)) return file;
  if (!file.size || file.size <= UPLOAD_MAX_BYTES) return file;
  if (typeof document === "undefined" || typeof createImageBitmap !== "function") {
    return file;
  }

  try {
    const bitmap = await createImageBitmap(file);
    const scale = Math.min(1, 1600 / Math.max(bitmap.width, bitmap.height));
    const width = Math.max(1, Math.round(bitmap.width * scale));
    const height = Math.max(1, Math.round(bitmap.height * scale));

    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) return file;

    ctx.drawImage(bitmap, 0, 0, width, height);
    bitmap.close?.();

    const blob = await new Promise((resolve) => {
      canvas.toBlob(resolve, "image/jpeg", 0.82);
    });

    if (blob && blob.size < file.size) return blob;
    return file;
  } catch {
    return file;
  }
}

export const apiClient = {
  get(path) {
    return request(path, { method: "GET" });
  },

  delete(path) {
    return request(path, { method: "DELETE" });
  },

  postJson(path, payload) {
    return request(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  /** Kirim foto sebagai multipart/form-data dengan field "image". */
  async postImage(path, file) {
    const payload = await shrinkForUpload(file);
    const body = new FormData();
    body.append("image", payload, file?.name || "foto.jpg");

    /* Content-Type sengaja tidak di-set agar browser menulis boundary. */
    return request(path, { method: "POST", body });
  },
};
