/**
 * Kumpulan ikon SVG (sprite) + helper markup.
 * Semua ikon memakai stroke currentColor agar otomatis ikut tema.
 */
export const iconSprite = `
<svg class="sprite" aria-hidden="true" focusable="false">
  <symbol id="i-recycle" viewBox="0 0 24 24">
    <path d="M7 19H4.815a1.83 1.83 0 0 1-1.57-.881 1.785 1.785 0 0 1-.004-1.784L7.196 9.5"/>
    <path d="M11 19h8.203a1.83 1.83 0 0 0 1.556-.89 1.784 1.784 0 0 0 0-1.775l-1.226-2.12"/>
    <path d="m14 16-3 3 3 3"/>
    <path d="M8.293 13.596 7.196 9.5 3.1 10.598"/>
    <path d="m9.344 5.811 1.093-1.892A1.83 1.83 0 0 1 11.985 3a1.784 1.784 0 0 1 1.546.888l3.943 6.843"/>
    <path d="m13.378 9.633 4.096 1.098 1.097-4.096"/>
  </symbol>
  <symbol id="i-camera" viewBox="0 0 24 24"><path d="M4.6 8.2h3.1l1.7-2.5h5.2l1.7 2.5h3.1a1.4 1.4 0 0 1 1.4 1.4v8.1a1.4 1.4 0 0 1-1.4 1.4H4.6a1.4 1.4 0 0 1-1.4-1.4v-8.1a1.4 1.4 0 0 1 1.4-1.4z"/><circle cx="12" cy="13.2" r="3.4"/></symbol>
  <symbol id="i-image" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="4"/><circle cx="8.6" cy="8.6" r="1.6"/><path d="m3.8 17.6 5.1-5.1 3.6 3.6 2.8-2.8 4.9 4.9"/></symbol>
  <symbol id="i-home" viewBox="0 0 24 24"><path d="m3.2 11.2 8.8-7.6 8.8 7.6"/><path d="M5.4 9.8V20a1 1 0 0 0 1 1h11.2a1 1 0 0 0 1-1V9.8"/><path d="M9.6 21v-5.4h4.8V21"/></symbol>
  <symbol id="i-book" viewBox="0 0 24 24"><path d="M4 4.8A2.8 2.8 0 0 1 6.8 2H20v16.6H6.8A2.8 2.8 0 0 0 4 21.4z"/><path d="M4 21.4V4.8M8.2 7h7.6M8.2 11h5.4"/></symbol>
  <symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 6.8V12l3.4 2.2"/></symbol>
  <symbol id="i-user" viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4.4 21a7.6 7.6 0 0 1 15.2 0"/></symbol>
  <symbol id="i-search" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20.2 20.2-4.3-4.3"/></symbol>
  <symbol id="i-bulb" viewBox="0 0 24 24"><path d="M9.4 18h5.2M10.2 21h3.6"/><path d="M12 3a6 6 0 0 0-3.7 10.7c.6.5 1 1.3 1 2.1V16h5.4v-.2c0-.8.4-1.6 1-2.1A6 6 0 0 0 12 3z"/></symbol>
  <symbol id="i-chevron-left" viewBox="0 0 24 24"><path d="m14.5 5-7 7 7 7"/></symbol>
  <symbol id="i-chevron-right" viewBox="0 0 24 24"><path d="m9.5 5 7 7-7 7"/></symbol>
  <symbol id="i-arrow-right" viewBox="0 0 24 24"><path d="M4 12h15M13 5.5 19.5 12 13 18.5"/></symbol>
  <symbol id="i-share" viewBox="0 0 24 24"><path d="M12 15.5V3.5M8 7.5l4-4 4 4"/><path d="M5 13v6a1.6 1.6 0 0 0 1.6 1.6h10.8A1.6 1.6 0 0 0 19 19v-6"/></symbol>
  <symbol id="i-check" viewBox="0 0 24 24"><path d="m4.8 12.4 4.8 4.8L19.2 7.6"/></symbol>
  <symbol id="i-close" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></symbol>
  <symbol id="i-trash" viewBox="0 0 24 24"><path d="M4 7h16M9.5 3.5h5M6.5 7l.8 13a1.5 1.5 0 0 0 1.5 1.4h6.4a1.5 1.5 0 0 0 1.5-1.4L17.5 7"/><path d="M10 11v6.5M14 11v6.5"/></symbol>
  <symbol id="i-flash" viewBox="0 0 24 24"><path d="M13 2.5 5.5 13H11l-1 8.5 8-11H12.5z"/></symbol>
  <symbol id="i-flip" viewBox="0 0 24 24"><path d="M4 9a8 8 0 0 1 13.8-3.4L20 8"/><path d="M20 4v4h-4"/><path d="M20 15a8 8 0 0 1-13.8 3.4L4 16"/><path d="M4 20v-4h4"/><circle cx="12" cy="12" r="2.6"/></symbol>
  <symbol id="i-spark" viewBox="0 0 24 24"><path d="M12 2.8l2.2 5.4 5.4 2.2-5.4 2.2L12 18l-2.2-5.4L4.4 10.4l5.4-2.2z"/><path d="M18.6 16.2l.9 2.1 2.1.9-2.1.9-.9 2.1-.9-2.1-2.1-.9 2.1-.9z"/></symbol>
  <symbol id="i-bottle" viewBox="0 0 24 24"><path d="M10 2.8h4v3l1.8 3.4a3 3 0 0 1 .4 1.5v8.5a2 2 0 0 1-2 2H9.8a2 2 0 0 1-2-2v-8.5a3 3 0 0 1 .4-1.5L10 5.8z"/><path d="M8 12.4h8M8 16.4h8"/></symbol>
  <symbol id="i-paper" viewBox="0 0 24 24"><path d="M6 2.8h7.6L19 8.2v13H6z"/><path d="M13.4 2.8v5.6H19"/><path d="M9 12.4h6M9 16.2h6"/></symbol>
  <symbol id="i-glass" viewBox="0 0 24 24"><path d="M7.4 2.8h9.2l-1.1 7.3a3.5 3.5 0 0 1-7 0z"/><path d="M12 13.6V21M8.6 21h6.8"/></symbol>
  <symbol id="i-can" viewBox="0 0 24 24"><rect x="6.8" y="6.4" width="10.4" height="14.8" rx="2.2"/><path d="M6.8 10.4h10.4M6.8 17.2h10.4M9.4 3.4h5.2"/></symbol>
  <symbol id="i-leaf" viewBox="0 0 24 24"><path d="M20.4 3.6C20.4 13 15.2 17.6 8.6 17.6H3.6C3.6 9 8.8 3.6 16.4 3.6z"/><path d="M3.4 21c2.2-6 6.4-9.2 11.6-11.4"/></symbol>
  <symbol id="i-hazard" viewBox="0 0 24 24"><path d="M12 3 2.6 20h18.8z"/><path d="M12 9.2v4.6"/><circle cx="12" cy="17" r=".9" fill="currentColor" stroke="none"/></symbol>
  <symbol id="i-shield" viewBox="0 0 24 24"><path d="M12 2.8 20 6v6.2c0 4.6-3.2 7.6-8 9-4.8-1.4-8-4.4-8-9V6z"/><path d="m8.6 12 2.4 2.4 4.4-4.6"/></symbol>
  <symbol id="i-refresh" viewBox="0 0 24 24"><path d="M20 11a8 8 0 1 0-2.4 6.6"/><path d="M20 4.5V11h-6.4"/></symbol>
  <symbol id="i-settings" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3.2"/><path d="M19.4 14.6a1.6 1.6 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.6 1.6 0 0 0-1.8-.3 1.6 1.6 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.2a1.6 1.6 0 0 0-1-1.5 1.6 1.6 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.6 1.6 0 0 0 .3-1.8 1.6 1.6 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.2a1.6 1.6 0 0 0 1.5-1 1.6 1.6 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.6 1.6 0 0 0 1.8.3H9a1.6 1.6 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.2a1.6 1.6 0 0 0 1 1.5 1.6 1.6 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.6 1.6 0 0 0-.3 1.8V9a1.6 1.6 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.2a1.6 1.6 0 0 0-1.4 1z"/></symbol>
</svg>`;

/** Buat markup ikon: icon("camera", "chev") -> <svg class="ic chev">…</svg>. */
export function icon(name, className = "") {
  const id = String(name).replace(/^i-/, "");
  const extra = className ? ` ${className}` : "";
  return `<svg class="ic${extra}" aria-hidden="true"><use href="#i-${id}"/></svg>`;
}

/** Ganti ikon pada elemen <svg><use/></svg> yang sudah ada. */
export function setIcon(element, name) {
  const use = element?.querySelector("use");
  if (use) use.setAttribute("href", `#i-${String(name).replace(/^i-/, "")}`);
}
