import { getApiConfig, isMockMode } from "@/config/api.config";
import { apiClient } from "./api.client";

/**
 * Layanan identitas perangkat (tanpa login).
 * Backend memakai header "X-Device-Id" untuk memisahkan data tiap perangkat.
 */

export { getDeviceId, resetDeviceId } from "@/core/device-id";

/** Hapus seluruh data scan perangkat ini di server (bila backend aktif). */
export async function clearRemoteData() {
  if (isMockMode()) return { ok: true, skipped: true, mock: true };

  const { endpoints } = getApiConfig();
  return apiClient.delete(endpoints.history);
}
