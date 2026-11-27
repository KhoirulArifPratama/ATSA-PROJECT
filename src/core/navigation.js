/**
 * Jembatan navigasi agar service/halaman bisa berpindah layar
 * tanpa saling mengimpor router (menghindari circular dependency).
 */
let navigatorFn = null;

export function setNavigator(fn) {
  navigatorFn = fn;
}

export function navigate(route, params = {}) {
  if (typeof navigatorFn !== "function") {
    console.warn("[ATSA] Navigator belum siap:", route);
    return Promise.resolve();
  }
  return navigatorFn(route, params);
}
