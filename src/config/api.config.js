import { envConfig } from "./env";
import { storage } from "@/core/storage";

/**
 * Konfigurasi API aktif = default dari .env + override yang disimpan
 * lewat halaman Pengaturan (localStorage). Tidak ada URL yang ditulis
 * langsung di komponen halaman.
 */
const STORAGE_KEY = "api";

const DEFAULTS = Object.freeze({
  baseUrl: envConfig.apiBaseUrl,
  mock: envConfig.useMock,
  minConfidence: envConfig.minConfidence,
  timeoutMs: envConfig.timeoutMs,
  endpoints: envConfig.endpoints,
});

export function getApiConfig() {
  const saved = storage.get(STORAGE_KEY, {});
  const safe = saved && typeof saved === "object" ? saved : {};

  return {
    ...DEFAULTS,
    ...safe,
    endpoints: { ...DEFAULTS.endpoints, ...(safe.endpoints || {}) },
  };
}

export function updateApiConfig(patch) {
  const next = {
    ...getApiConfig(),
    ...patch,
    endpoints: { ...getApiConfig().endpoints, ...(patch?.endpoints || {}) },
  };
  storage.set(STORAGE_KEY, next);
  return next;
}

export function resetApiConfig() {
  storage.remove(STORAGE_KEY);
  return getApiConfig();
}

/** Mode demo aktif jika diminta, atau jika alamat backend belum diisi. */
export function isMockMode() {
  const config = getApiConfig();
  return Boolean(config.mock) || !config.baseUrl;
}

export function getMinConfidence() {
  return getApiConfig().minConfidence;
}
