/**
 * Kendali kamera langsung (getUserMedia) tanpa menyentuh DOM halaman.
 * Halaman kamera cukup membuat instance, lalu memanggil start/stop/capture.
 */

export function isLiveCameraSupported() {
  return Boolean(
    window.isSecureContext &&
      navigator.mediaDevices &&
      typeof navigator.mediaDevices.getUserMedia === "function",
  );
}

export function cameraErrorMessage(error) {
  const name = error?.name;

  if (name === "NotAllowedError" || name === "SecurityError") {
    return "Izin kamera ditolak. Aktifkan izin kamera di pengaturan browser, atau pakai kamera bawaan.";
  }
  if (name === "NotFoundError" || name === "DevicesNotFoundError") {
    return "Kamera tidak ditemukan di perangkat ini. Pakai kamera bawaan di bawah.";
  }
  if (name === "NotReadableError" || name === "TrackStartError") {
    return "Kamera sedang dipakai aplikasi lain. Tutup aplikasi tersebut lalu coba lagi.";
  }
  if (!window.isSecureContext) {
    return "Kamera langsung membutuhkan HTTPS atau localhost. Pakai kamera bawaan di bawah.";
  }
  return "Kamera tidak bisa dibuka. Pakai kamera bawaan di bawah.";
}

export class CameraController {
  constructor({ video, facing = "environment" } = {}) {
    this.video = video;
    this.facing = facing;
    this.stream = null;
    this.starting = false;
    this.torch = false;
    this.torchSupported = false;
  }

  get isStreaming() {
    return Boolean(this.stream);
  }

  async start() {
    if (!this.video || this.stream || this.starting) return;
    if (!isLiveCameraSupported()) {
      throw new Error(
        "Browser ini belum mendukung kamera langsung. Pakai kamera bawaan di bawah.",
      );
    }

    this.starting = true;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: {
          facingMode: this.facing,
          width: { ideal: 1920 },
          height: { ideal: 1080 },
        },
      });

      /* Halaman bisa saja sudah ditutup saat izin kamera muncul. */
      if (!this.video.isConnected) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }

      this.stream = stream;
      this.video.srcObject = stream;
      try {
        await this.video.play();
      } catch {
        /* autoplay bisa ditolak; pratinjau tetap tampil */
      }

      const track = stream.getVideoTracks()[0];
      const caps = track && typeof track.getCapabilities === "function"
        ? track.getCapabilities()
        : {};
      this.torchSupported = Boolean(caps && caps.torch);
      this.torch = false;
    } finally {
      this.starting = false;
    }
  }

  stop() {
    if (this.stream) {
      this.stream.getTracks().forEach((track) => track.stop());
      this.stream = null;
    }
    if (this.video) this.video.srcObject = null;

    this.torch = false;
    this.torchSupported = false;
  }

  async flip() {
    this.facing = this.facing === "environment" ? "user" : "environment";
    this.stop();
    await this.start();
    return this.facing;
  }

  async toggleTorch() {
    const track = this.stream && this.stream.getVideoTracks()[0];
    if (!track || !this.torchSupported) return this.torch;

    const next = !this.torch;
    await track.applyConstraints({ advanced: [{ torch: next }] });
    this.torch = next;
    return this.torch;
  }

  /**
   * Ambil frame video sebagai File JPEG.
   * Resolusi dibatasi agar encoding cepat tetapi tetap cukup untuk model.
   */
  capture({ maxSide = 1440, quality = 0.9 } = {}) {
    const video = this.video;
    if (!this.stream || !video || !video.videoWidth) {
      return Promise.reject(new Error("Kamera belum siap, tunggu sebentar."));
    }

    const scale = Math.min(1, maxSide / Math.max(video.videoWidth, video.videoHeight));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);

    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    return new Promise((resolve, reject) => {
      canvas.toBlob(
        (blob) => {
          if (!blob) {
            reject(new Error("Gagal mengambil foto. Coba lagi."));
            return;
          }
          resolve(
            new File([blob], `atsa-${Date.now()}.jpg`, { type: "image/jpeg" }),
          );
        },
        "image/jpeg",
        quality,
      );
    });
  }
}
