// Vuln Management - shared state for this mode's UI modules (never used by other modes).
import { modeApi, esc } from "/static/core.js";

export const vm = modeApi("vuln");
export const S = {
  page: "home", arg: null, sess: null, root: null, go: null,
  drawer: localStorage.getItem("vm.drawer") || "tasks", drawerOpen: localStorage.getItem("vm.drawerOpen") !== "0",
  scanSel: null, finding: null, fFilter: { q: "", group: "", sev: "", status: "open" }, aFilter: "", clockEnd: null,
};
export async function refreshSession() {
  S.sess = await vm("session");
  return S.sess;
}
export const stars = (n) => "★".repeat(n) + "☆".repeat(3 - n);
export const sevTag = (s) => `<span class="sev sev-${s.toLowerCase()}">${esc(s)}</span>`;
export const priTag = (p) => p ? `<span class="pri p${p}">P${p}</span>` : `<span class="pri p0">-</span>`;
export const kevTag = (k) => k ? `<span class="kev" title="On CISA's Known Exploited Vulnerabilities catalog - attackers are using it">KEV</span>` : "";
export const when = (t) => new Date(t * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
export const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
export const OPEN = new Set(["Open", "In remediation"]);
