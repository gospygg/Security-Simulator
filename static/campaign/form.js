// Campaign - renders a beat's form fields (reports, tickets, questions) from the schema the server sends (see modes/campaign/util.py).
import { $$, esc } from "/static/core.js";

const optv = (o) => (typeof o === "string" ? o : o.id);
const optt = (o) => (typeof o === "string" ? o : o.text);

export function formHtml(fields, values) {
  return fields.map((f) => {
    const v = values[f.id];
    if (f.type === "head") return `<div class="cf-head">${esc(f.label)}</div>`;
    if (f.type === "text") return `<label class="cf"><span>${esc(f.label)}</span><input data-fid="${f.id}" class="${f.mono ? "mono" : ""}" spellcheck="false" autocomplete="off" placeholder="${esc(f.placeholder || "")}" value="${esc(v || "")}"></label>`;
    if (f.type === "textarea") return `<label class="cf"><span>${esc(f.label)}</span><textarea data-fid="${f.id}" rows="${f.rows || 5}" placeholder="${esc(f.placeholder || "")}">${esc(v || "")}</textarea></label>`;
    if (f.type === "select") return `<label class="cf"><span>${esc(f.label)}</span><select data-fid="${f.id}"><option value="">- choose -</option>${f.options.map((o) =>
      `<option value="${esc(optv(o))}" ${v === optv(o) ? "selected" : ""}>${esc(optt(o))}</option>`).join("")}</select></label>`;
    if (f.type === "radio") return `<div class="cf"><span class="cf-q">${esc(f.label)}</span>${f.options.map((o, i) =>
      `<label class="ck cf-radio"><input type="radio" name="r-${f.id}" data-fid="${f.id}" value="${esc(optv(o))}" ${v === optv(o) ? "checked" : ""}><span><b>${"ABCDEFGH"[i]}.</b> ${esc(optt(o))}</span></label>`).join("")}</div>`;
    if (f.type === "checks") {
      const set = new Set(v || []);
      return `<div class="cf"><span>${esc(f.label)}</span><div class="cf-checks c${f.cols || 1}">${f.options.map((o) =>
        `<label class="ck"><input type="checkbox" data-cid="${f.id}" value="${esc(optv(o))}" ${set.has(optv(o)) ? "checked" : ""}> <span>${esc(optt(o))}</span></label>`).join("")}</div></div>`;
    }
    return "";
  }).join("");
}

// values is updated in place; onChange() is called after every edit
export function wireForm(el, values, onChange) {
  $$("[data-fid]", el).forEach((i) => {
    const h = () => { if (i.type === "radio" && !i.checked) return; values[i.dataset.fid] = i.value; onChange(); };
    i.oninput = h; i.onchange = h;
  });
  $$("[data-cid]", el).forEach((c) => c.onchange = () => {
    const k = c.dataset.cid;
    values[k] = $$(`[data-cid="${k}"]`, el).filter((x) => x.checked).map((x) => x.value);
    onChange();
  });
}

export function blanks(fields, values) {
  return fields.filter((f) => f.type !== "head" && f.type !== "checks" && !values[f.id]).length;
}
