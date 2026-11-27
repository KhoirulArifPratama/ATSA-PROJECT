import { $, escapeHtml, setIcon } from "@/core/dom";
import { navigate } from "@/core/navigation";
import { scanState } from "@/core/scan-state";
import { categories } from "@/data/categories.data";
import { shareResult } from "@/services/share.service";
import { toast } from "@/ui/toast";
import { icon } from "@/ui/icons";

const RING_LENGTH = 2 * Math.PI * 52;

/**
 * Layar hasil klasifikasi. Data diambil dari state pindaian terakhir,
 * jadi halaman ini juga dipakai saat membuka item dari Riwayat.
 */
const resultPage = {
  id: "result",
  title: "Hasil",
  render() {
    return `
      <section class="screen flow result-screen on" data-screen="result" aria-label="Hasil klasifikasi">
        <header class="bar">
          <button class="back" data-go="home" aria-label="Kembali ke beranda">${icon("chevron-left")}</button>
          <h1>Hasil</h1>
          <button class="icon-btn icon-btn-sm" id="share-result" aria-label="Bagikan hasil">${icon("share")}</button>
        </header>

        <div class="result-hero" id="result-hero">
          <span class="result-ring" aria-hidden="true"></span>
          <span class="result-emblem" id="result-icon">${icon("bottle")}</span>
          <p class="eyebrow">Jenis sampah terdeteksi</p>
          <h2 id="result-name">Plastik</h2>
          <div class="confidence">
            <svg class="ring" viewBox="0 0 120 120" aria-hidden="true">
              <circle class="ring-bg" cx="60" cy="60" r="52"></circle>
              <circle class="ring-fill" id="confidence-ring" cx="60" cy="60" r="52"></circle>
            </svg>
            <div class="confidence-text">
              <b id="confidence-value">95%</b>
              <small>yakin</small>
            </div>
          </div>
          <p class="confidence-note" id="confidence-note">AI cukup yakin dengan hasil ini.</p>
        </div>

        <div class="card bin-card" id="bin-card">
          <span class="bin-icon" id="bin-icon">${icon("trash")}</span>
          <div class="bin-text">
            <small>Buang ke tempat sampah</small>
            <b id="bin-name">Kuning · Anorganik</b>
            <span id="bin-desc">Pisahkan dari sampah organik.</span>
          </div>
        </div>

        <div class="card">
          <div class="card-head">
            <span class="mini-emblem" id="examples-icon">${icon("search")}</span>
            <h3>Contoh benda</h3>
          </div>
          <p class="card-body" id="result-examples">—</p>
        </div>

        <div class="card">
          <div class="card-head">
            <span class="mini-emblem">${icon("check")}</span>
            <h3>Cara memilah</h3>
          </div>
          <ol class="steps" id="result-steps"></ol>
        </div>

        <div class="tip-card tip-card-soft" id="fact-card">
          <span class="tip-icon">${icon("bulb")}</span>
          <div><b>Tahukah kamu?</b><p id="result-fact"></p></div>
        </div>

        <div class="warn-note" id="result-avoid" hidden>
          ${icon("hazard")}
          <p id="result-avoid-text"></p>
        </div>

        <div class="foot">
          <button class="btn btn-primary btn-lg" id="result-again">
            ${icon("camera")}Pindai lagi
          </button>
          <div class="foot-row">
            <button class="btn btn-soft" data-go="home">Kembali ke Beranda</button>
            <button class="btn btn-soft" data-go="history">Lihat riwayat</button>
          </div>
        </div>
      </section>`;
  },
  mount(ctx) {
    const data = scanState.lastResult;
    if (!data) {
      navigate("home");
      return;
    }

    const category = data.category || categories[data.label];
    if (!category) {
      navigate("home");
      return;
    }

    const root = ctx.root;
    const confidence = Number(data.conf) || 0;
    const percent = Math.round(confidence * 100);

    const hero = $("#result-hero", root);
    hero.style.setProperty("--c", category.color);
    hero.style.setProperty("--tint", category.tint);

    setIcon($("#result-icon", root), category.icon);
    $("#result-name", root).textContent = category.name;
    $("#confidence-value", root).textContent = `${percent}%`;
    $("#confidence-note", root).textContent =
      percent >= 90
        ? "AI sangat yakin dengan hasil ini."
        : percent >= 80
          ? "AI cukup yakin. Cek kembali objeknya, ya."
          : "Keyakinan masih rendah. Pastikan objek sesuai.";

    const ring = $("#confidence-ring", root);
    ring.style.strokeDashoffset = String(RING_LENGTH);
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        ring.style.strokeDashoffset = String(RING_LENGTH * (1 - confidence));
      });
    });

    const binCard = $("#bin-card", root);
    binCard.style.setProperty("--bin", category.bin.color);
    $("#bin-name", root).textContent = `${category.bin.name} · ${category.bin.type}`;
    $("#bin-desc", root).textContent = "Pisahkan dari jenis sampah lain.";
    setIcon($("#bin-icon", root), "trash");

    $("#result-examples", root).textContent = category.examples;

    const steps = data.tips ? [data.tips, ...category.how] : category.how;
    $("#result-steps", root).innerHTML = steps
      .map((step) => `<li>${escapeHtml(step)}</li>`)
      .join("");

    $("#result-fact", root).textContent = category.fact;

    const avoid = $("#result-avoid", root);
    avoid.hidden = !category.avoid;
    $("#result-avoid-text", root).textContent = category.avoid || "";

    $("#share-result", root).addEventListener("click", async () => {
      const outcome = await shareResult({ category, confidence });
      if (outcome === "copied") toast("Hasil disalin ke clipboard.");
      if (outcome === "failed") toast("Tidak bisa membagikan hasil.", "error");
    });

    $("#result-again", root).addEventListener("click", () => navigate("source"));
  },
};

export default resultPage;
