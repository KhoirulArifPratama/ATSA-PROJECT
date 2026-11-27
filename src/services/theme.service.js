import { storage } from "@/core/storage";

const THEME_KEY = "theme";
const media = window.matchMedia("(prefers-color-scheme: dark)");

export function getStoredTheme() {
  const value = storage.get(THEME_KEY, null);
  return value === "dark" || value === "light" ? value : null;
}

export function resolveTheme() {
  return getStoredTheme() ?? (media.matches ? "dark" : "light");
}

export function applyTheme(theme) {
  const value = theme === "dark" ? "dark" : "light";
  document.documentElement.dataset.theme = value;

  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.content = value === "dark" ? "#07120c" : "#0b3d2a";

  return value;
}

export function setTheme(theme) {
  storage.set(THEME_KEY, theme);
  return applyTheme(theme);
}

export function toggleTheme() {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  return setTheme(next);
}

export function isDarkTheme() {
  return document.documentElement.dataset.theme === "dark";
}

export function initTheme() {
  const theme = applyTheme(resolveTheme());
  media.addEventListener("change", (event) => {
    if (!getStoredTheme()) applyTheme(event.matches ? "dark" : "light");
  });
  return theme;
}
