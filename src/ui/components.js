import { escapeHtml } from "@/core/dom";
import { categories } from "@/data/categories.data";
import { formatDateTime } from "@/utils/date";
import { icon } from "./icons";

/** Header dengan tombol kembali untuk layar alur. */
export function topBar({ title, back = "home", right = null, absolute = false } = {}) {
  return `
    <header class="bar${absolute ? " bar-absolute" : ""}">
      <button class="back" data-go="${back}" aria-label="Kembali">${icon("chevron-left")}</button>
      <h1>${escapeHtml(title)}</h1>
      ${right ?? '<span class="bar-spacer"></span>'}
    </header>`;
}

/** Header besar untuk tab (Panduan, Riwayat, Pengaturan). */
export function pageHead({ eyebrow, title, iconName }) {
  return `
    <header class="page-head">
      <div>
        <p class="eyebrow">${escapeHtml(eyebrow)}</p>
        <h1>${escapeHtml(title)}</h1>
      </div>
      <span class="head-emblem">${icon(iconName)}</span>
    </header>`;
}

/** Keadaan kosong dengan ikon, judul, deskripsi, dan aksi opsional. */
export function emptyState({ iconName, title, text, action = "" }) {
  return `
    <div class="empty">
      <span class="empty-art">${icon(iconName)}</span>
      <h3>${escapeHtml(title)}</h3>
      <p>${escapeHtml(text)}</p>
      ${action}
    </div>`;
}

/** Satu baris riwayat pindaian (dipakai Beranda & Riwayat). */
export function historyItem(record) {
  const category = categories[record.label];
  if (!category) return "";

  const thumb = record.img
    ? `<img src="${record.img}" alt="" loading="lazy">`
    : icon(category.icon);

  return `
    <li>
      <button class="item" data-history="${escapeHtml(record.id)}" style="--c:${category.color};--tint:${category.tint}">
        <span class="item-thumb">${thumb}</span>
        <span class="item-body">
          <b>${escapeHtml(category.name)}</b>
          <small>${escapeHtml(formatDateTime(record.t))}</small>
        </span>
        <span class="item-pct">${Math.round(record.conf * 100)}%</span>
        <span class="item-go">${icon("chevron-right")}</span>
      </button>
    </li>`;
}
