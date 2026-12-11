import { navigate } from "@/core/navigation";
import { scanState, setFailure, setLastResult, setScanFile } from "@/core/scan-state";
import { categories } from "@/data/categories.data";
import { getMinConfidence } from "@/services/classification.service";
import { isLiveCameraSupported } from "@/services/camera.service";
import { haptic } from "@/services/preference.service";
import { recordScan } from "@/services/history.service";
import { pickImage } from "@/ui/file-picker";
import { toast } from "@/ui/toast";
import { validateImageFile } from "@/config/upload";

/**
 * Alur bersama: pilih foto, buka kamera, tampilkan hasil/gagal.
 * Halaman cukup memanggil fungsi di sini agar logika tidak terduplikasi.
 */

export function requestCamera() {
  if (isLiveCameraSupported()) {
    return navigate("camera");
  }
  /* HTTP biasa / browser lama: pakai kamera bawaan perangkat. */
  return choosePhoto("camera");
}

/**
 * Validasi lalu jadikan foto aktif, kemudian buka layar pratinjau.
 * Dipakai oleh galeri, kamera bawaan, dan hasil jepretan kamera langsung.
 *
 * @param {File|null} file
 * @returns {Promise<File|null>}
 */
export async function acceptFile(file) {
  if (!file) return null;

  const error = validateImageFile(file);
  if (error) {
    toast(error, "error");
    return null;
  }

  setScanFile(file);
  haptic(10);
  await navigate("preview", { force: true });
  return file;
}

export async function choosePhoto(source = "gallery") {
  const file = await pickImage({ capture: source === "camera" });
  return acceptFile(file);
}

export function showFailure(message, options = {}) {
  setFailure({
    title: options.title || "AI kurang yakin",
    message: message || "Coba foto yang lebih jelas ya!",
    error: Boolean(options.error),
    notWaste: Boolean(options.notWaste),
    suggestions: Array.isArray(options.suggestions) ? options.suggestions : [],
  });
  haptic([20, 60, 20]);
  return navigate("fail");
}

export function openRecord(record) {
  const category = categories[record.label];
  if (!category) return;

  setLastResult({ ...record, category });
  return navigate("result");
}

/**
 * Terima hasil klasifikasi mentah, validasi, simpan, lalu buka layar hasil.
 * @param {{ label: string, confidence: number, tips?: string, status?: string, top?: {label:string,confidence:number}[] }} result
 * @param {{ manual?: boolean }} [options] manual = user memilih sendiri dari saran
 */
export function handleClassification(result, options = {}) {
  /* Model bisa memvalidasi bahwa objek bukan sampah (orang/hewan/benda). */
  if (result.label === "bukan_sampah") {
    /* Saran kategori sampah teratas, kalau ternyata ini sampah. */
    const wasteSuggestions = (result.top || [])
      .filter((item) => categories[item.label])
      .slice(0, 3);

    if (result.confidence < 0.6) {
      return showFailure("Coba foto yang lebih jelas ya!", {
        suggestions: wasteSuggestions,
      });
    }
    return showFailure(
      "Objek ini sepertinya bukan sampah. Arahkan kamera ke sampah yang ingin dipilah, ya.",
      { title: "Bukan Sampah", notWaste: true, suggestions: wasteSuggestions },
    );
  }

  const category = categories[result.label];
  if (!category) {
    return showFailure(
      "AI mengenali objek ini, tetapi kategorinya belum terdaftar di aplikasi.",
      { title: "Kategori belum dikenali", error: true },
    );
  }

  /* Terima bila server bilang sukses ATAU keyakinan melewati ambang lokal.
     (OR supaya tetap benar walau backend/frontend belum sinkron versi.) */
  const accepted = options.manual
    ? true
    : result.status === "success" || result.confidence >= getMinConfidence();

  if (!accepted) {
    const suggestions = (result.top || [])
      .filter((item) => categories[item.label])
      .slice(0, 3);
    return showFailure(
      "Objeknya belum cukup jelas dikenali. Coba dekatkan kamera ke satu jenis sampah, atau pilih yang paling mendekati.",
      { suggestions },
    );
  }

  const record = {
    id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
    label: result.label,
    conf: result.confidence,
    tips: result.tips || "",
    t: Date.now(),
    img: "",
  };

  recordScan(record, scanState.previewUrl);
  setLastResult({ ...record, category });
  return navigate("result");
}
