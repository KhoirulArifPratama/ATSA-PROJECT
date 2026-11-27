/**
 * Master data kategori sampah.
 * Semua konten yang tadinya tersebar di UI dipusatkan di sini.
 *
 * Bentuk tiap kategori:
 *  - name      : nama tampilan
 *  - icon      : nama ikon pada src/ui/icons.js (tanpa prefix "i-")
 *  - color     : warna aksen kategori
 *  - tint      : warna latar lembut
 *  - bin       : tujuan tempat sampah { name, type, color }
 *  - examples  : contoh benda
 *  - how       : langkah memilah
 *  - fact      : fakta singkat
 *  - avoid     : hal yang harus dihindari
 */
export const categories = Object.freeze({
  organik: {
    name: "Organik",
    icon: "leaf",
    color: "#2f9e5f",
    tint: "#e6f6ec",
    bin: { name: "Hijau", type: "Organik", color: "#2f9e5f" },
    examples: "Sisa nasi, kulit buah, sayur layu, daun kering, ampas kopi.",
    how: [
      "Pisahkan dari plastik, kaca, dan logam.",
      "Tiriskan sisa cairan supaya tidak cepat berbau.",
      "Olah menjadi kompos atau serahkan ke bank sampah organik.",
    ],
    fact: "Sekitar 60% sampah rumah tangga di Indonesia adalah sampah organik.",
    avoid: "Jangan campur dengan plastik atau kemasan berminyak.",
  },
  plastik: {
    name: "Plastik",
    icon: "bottle",
    color: "#2f7de1",
    tint: "#e8f1ff",
    bin: { name: "Kuning", type: "Anorganik", color: "#e0ab2c" },
    examples: "Botol air, gelas plastik, kantong kresek, sedotan, kemasan sachet.",
    how: [
      "Kosongkan dan bilas sisa isinya.",
      "Lepas tutup serta label, lalu kumpulkan terpisah.",
      "Pipihkan botol agar hemat ruang.",
      "Setor ke bank sampah atau tempat daur ulang.",
    ],
    fact: "Satu botol plastik butuh lebih dari 400 tahun untuk terurai di alam.",
    avoid: "Jangan membakar plastik, asapnya berbahaya bagi kesehatan.",
  },
  kertas: {
    name: "Kertas",
    icon: "paper",
    color: "#d99a12",
    tint: "#fdf4de",
    bin: { name: "Biru", type: "Kertas", color: "#2f7de1" },
    examples: "Koran, kardus, buku bekas, kertas HVS, brosur.",
    how: [
      "Pastikan kertas dalam kondisi kering dan bersih.",
      "Lepas staples, selotip, dan plastik pembungkus.",
      "Lipat atau gulung agar rapi dan hemat tempat.",
      "Setor ke bank sampah atau pengepul kertas.",
    ],
    fact: "Mendaur ulang 1 ton kertas bisa menyelamatkan sekitar 17 pohon.",
    avoid: "Tisu bekas dan kertas berminyak tidak bisa didaur ulang.",
  },
  kaca: {
    name: "Kaca",
    icon: "glass",
    color: "#14a3a3",
    tint: "#e2f6f6",
    bin: { name: "Kuning", type: "Anorganik", color: "#e0ab2c" },
    examples: "Botol sirup, toples selai, gelas bekas, botol kecap.",
    how: [
      "Bilas botol atau toples bekas isinya.",
      "Lepas tutup logam atau plastiknya.",
      "Bungkus pecahan kaca dengan kertas tebal sebelum dibuang.",
      "Setor ke pengepul atau bank sampah.",
    ],
    fact: "Kaca dapat didaur ulang tanpa batas tanpa menurunkan kualitasnya.",
    avoid: "Jangan menaruh pecahan kaca terbuka di dalam kantong plastik.",
  },
  logam: {
    name: "Logam",
    icon: "can",
    color: "#7b8794",
    tint: "#eef1f4",
    bin: { name: "Kuning", type: "Anorganik", color: "#e0ab2c" },
    examples: "Kaleng minuman, kaleng makanan, tutup botol, foil.",
    how: [
      "Bilas sisa makanan atau minuman hingga bersih.",
      "Pipihkan kaleng agar hemat ruang.",
      "Pisahkan dari sampah lain.",
      "Jual ke pengepul atau bank sampah.",
    ],
    fact: "Daur ulang aluminium menghemat hingga 95% energi dibanding membuat baru.",
    avoid: "Hindari menyimpan kaleng berkarat di tempat lembap.",
  },
  b3: {
    name: "B3 / Berbahaya",
    icon: "hazard",
    color: "#e2483d",
    tint: "#fde9e7",
    bin: { name: "Merah", type: "B3", color: "#e2483d" },
    examples: "Baterai bekas, lampu neon, obat kadaluarsa, cat, aerosol.",
    how: [
      "Jangan buang ke tempat sampah biasa atau saluran air.",
      "Simpan dalam wadah tertutup agar tidak bocor.",
      "Kumpulkan terpisah dari sampah lain.",
      "Serahkan ke drop box B3 atau fasilitas pengelolaan limbah.",
    ],
    fact: "Satu baterai bekas dapat mencemari air dan tanah di sekitarnya.",
    avoid: "Jangan membakar atau menghancurkan limbah B3.",
  },
});

export const categoryOrder = Object.freeze([
  "organik",
  "plastik",
  "kertas",
  "kaca",
  "logam",
  "b3",
]);

export const categoryIds = categoryOrder;

export function getCategory(id) {
  return categories[id] ?? null;
}
