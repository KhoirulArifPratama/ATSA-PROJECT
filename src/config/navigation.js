/**
 * Konfigurasi navigasi utama.
 * Tambah/ubah tab cukup di sini; shell & router membaca daftar ini.
 */
export const tabRoutes = Object.freeze(["home", "guide", "history", "profile"]);

export const navItems = Object.freeze([
  { route: "home", label: "Beranda", icon: "home" },
  { route: "guide", label: "Panduan", icon: "book" },
  { route: "source", label: "Pindai", icon: "camera", fab: true },
  { route: "history", label: "Riwayat", icon: "clock" },
  { route: "profile", label: "Pengaturan", icon: "settings" },
]);

export function isTabRoute(route) {
  return tabRoutes.includes(route);
}
