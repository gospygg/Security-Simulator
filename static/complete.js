// Tab completion for the code editors: names that are already in your code (variables, functions, imports,
// $variables in PowerShell) - never keywords or answers. Shared by every section's editor.
// Tab after part of a name: one match is filled in; several fill in what they share, and a second Tab lists them.
// Anywhere else Tab indents as before. Ctrl+Space always lists the matches.

const SKIP = /^(comment|string|string-2|number|keyword|meta|operator|atom|bracket|tag|attribute|header|qualifier)$/;

function prefixAt(cm) {
  const c = cm.getCursor(), text = cm.getLine(c.line).slice(0, c.ch);
  const m = /[$A-Za-z_][\w]*$|\$$/.exec(text);
  if (!m) return null;
  return { word: m[0], from: { line: c.line, ch: c.ch - m[0].length }, to: c };
}

// every name in the editor (plus any extra code shown around it, like the Academy's gray box), except the one being typed
function names(cm, skipLine, skipCh) {
  const seen = new Set();
  const add = (s) => { if (s && /^[$A-Za-z_][\w]*$/.test(s) && s.length > 1) seen.add(s); };
  for (let i = 0, n = cm.lineCount(); i < n; i++) {
    for (const t of cm.getLineTokens(i, true)) {
      if (i === skipLine && t.end === skipCh) continue;        // the half-typed word itself
      const type = (t.type || "").split(" ")[0];
      if (SKIP.test(type)) continue;
      for (const w of t.string.match(/[$A-Za-z_][\w]*/g) || []) add(w);
    }
  }
  for (const w of (cm.ssExtraNames || "").match(/[$A-Za-z_][\w]*/g) || []) add(w);
  return [...seen];
}

function matches(cm, p) {
  const low = p.word.toLowerCase();
  const all = names(cm, p.to.line, p.to.ch).filter((w) => w !== p.word);
  const exact = all.filter((w) => w.startsWith(p.word));
  const loose = cm.getMode().name === "powershell" ? all.filter((w) => !w.startsWith(p.word) && w.toLowerCase().startsWith(low)) : [];
  return [...exact, ...loose].sort((a, b) => a.length - b.length || a.localeCompare(b));
}

function shared(list) {
  let s = list[0];
  for (const w of list) while (!w.startsWith(s)) s = s.slice(0, -1);
  return s;
}

function popup(cm, p, list) {
  if (!cm.showHint) return false;
  cm.showHint({ hint: () => ({ list, from: p.from, to: p.to }), completeSingle: false, alignWithWord: true });
  return true;
}

// Tab: complete if you're at the end of part of a name that has matches, otherwise run `fallback` (indent)
export function tabComplete(cm, fallback) {
  if (cm.somethingSelected() || cm.state.completionActive) return fallback(cm);
  const p = prefixAt(cm);
  if (!p) return fallback(cm);
  const after = cm.getLine(p.to.line).charAt(p.to.ch);
  if (/\w/.test(after)) return fallback(cm);                 // in the middle of a word
  const list = matches(cm, p);
  if (!list.length) return fallback(cm);
  if (list.length === 1) { cm.replaceRange(list[0], p.from, p.to, "+complete"); return; }
  const common = shared(list);
  if (common.length > p.word.length) { cm.replaceRange(common, p.from, p.to, "+complete"); return; }
  popup(cm, p, list);
}

// Ctrl+Space: list every match (or every name, if nothing is typed yet)
export function listNames(cm) {
  const c = cm.getCursor();
  const p = prefixAt(cm) || { word: "", from: c, to: c };
  const list = p.word ? matches(cm, p) : names(cm, -1, -1).sort();
  if (list.length) popup(cm, p, list);
}
