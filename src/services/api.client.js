import { getApiConfig } from "@/config/api.config";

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
      "Alamat backend belum diisi. Buka Profil › Pengaturan pengembang.",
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
      signal: controller.signal,
    });

    if (!response.ok) {
      throw new Error(`Backend membalas ${response.status}. Coba lagi sebentar.`);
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

export const apiClient = {
  get(path) {
    return request(path, { method: "GET" });
  },

  postJson(path, payload) {
    return request(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  /** Kirim foto sebagai multipart/form-data dengan field "image". */
  postImage(path, file) {
    const body = new FormData();
    body.append("image", file, file.name || "foto.jpg");

    /* Content-Type sengaja tidak di-set agar browser menulis boundary. */
    return request(path, { method: "POST", body });
  },
};
