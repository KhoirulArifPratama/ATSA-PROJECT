/**
 * Metadata aplikasi.
 * Ubah nama/versi di sini, bukan di dalam komponen.
 */
export const appInfo = Object.freeze({
  name: "ATSA",
  subtitle: "AI Trash Sorting Assistant",
  tagline: "Foto sampahnya, biar AI yang pilah.",
  version: "1.0.0",
  year: "2026",
  credit: "",
});

/** Teks panel promosi di sisi kiri (hanya tampil di layar besar). */
export const pitchContent = Object.freeze({
  title: Object.freeze(["Satu foto,", "tahu harus", "dibuang ke mana."]),
  description:
    "Bantu pemilahan sampah di rumah jadi lebih cepat dan tepat dengan computer vision. " +
    "Kenali jenisnya, lihat cara mengelolanya, lalu ambil langkah kecil untuk bumi.",
  features: Object.freeze([
    { icon: "camera", text: "Pindai lewat kamera atau galeri" },
    { icon: "spark", text: "Hasil kategori + tingkat keyakinan AI" },
    { icon: "leaf", text: "Tips pemilahan sesuai jenis sampah" },
  ]),
  badge: "Frontend siap dihubungkan ke API",
});

/** Teks tetap pada layar Beranda. */
export const homeContent = Object.freeze({
  badge: "Computer Vision · Real-time",
  titleLead: "Foto sampahnya,",
  titleAccent: "biar AI yang pilah.",
  description: "Kenali jenis sampah dan cara membuangnya hanya dari satu foto.",
  stats: Object.freeze([
    { key: "scans", label: "Pindaian" },
    { key: "streak", label: "Hari beruntun" },
    { key: "points", label: "Poin eko" },
  ]),
  levelLabel: "Level kamu",
  tipTitle: "Tips hari ini",
  categoriesTitle: "Jenis sampah",
  guideLink: "Panduan",
  recentTitle: "Pindaian terakhir",
  historyLink: "Lihat semua",
  scanAction: "Ambil Foto",
  galleryAction: "Galeri",
});
