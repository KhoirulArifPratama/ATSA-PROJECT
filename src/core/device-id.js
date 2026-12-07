import { storage } from "./storage";

/**
 * Identitas perangkat anonim untuk backend (tanpa login).
 *
 * Dibuat sekali dan disimpan di localStorage. Nilainya dikirim sebagai
 * header "X-Device-Id" agar data scan/riwayat tidak tercampur antar
 * perangkat. ID ini bukan autentikasi — hanya pemisah data.
 */

const KEY = "device_id";
const MIN_LENGTH = 8;
const MAX_LENGTH = 64;

function createId() {
  try {
    if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID();
  } catch {
    /* crypto bisa diblokir di konteks non-secure; pakai fallback */
  }

  const random = () => Math.random().toString(16).slice(2);
  return `dev-${Date.now().toString(36)}-${random()}${random()}`;
}

export function getDeviceId() {
  const saved = storage.get(KEY, "");
  if (
    typeof saved === "string" &&
    saved.length >= MIN_LENGTH &&
    saved.length <= MAX_LENGTH
  ) {
    return saved;
  }

  const id = createId().slice(0, MAX_LENGTH);
  storage.set(KEY, id);
  return id;
}

/** Hapus identitas perangkat (dipakai saat "Hapus semua data"). */
export function resetDeviceId() {
  storage.remove(KEY);
}
