import { escapeHtml } from "@/core/dom";
import { icon } from "./icons";

/**
 * Notifikasi ringkas di bawah layar.
 * @param {string} message
 * @param {"ok"|"error"} type
 */
export function toast(message, type = "ok") {
  const wrap = document.querySelector("#toast-wrap");
  if (!wrap) return;

  const node = document.createElement("div");
  node.className = `toast${type === "error" ? " error" : ""}`;
  node.innerHTML = `${icon(type === "error" ? "close" : "check")}<span>${escapeHtml(message)}</span>`;
  wrap.appendChild(node);

  window.setTimeout(() => {
    node.classList.add("out");
    window.setTimeout(() => node.remove(), 260);
  }, 3000);
}
