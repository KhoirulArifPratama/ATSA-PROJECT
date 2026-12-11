import { $ } from "@/core/dom";
import { navigate } from "@/core/navigation";
import {
  CameraController,
  cameraErrorMessage,
  isLiveCameraSupported,
} from "@/services/camera.service";
import { haptic } from "@/services/preference.service";
import { toast } from "@/ui/toast";
import { icon } from "@/ui/icons";
import { acceptFile, choosePhoto } from "@/pages/shared/scan-flow";

/**
 * Layar kamera langsung (getUserMedia).
 * Semua kendali kamera ada di CameraController; halaman hanya mengurus DOM.
 */
let controller = null;
let visibilityHandler = null;

const cameraPage = {
  id: "camera",
  title: "Kamera",
  render() {
    return `
      <section class="screen flow camera-screen on" data-screen="camera" aria-label="Kamera">
        <header class="cam-head">
          <button class="cam-btn" id="cam-close" aria-label="Tutup kamera">${icon("close")}</button>
          <span class="cam-title">Kamera</span>
          <button class="cam-btn" id="cam-flash" aria-label="Nyalakan lampu" hidden>${icon("flash")}</button>
        </header>

        <div class="cam-view" id="cam-view">
          <video id="cam-video" playsinline autoplay muted></video>
          <div class="cam-frame" aria-hidden="true">
            <span class="corner tl"></span><span class="corner tr"></span>
            <span class="corner bl"></span><span class="corner br"></span>
          </div>
          <p class="cam-hint">Letakkan sampah di dalam bingkai</p>

          <div class="cam-fallback" id="cam-fallback" hidden>
            <span class="fallback-ic">${icon("camera")}</span>
            <b>Kamera tidak bisa dibuka</b>
            <p id="cam-error">Izinkan akses kamera, atau pakai kamera bawaan perangkat.</p>
            <button class="btn btn-lime btn-sm" id="cam-native">Buka kamera bawaan</button>
          </div>
        </div>

        <div class="cam-bottom">
          <button class="cam-side" id="cam-gallery" aria-label="Buka galeri">
            ${icon("image")}
            <span>Galeri</span>
          </button>
          <button class="shutter" id="shutter" aria-label="Ambil foto"><span></span></button>
          <button class="cam-side" id="cam-flip" aria-label="Ganti kamera">
            ${icon("flip")}
            <span>Balik</span>
          </button>
        </div>
      </section>`;
  },
  async mount(ctx) {
    const root = ctx.root;
    const video = $("#cam-video", root);
    const fallback = $("#cam-fallback", root);
    const errorText = $("#cam-error", root);
    const shutter = $("#shutter", root);
    const flash = $("#cam-flash", root);
    const hint = $(".cam-hint", root);

    const showFallback = (message) => {
      if (!fallback) return;
      errorText.textContent = message;
      fallback.hidden = false;
      if (hint) hint.hidden = true;
      shutter.disabled = true;
    };

    const syncTorchButton = () => {
      if (!flash) return;
      const supported = Boolean(controller?.torchSupported);
      flash.hidden = !supported;
      flash.classList.toggle("active", Boolean(controller?.torch));
      flash.setAttribute(
        "aria-label",
        controller?.torch ? "Matikan lampu" : "Nyalakan lampu",
      );
    };

    /* ---------- Mulai kamera ---------- */
    if (!isLiveCameraSupported()) {
      showFallback(
        "Kamera langsung membutuhkan HTTPS atau localhost. Pakai kamera bawaan di bawah.",
      );
    } else {
      controller = new CameraController({ video });
      try {
        await controller.start();
        if (!ctx.isCurrent()) {
          controller.stop();
          controller = null;
          return;
        }
        shutter.disabled = false;
        if (hint) hint.hidden = false;
        syncTorchButton();
      } catch (error) {
        showFallback(cameraErrorMessage(error));
      }
    }

    /* ---------- Tombol ---------- */
    shutter.addEventListener("click", async () => {
      if (!controller?.isStreaming) {
        toast("Kamera belum siap, tunggu sebentar.", "error");
        return;
      }

      /* Getar tepat saat tombol ditekan — harus sinkron di dalam gesture
         agar haptic iOS ikut terpicu (bukan setelah await capture()). */
      haptic([15, 45, 20]);

      shutter.disabled = true;
      try {
        const file = await controller.capture();
        await acceptFile(file);
      } catch (error) {
        toast(error?.message || "Gagal mengambil foto. Coba lagi.", "error");
      } finally {
        shutter.disabled = false;
      }
    });

    $("#cam-close", root).addEventListener("click", () => navigate("source"));
    $("#cam-native", root).addEventListener("click", () => choosePhoto("camera"));
    $("#cam-gallery", root).addEventListener("click", () => choosePhoto("gallery"));

    flash.addEventListener("click", async () => {
      if (!controller?.torchSupported) return;
      try {
        await controller.toggleTorch();
        syncTorchButton();
      } catch {
        toast("Lampu kamera tidak bisa diatur.", "error");
      }
    });

    $("#cam-flip", root).addEventListener("click", async () => {
      if (!controller) return;
      try {
        await controller.flip();
        if (!ctx.isCurrent()) {
          controller.stop();
          return;
        }
        syncTorchButton();
      } catch (error) {
        showFallback(cameraErrorMessage(error));
      }
    });

    /* ---------- Jeda saat aplikasi disembunyikan ---------- */
    visibilityHandler = () => {
      if (!controller) return;
      if (document.hidden) {
        controller.stop();
      } else if (ctx.isCurrent()) {
        controller.start().catch((error) => showFallback(cameraErrorMessage(error)));
      }
    };
    document.addEventListener("visibilitychange", visibilityHandler);
  },
  unmount() {
    controller?.stop();
    controller = null;

    if (visibilityHandler) {
      document.removeEventListener("visibilitychange", visibilityHandler);
      visibilityHandler = null;
    }
  },
};

export default cameraPage;
