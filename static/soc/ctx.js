// SOC Analyst - shared state for the SOC mode's UI modules (never used by other modes).
import { modeApi } from "/static/core.js";

export const soc = modeApi("soc");
export const S = {
  page: "home", arg: null, sess: null, hub: null, alertSel: null, lastQuery: "", earliest: "", latest: "",
  pages: {}, drawer: localStorage.getItem("soc.drawer") || "mission", drawerOpen: localStorage.getItem("soc.drawerOpen") !== "0",
  root: null, go: null, timers: [],
};
export function nav(page, arg = null) { S.go(page, arg); }
export async function refreshSession() {
  S.sess = await soc("session");
  return S.sess;
}
export const SEV = ["low", "medium", "high", "critical"];
export const DISP = {
  tp_escalate: "True positive - escalate to Incident Response",
  tp_tier1: "True positive - handled at Tier 1 (blocked / failed, no compromise)",
  btp: "Benign true positive - real, but expected / authorized",
  fp: "False positive - the rule misfired (needs tuning)",
};
export const sevBadge = (s) => `<span class="sev sev-${s}">${s}</span>`;
export function runSearch(q, earliest = "", latest = "") {
  S.lastQuery = q;
  S.earliest = earliest;
  S.latest = latest;
  nav("search", { run: true });
}
