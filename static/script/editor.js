// Script Lab - CodeMirror 5 (bundled offline) loader and a small editor factory.
import { S } from "./ctx.js";
import { tabComplete, listNames, quoteKeys } from "/static/complete.js";

let loading = null;
export function loadCM() {
  if (window.CodeMirror) return Promise.resolve();
  if (loading) return loading;
  loading = new Promise((res, rej) => {
    if (!document.getElementById("cm-css")) {
      const l = document.createElement("link");
      l.id = "cm-css"; l.rel = "stylesheet"; l.href = "/static/vendor/codemirror/cm.css";
      document.head.appendChild(l);
    }
    const s = document.createElement("script");
    s.src = "/static/vendor/codemirror/cm.js";
    s.onload = res;
    s.onerror = () => rej(new Error("Couldn't load the code editor."));
    document.head.appendChild(s);
  });
  return loading;
}

function smartBackspace(cm) {
  if (cm.somethingSelected()) return window.CodeMirror.Pass;
  const c = cm.getCursor(), before = cm.getLine(c.line).slice(0, c.ch), size = cm.getOption("indentUnit");
  if (before.length && /^ +$/.test(before)) {
    const n = before.length % size || size;
    cm.replaceRange("", { line: c.line, ch: c.ch - n }, c, "+delete");
    return;
  }
  return window.CodeMirror.Pass;
}

// make an editor inside el. opts: value, mode, readOnly, onRun, onSubmit, onChange, height
export async function makeEditor(el, opts = {}) {
  await loadCM();
  const size = S.prefs.tab || 4;
  const keys = {
    Tab: (cm) => tabComplete(cm, (c) => c.somethingSelected() ? c.indentSelection("add") : c.replaceSelection(" ".repeat(size), "end", "+input")),
    "Ctrl-Space": (cm) => listNames(cm),
    "Shift-Tab": (cm) => cm.indentSelection("subtract"),
    Backspace: smartBackspace,
    "Ctrl-/": "toggleComment",
    "Ctrl-S": () => opts.onSave && opts.onSave(),
  };
  if (opts.onRun) keys["Ctrl-Enter"] = () => opts.onRun();
  if (opts.onSubmit) keys["Shift-Ctrl-Enter"] = () => opts.onSubmit();
  const cm = window.CodeMirror(el, {
    value: opts.value || "", mode: opts.mode || "python", theme: "lab", lineNumbers: true, indentUnit: size, tabSize: size,
    indentWithTabs: false, matchBrackets: true, autoCloseBrackets: true, electricChars: false, styleActiveLine: true, keyMap: "sublime", extraKeys: keys,
    readOnly: !!opts.readOnly, lineWrapping: !!opts.wrap, viewportMargin: Infinity, dragDrop: false,
  });
  cm.getWrapperElement().style.fontSize = (S.prefs.font || 14) + "px";
  cm.addKeyMap(quoteKeys);                                 // quotes: checked before the editor's own bracket-closing rules
  if (opts.height) cm.setSize(null, opts.height);
  if (opts.onChange) cm.on("change", () => opts.onChange(cm.getValue()));
  setTimeout(() => cm.refresh(), 0);
  return cm;
}
