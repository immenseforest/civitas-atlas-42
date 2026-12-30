export const $ = (s) => document.querySelector(s);
export const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (m) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        m
      ],
  );
export const icon = (name) =>
  `<i data-lucide="${name}" aria-hidden="true"></i>`;
export const btn = (act, label, ico = "", cls = "btnx", data = "") =>
  `<button class="${cls}" data-action="${act}" data-value="${esc(data)}">${ico ? icon(ico) : ""}${esc(label)}</button>`;
export const ib = (act, label, ico, val = "", sel = false) =>
  `<button aria-label="${esc(label)}" data-action="${act}" data-value="${esc(val)}" class="icon${sel ? " active" : ""}">${icon(ico)}</button>`;
export const link = (url, text) =>
  /^https:\/\//.test(url)
    ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(text)} ↗</a>`
    : "";
export const dot = (c) => `<span class="dot" style="--color:${c}"></span>`;
export const title = (h, sub = "", tools = "") =>
  `<div class="heading"><div><h1>${esc(h)}</h1>${sub ? `<p>${esc(sub)}</p>` : ""}</div><div class="tools">${tools}</div></div>`;
export function table(headers, rows) {
  return `<div class="tablewrap" tabindex="0" role="region" aria-label="Analysis values"><table><thead><tr>${headers.map((t) => `<th scope="col">${esc(t)}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((cell) => `<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}
