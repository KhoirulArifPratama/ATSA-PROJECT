/**
 * Pembungkus localStorage dengan namespace dan fallback aman.
 * Data aplikasi memakai prefix "atsa." agar tidak bentrok.
 * Data lama dari versi "ecoscan." dimigrasikan sekali saat modul dimuat.
 */
const PREFIX = "atsa.";
const LEGACY_PREFIX = "ecoscan.";
const MIGRATED_KEYS = ["name", "theme", "haptic", "history", "stats", "api"];

function migrateLegacyKeys() {
  try {
    MIGRATED_KEYS.forEach((key) => {
      const legacy = localStorage.getItem(LEGACY_PREFIX + key);
      if (legacy == null) return;
      if (localStorage.getItem(PREFIX + key) == null) {
        localStorage.setItem(PREFIX + key, legacy);
      }
    });
  } catch {
    /* localStorage bisa diblokir; abaikan */
  }
}

migrateLegacyKeys();

export const storage = {
  get(key, fallback = null) {
    try {
      const raw = localStorage.getItem(PREFIX + key);
      if (raw == null) return fallback;
      return JSON.parse(raw);
    } catch {
      return fallback;
    }
  },

  set(key, value) {
    try {
      localStorage.setItem(PREFIX + key, JSON.stringify(value));
      return true;
    } catch {
      return false;
    }
  },

  remove(key) {
    try {
      localStorage.removeItem(PREFIX + key);
    } catch {
      /* ignore */
    }
  },
};