import { setNavigator } from "./navigation";

/**
 * Router SPA sederhana berbasis modul halaman.
 *
 * Setiap halaman minimal punya:
 *   { id, title, render(params), mount(ctx), unmount? }
 *
 * Router menangani: render ulang, cleanup listener, judul dokumen,
 * dan memberi tahu shell untuk memperbarui navigasi.
 */
export function createRouter({ root, pages, defaultRoute = "home", onChange }) {
  let currentId = null;
  let currentPage = null;
  let cleanups = [];
  let renderToken = 0;
  let started = false;

  function disposeCurrent() {
    const tasks = cleanups.splice(0);
    for (const task of tasks) {
      try {
        task();
      } catch (error) {
        console.error("[ATSA] cleanup gagal:", error);
      }
    }

    if (typeof currentPage?.unmount === "function") {
      try {
        currentPage.unmount();
      } catch (error) {
        console.error("[ATSA] unmount gagal:", error);
      }
    }
  }

  async function navigate(id, params = {}) {
    const page = pages[id];
    if (!page) {
      console.warn("[ATSA] Halaman tidak ditemukan:", id);
      return;
    }

    if (started && id === currentId && !params.force) return;

    started = true;
    disposeCurrent();

    const token = ++renderToken;
    currentId = id;
    currentPage = page;

    const markup = typeof page.render === "function" ? page.render(params) : "";
    if (token !== renderToken) return;

    root.innerHTML = markup;
    const screen = root.firstElementChild;
    if (screen) screen.scrollTop = 0;

    document.title = page.title ? `${page.title} — ATSA` : "ATSA";
    onChange?.(id, page, params);

    const ctx = {
      navigate,
      params,
      root: screen,
      page,
      onCleanup(task) {
        if (typeof task === "function") cleanups.push(task);
      },
      isCurrent() {
        return token === renderToken;
      },
    };

    if (typeof page.mount === "function") {
      await page.mount(ctx);
    }
  }

  setNavigator(navigate);

  return {
    navigate,
    start(route = defaultRoute, params = {}) {
      return navigate(route, params);
    },
    dispose: disposeCurrent,
    get currentId() {
      return currentId;
    },
    get currentPage() {
      return currentPage;
    },
  };
}
