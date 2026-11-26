// Help Desk - shared state for this mode's UI modules (never used by other modes).
import { modeApi } from "/static/core.js";

export const hd = modeApi("helpdesk");
export const S = {
  page: "home", arg: null, sess: null, root: null, go: null,
  drawer: localStorage.getItem("hd.drawer") || "mission", drawerOpen: localStorage.getItem("hd.drawerOpen") !== "0",
  ticket: null, terminal: "", termHist: [], rtab: localStorage.getItem("hd.rtab") || "overview", dtab: "users", mtab: "users", atab: "devices",
  selUser: null, selComputer: null, clockEnd: null, sla: {},
};
export function nav(page, arg = null) { return S.go(page, arg); }
export async function refreshSession() {
  S.sess = await hd("session");
  return S.sess;
}
export const stars = (n) => "★".repeat(n) + "☆".repeat(3 - n);
export const PRI = { "1,1": 1, "1,2": 2, "2,1": 2, "1,3": 3, "2,2": 3, "3,1": 3, "2,3": 4, "3,2": 4, "3,3": 4 };
export const priTag = (p) => p ? `<span class="pri p${p}">P${p}</span>` : `<span class="pri p0">P?</span>`;
export const ago = (t) => { const s = Math.max(0, Math.round(Date.now() / 1000 - t)); return s < 60 ? `${s}s ago` : s < 3600 ? `${Math.round(s / 60)}m ago` : s < 86400 ? `${Math.round(s / 3600)}h ago` : `${Math.round(s / 86400)}d ago`; };
export const when = (t) => new Date(t * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
export const mmss = (s) => `${s < 0 ? "-" : ""}${Math.floor(Math.abs(s) / 60)}:${String(Math.abs(s) % 60).padStart(2, "0")}`;
