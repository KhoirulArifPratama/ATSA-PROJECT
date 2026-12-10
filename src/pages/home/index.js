import { $, escapeHtml } from "@/core/dom";
import { appInfo, homeContent } from "@/data/app.data";
import { categories, categoryOrder } from "@/data/categories.data";
import { dailyTips } from "@/data/tips.data";
import {
  getHistory,
  getStats,
} from "@/services/history.service";
import { displayName, haptic } from "@/services/preference.service";
import { dailyIndex } from "@/utils/date";
import { historyItem } from "@/ui/components";
import { icon } from "@/ui/icons";

function greetingForHour(hour) {
  if (hour < 11) return "Selamat pagi";
  if (hour < 15) return "Selamat siang";
  if (hour < 18) return "Selamat sore";
  return "Selamat malam";
}

function categoryTile(id) {
  const category = categories[id];
  return `
    <button class="cat-tile" data-cat="${id}" style="--c:${category.color};--tint:${category.tint}" aria-label="Panduan ${escapeHtml(category.name)}">
      <span class="cat-ic">${icon(category.icon)}</span>
      <b>${escapeHtml(category.name)}</b>
      <small>${escapeHtml(category.bin.name)}</small>
    </button>`;
}

/**
 * Layar Beranda: sapaan, ringkasan aktivitas, tips, dan kategori.
 */
const homePage = {
  id: "home",
  title: "Beranda",
  render() {
    const stats = getStats();
    const recent = getHistory().slice(0, 3);
    const tip = dailyTips[dailyIndex(dailyTips.length)];
    const greeting = greetingForHour(new Date().getHours());
    const statTiles = homeContent.stats
      .map(
        (item) => `
          <div class="stat">
            <span class="stat-ic">${icon(item.icon)}</span>
            <b${item.key ? ` id="stat-${item.key}"` : ""}>${item.key ? stats[item.key] : item.value}</b>
            <small>${escapeHtml(item.label)}</small>
          </div>`,
      )
      .join("");

    return `
      <section class="screen tab on" data-screen="home" aria-label="Beranda">
        <header class="top">
          <div class="brand">
            <span class="brand-mark">${icon("recycle")}</span>
            <span class="brand-text">
              <b>${escapeHtml(appInfo.name)}</b>
              <small>AI Trash Sorting</small>
            </span>
          </div>
          <button class="icon-btn" data-go="profile" aria-label="Buka pengaturan">${icon("settings")}</button>
        </header>

        <p class="greet" id="greet">${greeting}, ${escapeHtml(displayName())}</p>

        <section class="hero">
          <span class="hero-orbit" aria-hidden="true"></span>
          <span class="hero-orbit hero-orbit-2" aria-hidden="true"></span>
          <div class="hero-badge"><span class="pulse-dot"></span>${escapeHtml(homeContent.badge)}</div>
          <h1>${escapeHtml(homeContent.titleLead)}<br><em>${escapeHtml(homeContent.titleAccent)}</em></h1>
          <p>${escapeHtml(homeContent.description)}</p>
          <div class="hero-actions">
            <button class="btn btn-lime" data-pick="cam">${icon("camera")}${escapeHtml(homeContent.scanAction)}</button>
            <button class="btn btn-glass" data-go="source">${icon("image")}${escapeHtml(homeContent.galleryAction)}</button>
          </div>
          ${icon("recycle", "hero-art")}
        </section>

        <div class="stat-grid">
          ${statTiles}
        </div>
        <div class="tip-card">
          <span class="tip-icon">${icon("bulb")}</span>
          <div>
            <b>${escapeHtml(homeContent.tipTitle)}</b>
            <p id="daily-tip">${escapeHtml(tip)}</p>
          </div>
        </div>

        <div class="section-head">
          <h2>${escapeHtml(homeContent.categoriesTitle)}</h2>
          <button class="link" data-go="guide">${escapeHtml(homeContent.guideLink)}${icon("chevron-right")}</button>
        </div>
        <div class="cat-grid" id="cat-grid">
          ${categoryOrder.map(categoryTile).join("")}
        </div>

        <div id="recent-wrap" ${recent.length ? "" : "hidden"}>
          <div class="section-head">
            <h2>${escapeHtml(homeContent.recentTitle)}</h2>
            <button class="link" data-go="history">${escapeHtml(homeContent.historyLink)}${icon("chevron-right")}</button>
          </div>
          <ul class="list" id="recent-list">
            ${recent.map((record) => historyItem(record)).join("")}
          </ul>
        </div>
      </section>`;
  },
  mount(ctx) {
    haptic(12);

    /* Sapaan bisa berubah jika halaman dibuka lama; perbarui saat mount. */
    const greet = $("#greet", ctx.root);
    if (greet) {
      greet.textContent = `${greetingForHour(new Date().getHours())}, ${displayName()}`;
    }
  },
};

export default homePage;
