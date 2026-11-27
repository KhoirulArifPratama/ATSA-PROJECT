import { $, prefersReducedMotion } from "@/core/dom";
import { navigate } from "@/core/navigation";
import { scanState } from "@/core/scan-state";
import { loadingSteps } from "@/data/tips.data";
import { classify } from "@/services/classification.service";
import { toast } from "@/ui/toast";
import { handleClassification, showFailure } from "@/pages/shared/scan-flow";

/**
 * Layar memuat: animasi progres + panggilan klasifikasi.
 * Hasil/gagal langsung diteruskan ke layar berikutnya.
 */
let timer = null;
let cancelled = false;

function stopTimer() {
  if (timer) {
    window.clearInterval(timer);
    timer = null;
  }
}

function wait(ms) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

const loadingPage = {
  id: "loading",
  title: "Memuat",
  render() {
    return `
      <section class="screen center loading-screen on" data-screen="loading" aria-label="Menganalisis foto">
        <div class="scan-stage">
          <img id="scan-img" alt="">
          <div class="scan-shade"></div>
          <div class="scan-line"></div>
          <div class="scan-frame" aria-hidden="true">
            <span class="corner tl"></span><span class="corner tr"></span>
            <span class="corner bl"></span><span class="corner br"></span>
          </div>
        </div>
        <h2 class="load-title">Memuat…</h2>
        <p class="load-sub" id="load-step" aria-live="polite">AI sedang menganalisis fotomu</p>
        <div class="load-bar"><i id="load-bar"></i></div>
        <button class="link-btn" id="cancel-scan">Batalkan pindaian</button>
      </section>`;
  },
  async mount(ctx) {
    cancelled = false;
    const root = ctx.root;

    if (!scanState.file) {
      navigate("source");
      return;
    }

    const bar = $("#load-bar", root);
    const stepEl = $("#load-step", root);
    const scanImage = $("#scan-img", root);

    if (scanImage && scanState.previewUrl) scanImage.src = scanState.previewUrl;

    let step = 0;
    let progress = 8;
    if (bar) bar.style.width = "8%";
    if (stepEl) stepEl.textContent = loadingSteps[0];

    stopTimer();
    timer = window.setInterval(() => {
      step = Math.min(step + 1, loadingSteps.length - 1);
      if (stepEl) stepEl.textContent = loadingSteps[step];
      progress = Math.min(92, progress + 22);
      if (bar) bar.style.width = `${progress}%`;
    }, 780);

    $("#cancel-scan", root).addEventListener("click", () => {
      cancelled = true;
      stopTimer();
      toast("Pindaian dibatalkan.");
      navigate("preview");
    });

    try {
      const result = await classify(scanState.file);
      if (cancelled || !ctx.isCurrent()) return;

      stopTimer();
      if (bar) bar.style.width = "100%";
      await wait(prefersReducedMotion() ? 0 : 380);
      if (cancelled || !ctx.isCurrent()) return;

      await handleClassification(result);
    } catch (error) {
      if (cancelled || !ctx.isCurrent()) return;

      stopTimer();
      if (bar) bar.style.width = "100%";
      console.error("[ATSA] klasifikasi gagal:", error);
      await showFailure(
        error?.message || "Terjadi kendala saat memindai. Coba lagi ya!",
        { title: "Gagal memindai", error: true },
      );
    }
  },
  unmount() {
    cancelled = true;
    stopTimer();
  },
};

export default loadingPage;
