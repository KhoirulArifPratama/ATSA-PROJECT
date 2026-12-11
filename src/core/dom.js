/** Helper DOM kecil agar halaman tidak menulis query berulang. */
export const $ = (selector, root = document) => root.querySelector(selector);
export const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

const ESCAPE_MAP = {
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;",
};

export function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ESCAPE_MAP[char]);
}

/** Ganti ikon di dalam elemen <svg><use/></svg>. */
export function setIcon(element, iconName) {
  const use = element?.querySelector("use");
  if (use) use.setAttribute("href", `#i-${iconName}`);
}

/** Event delegation: satu listener untuk banyak elemen. */
export function delegate(root, eventName, selector, handler) {
  const listener = (event) => {
    const target = event.target.closest(selector);
    if (!target || !root.contains(target)) return;
    handler(event, target);
  };
  root.addEventListener(eventName, listener);
  return () => root.removeEventListener(eventName, listener);
}

export function prefersReducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/* ---------- Getaran lintas platform (Android + iPhone) ---------- */
let iosHapticLabel = null;

function isIOS() {
  if (typeof navigator === "undefined") return false;
  const ua = navigator.userAgent || "";
  const classic = /iPad|iPhone|iPod/.test(ua);
  // iPadOS 13+ melaporkan diri sebagai MacIntel + layar sentuh.
  const ipadOs = navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1;
  return classic || ipadOs;
}

function ensureIosHaptic() {
  if (iosHapticLabel || typeof document === "undefined" || !document.body) {
    return iosHapticLabel;
  }
  /* iOS Safari tidak punya Vibration API. Men-toggle sebuah
     <input type="checkbox" switch> lewat <label> memicu haptic tick. */
  const input = document.createElement("input");
  input.type = "checkbox";
  input.id = "atsa-haptic-input";
  input.setAttribute("switch", "");
  input.setAttribute("aria-hidden", "true");
  input.tabIndex = -1;
  input.style.cssText =
    "position:fixed;top:0;left:0;width:1px;height:1px;opacity:0;pointer-events:none;z-index:-1;";

  const label = document.createElement("label");
  label.htmlFor = "atsa-haptic-input";
  label.setAttribute("aria-hidden", "true");
  label.style.cssText = "position:fixed;top:0;left:0;width:1px;height:1px;opacity:0;pointer-events:none;z-index:-1;";
  label.textContent = "haptic";

  document.body.append(input, label);
  iosHapticLabel = label;
  return label;
}

export function vibrate(pattern = 12) {
  /* 1) Android & browser yang mendukung Vibration API. */
  if (typeof navigator !== "undefined" && typeof navigator.vibrate === "function") {
    try {
      if (navigator.vibrate(pattern)) return;
    } catch {
      /* lanjut ke fallback */
    }
  }
  /* 2) Fallback iOS (Safari/WebView tidak mendukung navigator.vibrate). */
  if (isIOS()) {
    try {
      ensureIosHaptic()?.click();
    } catch {
      /* ignore */
    }
  }
}
