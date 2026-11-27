import { navigate } from "@/core/navigation";
import {
  choosePhoto,
  openRecord,
  requestCamera,
  showFailure,
} from "@/pages/shared/scan-flow";
import { getHistory } from "@/services/history.service";
import { initTheme } from "@/services/theme.service";

initTheme();

function currentScreen() {
  return document.querySelector("#screen-root > .screen")?.dataset.screen || "home";
}

/**
 * Satu handler klik untuk seluruh aplikasi.
 * Halaman hanya perlu menulis atribut data-* pada tombol.
 */
document.addEventListener("click", (event) => {
  const target = event.target.closest(
    "[data-go],[data-pick],[data-cat],[data-filter],[data-history]",
  );
  if (!target) return;

  /* 1. Ambil foto / pilih galeri */
  if (target.dataset.pick === "cam") {
    void requestCamera();
    return;
  }
  if (target.dataset.pick === "gal") {
    void choosePhoto("gallery");
    return;
  }

  /* 2. Kategori di Beranda -> buka panduan pada kategori itu */
  if (target.dataset.cat) {
    navigate("guide", { category: target.dataset.cat, force: true });
    return;
  }

  /* 3. Filter riwayat ditangani oleh halaman Riwayat sendiri */
  if (target.dataset.filter) return;

  /* 4. Buka detail riwayat */
  if (target.dataset.history) {
    const record = getHistory().find((item) => item.id === target.dataset.history);
    if (record) openRecord(record);
    return;
  }

  /* 5. Navigasi umum */
  if (target.dataset.go) {
    navigate(target.dataset.go);
  }
});

/* Escape mengikuti layar yang sedang aktif. */
document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;

  const screen = currentScreen();

  if (screen === "loading") {
    document.querySelector("#cancel-scan")?.click();
    return;
  }
  if (screen === "camera" || screen === "preview") {
    navigate("source");
    return;
  }
  if (screen === "source") {
    navigate("home");
    return;
  }
  if (screen === "result" || screen === "fail") {
    navigate("home");
  }
});

/**
 * Buka layar tertentu lewat URL, berguna untuk demo/QA:
 * ?layar=hasil | ?layar=kurang-yakin | ?layar=riwayat | ?layar=panduan
 *
 * Dipanggil dari main.js setelah router siap.
 */
export function applyQueryRoute() {
  const params = new URLSearchParams(location.search);
  const startAt = params.get("layar");

  if (startAt === "hasil" && getHistory().length) {
    return openRecord(getHistory()[0]);
  }
  if (startAt === "kurang-yakin") {
    return showFailure("Coba foto yang lebih jelas ya!");
  }
  if (startAt === "riwayat") {
    return navigate("history");
  }
  if (startAt === "panduan") {
    return navigate("guide");
  }

  return Promise.resolve();
}
