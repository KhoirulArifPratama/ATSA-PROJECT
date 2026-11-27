import { $, escapeHtml } from "@/core/dom";
import { navigate } from "@/core/navigation";
import { scanState } from "@/core/scan-state";
import { haptic } from "@/services/preference.service";
import { icon } from "@/ui/icons";

/**
 * Layar pratinjau foto sebelum dikirim ke AI.
 */
const previewPage = {
  id: "preview",
  title: "Pratinjau",
  render() {
    const src = scanState.previewUrl ? escapeHtml(scanState.previewUrl) : "";

    return `
      <section class="screen flow on" data-screen="preview" aria-label="Pratinjau foto">
        <header class="bar">
          <button class="back" data-go="source" aria-label="Kembali">${icon("chevron-left")}</button>
          <h1>Pratinjau</h1>
          <span class="bar-spacer"></span>
        </header>

        <div class="preview-wrap">
          <img id="preview-img" src="${src}" alt="Pratinjau foto sampah">
          <span class="preview-tag"><span class="pulse-dot"></span>Siap dipindai</span>
        </div>

        <div class="preview-meta">
          <span>${icon("spark")}AI akan mengenali jenis sampah</span>
        </div>

        <div class="foot">
          <button class="btn btn-primary btn-lg" id="scan-btn">
            Pindai Sekarang${icon("arrow-right")}
          </button>
          <div class="foot-row">
            <button class="btn btn-soft" data-pick="cam">${icon("camera")}Ambil ulang</button>
            <button class="btn btn-soft" data-pick="gal">${icon("image")}Ganti foto</button>
          </div>
        </div>
      </section>`;
  },
  mount(ctx) {
    if (!scanState.file || !scanState.previewUrl) {
      navigate("source");
      return;
    }

    const img = $("#preview-img", ctx.root);
    if (img) img.src = scanState.previewUrl;

    $("#scan-btn", ctx.root).addEventListener("click", () => {
      haptic(14);
      navigate("loading");
    });
  },
};

export default previewPage;
