// AppSec - shared state for this mode's UI modules (never used by other modes).
import { modeApi } from "/static/core.js";

export const sec = modeApi("appsec");
export const S = {
  page: "home", arg: null, sess: null, root: null, go: null, jobKey: null, ptab: localStorage.getItem("as.ptab") || "browser",
  drawer: localStorage.getItem("as.drawer") || "tasks", drawerOpen: localStorage.getItem("as.drawerOpen") !== "0",
  origin: "http://127.0.0.1:8767", attacker: "http://127.0.0.1:8768", selected: null, repeater: null, intruder: null, browserPath: "/",
  lastEvents: [], clockEnd: null,
};
export function nav(page, arg = null) { return S.go(page, arg); }
export async function refreshSession() {
  S.sess = await sec("session");
  if (S.sess.portal) { S.origin = S.sess.portal.origin; S.attacker = S.sess.portal.attacker; }
  return S.sess;
}
export const stars = (n) => "★".repeat(n) + "☆".repeat(3 - n);
export const LEVEL_TAG = (l) => `<span class="lvl lvl-${l}">${l}</span>`;
