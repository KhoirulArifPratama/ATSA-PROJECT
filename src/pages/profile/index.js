import {
  getApiConfig,
  resetApiConfig,
  updateApiConfig,
} from "@/config/api.config";
import { $, escapeHtml } from "@/core/dom";
import { navigate } from "@/core/navigation";
import { clearScanFile, setLastResult } from "@/core/scan-state";
import { appInfo } from "@/data/app.data";
import { checkHealth } from "@/services/classification.service";
import { clearRemoteData, resetDeviceId } from "@/services/device.service";
import {
  clearHistory,
  getLevelInfo,
  getStats,
} from "@/services/history.service";
import {
  clearProfile,
  displayName,
  getHaptic,
  getName,
  haptic,
  setHaptic,
  setName,
} from "@/services/preference.service";
import { isDarkTheme, toggleTheme } from "@/services/theme.service";
import { toast } from "@/ui/toast";
import { icon } from "@/ui/icons";

function initial(name) {
  return (name || "Sahabat Bumi").trim().charAt(0).toUpperCase() || "S";
}

/** Perbarui semua nilai dinamis pada layar profil. */
function syncProfile(root) {
  const name = getName();
  const stats = getStats();
  const levelInfo = getLevelInfo(stats);

  $("#avatar", root).textContent = initial(displayName());
  $("#name-input", root).value = name;
  $("#profile-level", root).textContent =
    `${levelInfo.level.name} · ${levelInfo.points} poin eko`;

  $("#theme-switch", root).setAttribute("aria-checked", String(isDarkTheme()));
  $("#haptic-switch", root).setAttribute("aria-checked", String(getHaptic()));

  const config = getApiConfig();
  const hasUrl = Boolean(config.baseUrl);
  const connected = hasUrl && !config.mock;
  const mode = connected
    ? "Backend terhubung"
    : config.mock
      ? "Mode demo"
      : "Belum terhubung";

  $("#ai-mode", root).textContent = mode;
  $("#ai-endpoint", root).textContent = hasUrl
    ? config.baseUrl
    : "Belum terhubung ke backend";
  $("#ai-desc", root).textContent = connected
    ? "Foto akan dikirim ke API klasifikasi. Pastikan server dan model AI sudah berjalan."
    : hasUrl
      ? "Alamat backend sudah diisi, tetapi mode demo masih aktif. Matikan mode demo untuk mencoba API."
      : "Hasil klasifikasi masih contoh. Masukkan alamat backend lalu matikan mode demo saat API siap.";
  $("#ai-dot", root).className =
    `status-dot ${connected ? "online" : config.mock ? "" : "offline"}`.trim();

  $("#mock-switch", root).setAttribute("aria-checked", String(Boolean(config.mock)));
  $("#base-url", root).value = config.baseUrl || "";
  $("#app-version", root).textContent = appInfo.version;
}

/**
 * Layar profil: nama, tema, getaran, status AI, dan pengaturan pengembang.
 */
const profilePage = {
  id: "profile",
  title: "Profil",
  render() {
    return `
      <section class="screen tab on" data-screen="profile" aria-label="Profil dan pengaturan">
        <header class="page-head">
          <div>
            <p class="eyebrow">Pengaturan</p>
            <h1>Profil</h1>
          </div>
          <span class="head-emblem">${icon("user")}</span>
        </header>

        <div class="card profile-card">
          <div class="avatar" id="avatar">S</div>
          <div class="profile-fields">
            <label for="name-input">Namamu</label>
            <input id="name-input" maxlength="20" placeholder="Sahabat Bumi" autocomplete="off">
            <small id="profile-level">Pemula Hijau · 0 poin eko</small>
          </div>
        </div>

        <div class="card settings-card">
          <div class="setting-row">
            <div class="setting-text">
              <b>Mode gelap</b>
              <small>Lebih nyaman untuk mata di malam hari</small>
            </div>
            <button class="switch" id="theme-switch" role="switch" aria-checked="false" aria-label="Mode gelap"></button>
          </div>
          <div class="setting-row">
            <div class="setting-text">
              <b>Getaran</b>
              <small>Umpan balik halus saat memotret</small>
            </div>
            <button class="switch" id="haptic-switch" role="switch" aria-checked="true" aria-label="Getaran"></button>
          </div>
        </div>

        <div class="card ai-card">
          <div class="ai-head">
            <span class="status-dot" id="ai-dot"></span>
            <div>
              <b id="ai-mode">Mode demo</b>
              <small id="ai-endpoint">Belum terhubung ke backend</small>
            </div>
          </div>
          <p id="ai-desc">Hasil klasifikasi masih contoh. Aktifkan backend di pengaturan pengembang saat API sudah siap.</p>
          <button class="btn btn-soft btn-sm" id="test-ai">${icon("refresh")}Uji koneksi</button>
        </div>

        <details class="card dev-card" id="dev-card">
          <summary>
            <span>${icon("settings")}Pengaturan pengembang</span>
            ${icon("chevron-right", "chev")}
          </summary>
          <div class="dev-body">
            <div class="setting-row setting-row-tight">
              <div class="setting-text">
                <b>Mode demo</b>
                <small>Hasil palsu, tidak memanggil server</small>
              </div>
              <button class="switch" id="mock-switch" role="switch" aria-checked="true" aria-label="Mode demo"></button>
            </div>
            <label class="field">
              <span>Alamat backend</span>
              <input id="base-url" placeholder="https://api.atsa.id" spellcheck="false" autocomplete="off">
              <small>Kosongkan untuk tetap memakai mode demo.</small>
            </label>
            <div class="dev-actions">
              <button class="btn btn-soft btn-sm" id="save-api">Simpan</button>
              <button class="btn btn-ghost btn-sm" id="reset-api">Reset</button>
            </div>
            <div class="dev-note">
              <b>Simulasi untuk demo</b>
              <p>Tambahkan <code>?demo=low</code>, <code>?demo=error</code>, atau <code>?demo=plastik</code> di URL.</p>
            </div>
          </div>
        </details>

        <div class="card danger-card">
          <div class="setting-text">
            <b>Hapus semua data</b>
            <small>Riwayat, poin, dan nama hanya tersimpan di perangkat ini.</small>
          </div>
          <button class="btn btn-danger btn-sm" id="wipe">${icon("trash")}Hapus</button>
        </div>

        <p class="about">
          <b>${escapeHtml(appInfo.name)}</b> v<span id="app-version">${escapeHtml(appInfo.version)}</span> · Frontend demo.<br>
          AI Trash Sorting Assistant — membantu memilah sampah dengan computer vision.
        </p>
      </section>`;
  },
  mount(ctx) {
    const root = ctx.root;

    syncProfile(root);

    /* ---------- Nama ---------- */
    const nameInput = $("#name-input", root);
    nameInput.addEventListener("input", (event) => {
      const value = event.target.value.slice(0, 20);
      setName(value);
      $("#avatar", root).textContent = initial(displayName(value));
    });

    /* ---------- Tema ---------- */
    $("#theme-switch", root).addEventListener("click", () => {
      const theme = toggleTheme();
      $("#theme-switch", root).setAttribute("aria-checked", String(theme === "dark"));
    });

    /* ---------- Getaran ---------- */
    $("#haptic-switch", root).addEventListener("click", () => {
      const next = !getHaptic();
      setHaptic(next);
      $("#haptic-switch", root).setAttribute("aria-checked", String(next));
      if (next) haptic(14);
    });

    /* ---------- Mode demo ---------- */
    $("#mock-switch", root).addEventListener("click", () => {
      const config = getApiConfig();
      const next = !config.mock;
      if (!next && !config.baseUrl) {
        toast("Isi alamat backend dulu sebelum mematikan mode demo.", "error");
        return;
      }
      updateApiConfig({ mock: next });
      syncProfile(root);
      toast(next ? "Mode demo aktif." : "Mode demo dimatikan. Foto akan dikirim ke backend.");
    });

    /* ---------- Alamat backend ---------- */
    $("#save-api", root).addEventListener("click", () => {
      const baseUrl = $("#base-url", root).value.trim().replace(/\/+$/, "");
      updateApiConfig({ baseUrl });
      syncProfile(root);
      toast(baseUrl ? "Alamat backend disimpan." : "Alamat backend dikosongkan.");
    });

    $("#reset-api", root).addEventListener("click", () => {
      resetApiConfig();
      syncProfile(root);
      toast("Pengaturan API direset ke awal.");
    });

    /* ---------- Uji koneksi ---------- */
    $("#test-ai", root).addEventListener("click", async () => {
      const button = $("#test-ai", root);
      const original = button.innerHTML;
      button.disabled = true;
      button.textContent = "Menguji…";
      try {
        const result = await checkHealth();
        if (result.mock) {
          toast("Masih mode demo. Isi alamat backend untuk uji koneksi.");
        } else {
          toast(`Backend merespons dalam ${result.ms} ms.`);
        }
      } catch (error) {
        toast(error?.message || "Koneksi ke backend gagal.", "error");
      } finally {
        button.disabled = false;
        button.innerHTML = original;
      }
    });

    /* ---------- Hapus data ---------- */
    $("#wipe", root).addEventListener("click", async () => {
      const ok = window.confirm(
        "Hapus semua riwayat, poin, dan nama? Tindakan ini tidak bisa dibatalkan.",
      );
      if (!ok) return;

      const button = $("#wipe", root);
      button.disabled = true;

      let remoteOk = false;
      try {
        await clearRemoteData();
        remoteOk = true;
      } catch {
        remoteOk = false;
      }

      clearProfile();
      clearHistory();
      clearScanFile();
      setLastResult(null);

      /* ID perangkat diganti hanya bila data server sudah benar-benar
         terhapus, supaya data yatim tidak tertinggal. */
      if (remoteOk) resetDeviceId();

      toast(
        remoteOk
          ? "Data lokal dan data server berhasil dihapus."
          : "Data lokal dihapus. Data server belum terhapus karena backend tidak terhubung.",
        remoteOk ? "success" : "error",
      );

      button.disabled = false;
      navigate("home");
    });
  },
};

export default profilePage;
