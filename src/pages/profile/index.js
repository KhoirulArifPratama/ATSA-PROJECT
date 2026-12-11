import { getApiConfig } from "@/config/api.config";
import { $, escapeHtml } from "@/core/dom";
import { navigate } from "@/core/navigation";
import { clearScanFile, setLastResult } from "@/core/scan-state";
import { appInfo } from "@/data/app.data";
import { clearRemoteData, resetDeviceId } from "@/services/device.service";
import {
  clearHistory,
  getStats,
} from "@/services/history.service";
import {
  clearProfile,
  getHaptic,
  getName,
  haptic,
  setHaptic,
  setName,
} from "@/services/preference.service";
import { isDarkTheme, toggleTheme } from "@/services/theme.service";
import { toast } from "@/ui/toast";
import { icon } from "@/ui/icons";

/** Perbarui semua nilai dinamis pada layar pengaturan. */
function syncProfile(root) {
  const name = getName();
  const stats = getStats();

  $("#name-input", root).value = name;
  $("#profile-stats", root).textContent =
    `${stats.scans} pindaian · ${stats.streak} hari beruntun`;

  $("#theme-switch", root).setAttribute("aria-checked", String(isDarkTheme()));
  $("#haptic-switch", root).setAttribute("aria-checked", String(getHaptic()));

  const config = getApiConfig();
  const hasUrl = Boolean(config.baseUrl);
  const connected = hasUrl && !config.mock;
  const mode = connected
    ? "Sistem aktif"
    : config.mock
      ? "Mode demo"
      : "Belum terhubung";

  $("#ai-mode", root).textContent = mode;
  $("#ai-endpoint", root).textContent = connected
    ? "Layanan klasifikasi aktif"
    : config.mock
      ? "Menggunakan contoh hasil"
      : "Menunggu koneksi layanan";
  $("#ai-desc", root).textContent = connected
    ? "Foto dipakai untuk mengenali jenis sampah dan memberi saran pemilahan."
    : "Aplikasi masih menampilkan contoh hasil. Coba lagi saat koneksi layanan tersedia.";
  $("#ai-dot", root).className =
    `status-dot ${connected ? "online" : config.mock ? "" : "offline"}`.trim();

  $("#app-version", root).textContent = appInfo.version;
}

/**
 * Layar pengaturan: nama panggilan, tema, getaran, status AI, dan opsi pengembang.
 */
const profilePage = {
  id: "profile",
  title: "Pengaturan",
  render() {
    return `
      <section class="screen tab on" data-screen="profile" aria-label="Pengaturan aplikasi">
        <header class="page-head">
          <div>
            <p class="eyebrow">Preferensi aplikasi</p>
            <h1>Pengaturan</h1>
          </div>
          <span class="head-emblem">${icon("settings")}</span>
        </header>

        <div class="card profile-card">
          <div class="profile-fields">
            <label for="name-input">Nama panggilan</label>
            <input id="name-input" maxlength="20" placeholder="Sahabat Bumi" autocomplete="off">
            <small id="profile-stats">0 pindaian · 0 hari beruntun</small>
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
              <small id="ai-endpoint">Menunggu koneksi layanan</small>
            </div>
          </div>
          <p id="ai-desc">Aplikasi masih menampilkan contoh hasil. Coba lagi saat koneksi layanan tersedia.</p>
        </div>

        <div class="card settings-card">
          <div class="setting-row">
            <div class="setting-text">
              <b>Privasi</b>
              <small>Foto hanya dipakai untuk klasifikasi dan tidak disimpan di server.</small>
            </div>
            <span class="head-emblem" style="width:40px;height:40px;border-radius:12px;flex:none;">${icon("leaf")}</span>
          </div>
          <div class="setting-row">
            <div class="setting-text">
              <b>Umpan balik & saran</b>
              <small>Bantu kami membuat ATSA lebih baik.</small>
            </div>
            <button class="btn btn-soft btn-sm" id="feedback-toggle" style="width:auto;min-height:40px;padding:8px 14px;">${icon("share")}Beri masukan</button>
          </div>
          <div class="feedback-panel" id="feedback-panel" hidden>
            <textarea id="feedback-text" rows="3" maxlength="600" placeholder="Tulis masukan atau saran Anda untuk ATSA…"></textarea>
            <div class="feedback-actions">
              <button class="btn btn-soft btn-sm" id="feedback-send">Kirim</button>
            </div>
          </div>
        </div>

        <div class="card danger-card">
          <div class="setting-text">
            <b>Hapus semua data</b>
            <small>Riwayat, statistik, dan nama hanya tersimpan di perangkat ini.</small>
          </div>
          <button class="btn btn-danger btn-sm" id="wipe">${icon("trash")}Hapus</button>
        </div>

        <p class="about">
          <b>${escapeHtml(appInfo.name)}</b> v<span id="app-version">${escapeHtml(appInfo.version)}</span><br>
          AI Trash Sorting Assistant — membantu memilah sampah dengan computer vision.
        </p>
      </section>`;
  },
  mount(ctx) {
    const root = ctx.root;

    syncProfile(root);

    /* ---------- Nama panggilan ---------- */
    const nameInput = $("#name-input", root);
    nameInput.addEventListener("input", (event) => {
      setName(event.target.value.slice(0, 20));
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

    /* ---------- Umpan balik & saran ---------- */
    const feedbackToggle = $("#feedback-toggle", root);
    const feedbackPanel = $("#feedback-panel", root);
    feedbackToggle.addEventListener("click", () => {
      const willShow = feedbackPanel.hasAttribute("hidden");
      if (willShow) {
        feedbackPanel.removeAttribute("hidden");
        $("#feedback-text", root)?.focus();
      } else {
        feedbackPanel.setAttribute("hidden", "");
      }
    });

    $("#feedback-send", root).addEventListener("click", () => {
      const field = $("#feedback-text", root);
      const message = (field?.value || "").trim();
      if (!message) {
        toast("Tulis dulu masukan atau saran Anda.", "error");
        return;
      }

      const subject = `Umpan Balik ATSA v${appInfo.version}`;
      const body =
        `${message}\n\n` +
        `---\n` +
        `Dikirim dari ATSA v${appInfo.version}\n` +
        `Halaman: ${window.location.origin}\n` +
        `Perangkat: ${navigator.userAgent}`;
      const mailto =
        `mailto:${appInfo.feedbackEmail}` +
        `?subject=${encodeURIComponent(subject)}` +
        `&body=${encodeURIComponent(body)}`;

      /* Buka aplikasi email dengan tujuan & isi sudah terisi. */
      window.location.href = mailto;
      if (field) field.value = "";
      feedbackPanel.setAttribute("hidden", "");
      toast("Aplikasi email dibuka — tekan Kirim. Terima kasih!");
    });

    /* ---------- Hapus data ---------- */
    $("#wipe", root).addEventListener("click", async () => {
      const ok = window.confirm(
        "Hapus semua riwayat, statistik, dan nama? Tindakan ini tidak bisa dibatalkan.",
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
