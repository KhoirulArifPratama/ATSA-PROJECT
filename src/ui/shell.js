import { appInfo, pitchContent } from "@/data/app.data";
import { isTabRoute, navItems } from "@/config/navigation";
import { icon, iconSprite } from "./icons";

/**
 * Kerangka aplikasi: panel promosi (desktop), ponsel, navigasi, toast.
 * Router hanya mengisi #screen-root dengan satu layar.
 */
export function renderShell(mount) {
  mount.innerHTML = `
    ${iconSprite}
    <div class="stage">
      <aside class="pitch" aria-hidden="true">
        <div class="pitch-brand">
          <span class="brand-mark brand-mark-lg">${icon("recycle")}</span>
          <div><b>${appInfo.name}</b><small>${appInfo.subtitle}</small></div>
        </div>
        <h2 class="pitch-title">${pitchContent.title
          .map((line, index) =>
            index === 1 ? `<span>${line}</span>` : line,
          )
          .join("<br>")}</h2>
        <p class="pitch-desc">${pitchContent.description}</p>
        <ul class="pitch-list">
          ${pitchContent.features
            .map(
              (feature) =>
                `<li><span class="pi">${icon(feature.icon)}</span>${feature.text}</li>`,
            )
            .join("")}
        </ul>
        <div class="pitch-foot">
          <span class="pitch-badge">${icon("shield")}${pitchContent.badge}</span>
          <small>${appInfo.credit ? `${appInfo.credit} · ` : ""}${appInfo.year}</small>
        </div>
      </aside>

      <main class="app">
        <div class="app-inner" id="screen-root"></div>
        ${renderNav()}
        <div class="toast-wrap" id="toast-wrap" aria-live="polite"></div>
      </main>
    </div>
  `;

  return {
    screenRoot: mount.querySelector("#screen-root"),
    nav: mount.querySelector("#nav"),
  };
}

function renderNav() {
  const items = navItems
    .map((item) =>
      item.fab
        ? `<button class="fab" data-go="${item.route}" aria-label="${item.label}">${icon(item.icon)}</button>`
        : `<button data-go="${item.route}" data-tab="${item.route}">${icon(item.icon)}<span>${item.label}</span></button>`,
    )
    .join("");

  return `<nav class="nav" id="nav" aria-label="Navigasi utama">${items}</nav>`;
}

/** Perbarui tab aktif dan sembunyikan navigasi di layar alur. */
export function syncShell(route) {
  const nav = document.querySelector("#nav");
  if (!nav) return;

  const isTab = isTabRoute(route);
  nav.hidden = !isTab;
  nav.querySelectorAll("[data-tab]").forEach((button) => {
    button.classList.toggle("on", button.dataset.tab === route);
  });
}
