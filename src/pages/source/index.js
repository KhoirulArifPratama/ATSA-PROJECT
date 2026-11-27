import { photoTips } from "@/data/tips.data";
import { escapeHtml } from "@/core/dom";
import { haptic } from "@/services/preference.service";
import { icon } from "@/ui/icons";

/**
 * Layar "Pilih Sumber": kamera langsung atau galeri.
 * Tombol memakai data-pick yang ditangani handler global di app.js.
 */
const sourcePage = {
  id: "source",
  title: "Pilih Sumber",
  render() {
    return `
      <section class="screen flow on" data-screen="source" aria-label="Pilih sumber foto">
        <header class="bar">
          <button class="back" data-go="home" aria-label="Kembali">${icon("chevron-left")}</button>
          <h1>Pilih Sumber</h1>
          <span class="bar-spacer"></span>
        </header>

        <p class="lead">Dari mana foto sampahnya?</p>

        <div class="source-list">
          <button class="source-card source-cam" data-pick="cam">
            <span class="source-ic">${icon("camera")}</span>
            <span class="source-body">
              <b>Kamera</b>
              <small>Ambil foto langsung dengan bingkai panduan</small>
            </span>
            <span class="source-go">${icon("arrow-right")}</span>
          </button>

          <button class="source-card" data-pick="gal">
            <span class="source-ic">${icon("image")}</span>
            <span class="source-body">
              <b>Galeri</b>
              <small>Pilih foto yang sudah ada di perangkat</small>
            </span>
            <span class="source-go">${icon("arrow-right")}</span>
          </button>
        </div>

        <div class="card photo-tips">
          <h2><span class="tip-icon">${icon("bulb")}</span>Supaya hasil akurat</h2>
          <ul class="check-list">
            ${photoTips.map((tip) => `<li>${escapeHtml(tip)}</li>`).join("")}
          </ul>
        </div>

        <p class="privacy-note">${icon("shield")}Foto hanya dipakai untuk analisis dan tidak dibagikan.</p>
      </section>`;
  },
  mount() {
    haptic(10);
  },
};

export default sourcePage;
