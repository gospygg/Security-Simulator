// Script Lab - shared state for this mode's UI modules (never used by other modes).
import { modeApi } from "/static/core.js";

export const lab = modeApi("script");
export const S = {
  page: "home", arg: null, sess: null, hub: null, root: null, go: null, jobKey: null, job: null,
  drawer: localStorage.getItem("lab.drawer") || "mentor", drawerOpen: localStorage.getItem("lab.drawerOpen") === "1",
  editor: null, kali: localStorage.getItem("lab.kali") === "1", prefs: { font: 14, tab: 4 },
};
export const LANGS = { python: "Python", bash: "Bash", powershell: "PowerShell" };
export const EXT = { python: ".py", bash: ".sh", powershell: ".ps1" };
export const CM_MODE = { python: "python", bash: "shell", powershell: "powershell" };
export function nav(page, arg = null) { return S.go(page, arg); }
export async function refreshSession() {
  S.sess = await lab("session");
  return S.sess;
}
export const stars = (n) => "★".repeat(n) + "☆".repeat(3 - n);
