// Themes: every section (the home screens and each mode) can have its own color theme, chosen in Settings - one of the presets, or custom
// colors. Each mode's stylesheet sets its palette on body.theme-<mode>; a chosen theme overrides it with a more specific rule
// (html body.theme-<mode>), so nothing in the modes has to change. Stored in the game's settings (settings.json).

const KEYS = ["bg", "panel", "panel2", "panel3", "border", "text", "muted", "accent", "accent2", "good", "warn", "bad", "hover"];
export const EDITABLE = [["bg", "Background"], ["panel", "Panels"], ["border", "Borders"], ["text", "Text"], ["muted", "Quiet text"],
  ["accent", "Accent"], ["accent2", "Second accent"], ["good", "Good"], ["warn", "Warning"], ["bad", "Danger"]];

// each section's own built-in palette (copied from its stylesheet) - also offered to every other section
export const MODE_DEFAULTS = {
  shell: { name: "Midnight", bg: "#0b1020", panel: "#121a2e", panel2: "#18223b", panel3: "#0e1527", border: "#24304d", text: "#e2e8f0", muted: "#8b98b4", accent: "#38bdf8", accent2: "#818cf8", good: "#34d399", warn: "#fbbf24", bad: "#f87171", hover: "#1e2a47" },
  campaign: { name: "Tide", bg: "#061118", panel: "#0b1a24", panel2: "#10232f", panel3: "#08151d", border: "#1c3442", text: "#e3eef2", muted: "#8aa3ae", accent: "#2dd4bf", accent2: "#fbbf24", good: "#4ade80", warn: "#fbbf24", bad: "#f87171", hover: "#12293a" },
  soc: { name: "Console Green", bg: "#0a0f0d", panel: "#111916", panel2: "#16211d", panel3: "#0c1311", border: "#22322c", text: "#dfe9e4", muted: "#84988f", accent: "#3ddc97", accent2: "#5cc8ff", good: "#3ddc97", warn: "#f5b942", bad: "#ff6b6b", hover: "#1c2b25" },
  script: { name: "Amber Violet", bg: "#0e0c15", panel: "#15121f", panel2: "#1c1829", panel3: "#110f19", border: "#2b2540", text: "#e6e1f2", muted: "#958daf", accent: "#f5b041", accent2: "#a78bfa", good: "#4ade80", warn: "#fbbf24", bad: "#f87171", hover: "#221d33" },
  appsec: { name: "Ember", bg: "#0d0f13", panel: "#14171d", panel2: "#1b1f27", panel3: "#101318", border: "#2a303b", text: "#e7eaf0", muted: "#8f98a8", accent: "#ff7a45", accent2: "#22d3ee", good: "#4ade80", warn: "#fbbf24", bad: "#f87171", hover: "#1f2430" },
  helpdesk: { name: "Lagoon", bg: "#0b1417", panel: "#101d21", panel2: "#15262b", panel3: "#0d181b", border: "#22373d", text: "#e2eef0", muted: "#87a0a5", accent: "#5fd068", accent2: "#4cc3e8", good: "#4ade80", warn: "#fbbf24", bad: "#f87171", hover: "#182d32" },
  vuln: { name: "Violet", bg: "#0e0c16", panel: "#15121f", panel2: "#1c1829", panel3: "#110f1a", border: "#2c2640", text: "#e9e6f2", muted: "#9690ab", accent: "#a78bfa", accent2: "#38bdf8", good: "#4ade80", warn: "#fbbf24", bad: "#f87171", hover: "#211c31" },
  forensics: { name: "Brass", bg: "#0e0f13", panel: "#15171d", panel2: "#1c1f27", panel3: "#101218", border: "#2a2e3a", text: "#e5e7ee", muted: "#8e93a6", accent: "#f0a640", accent2: "#6fb6ff", good: "#4ad391", warn: "#f2c14e", bad: "#ff6b6b", hover: "#222633" },
  ir: { name: "Red Alert", bg: "#100d0d", panel: "#181313", panel2: "#201918", panel3: "#130f0f", border: "#34282a", text: "#ece4e2", muted: "#a0918e", accent: "#ff7a45", accent2: "#ffc857", good: "#4ad391", warn: "#f2c14e", bad: "#ff5d6c", hover: "#2a201f" },
  academy: { name: "Serpent", bg: "#0c1110", panel: "#121a18", panel2: "#18221f", panel3: "#0f1614", border: "#263632", text: "#e3ede9", muted: "#8ea39c", accent: "#f2c94c", accent2: "#5fb3f9", good: "#4ade80", warn: "#fbbf24", bad: "#f87171", hover: "#1c2925" },
  examprep: { name: "Exam Blue", bg: "#0d1117", panel: "#141a23", panel2: "#1a2230", panel3: "#10151d", border: "#2a3444", text: "#e6ebf2", muted: "#93a0b4", accent: "#4da3ff", accent2: "#7ee0c3", good: "#46d39a", warn: "#f2c14e", bad: "#ff6b7a", hover: "#1e2836" },
};

// more themes: [name, bg, panel, border, text, muted, accent, accent2, good, warn, bad]
const EXTRA = [
  ["Abyss", "#05070d", "#0b0f1a", "#1a2236", "#dbe4f5", "#7d8aa6", "#5b8cff", "#00d1ff", "#3ee08f", "#ffc94d", "#ff5c7a"],
  ["Arctic", "#242933", "#2e3440", "#434c5e", "#eceff4", "#a3adbf", "#88c0d0", "#b48ead", "#a3be8c", "#ebcb8b", "#bf616a"],
  ["Campfire", "#1d2021", "#282828", "#3c3836", "#ebdbb2", "#a89984", "#fe8019", "#fabd2f", "#b8bb26", "#fabd2f", "#fb4934"],
  ["Neon Night", "#1e1f29", "#282a36", "#44475a", "#f8f8f2", "#9ea3c4", "#ff79c6", "#8be9fd", "#50fa7b", "#f1fa8c", "#ff5555"],
  ["Tokyo Dusk", "#16161e", "#1a1b26", "#2f334d", "#c0caf5", "#7a82a8", "#7aa2f7", "#bb9af7", "#9ece6a", "#e0af68", "#f7768e"],
  ["Mocha", "#181825", "#1e1e2e", "#313244", "#cdd6f4", "#9399b2", "#cba6f7", "#89b4fa", "#a6e3a1", "#f9e2af", "#f38ba8"],
  ["Graphite", "#121212", "#1b1b1b", "#2f2f2f", "#e6e6e6", "#9a9a9a", "#c9c9c9", "#7fb3ff", "#6fd38f", "#e6c35c", "#ef6b6b"],
  ["Slate", "#0f172a", "#1e293b", "#334155", "#e2e8f0", "#94a3b8", "#60a5fa", "#f472b6", "#4ade80", "#facc15", "#f87171"],
  ["Matrix", "#020803", "#06120a", "#12301c", "#b8f5c8", "#5e9c6e", "#22ff6a", "#8cff00", "#22ff6a", "#d8ff3d", "#ff4d4d"],
  ["Amber CRT", "#0d0800", "#170f02", "#3a2a08", "#ffd89a", "#b38b4a", "#ffb000", "#ff7a00", "#c8e05a", "#ffd000", "#ff5a36"],
  ["Crimson", "#120609", "#1c0b10", "#3d1822", "#f4dde2", "#a7838c", "#ff3b5c", "#ff9f43", "#3ddc97", "#ffc857", "#ff3b5c"],
  ["Rose Quartz", "#171016", "#21161f", "#3b2836", "#f3e4ee", "#a88fa0", "#f49ac1", "#c3a6ff", "#7ee0a3", "#ffd479", "#ff6b8a"],
  ["Glacier", "#0a1418", "#0f1e24", "#1f3a44", "#e0f4f8", "#86a9b3", "#7fdbff", "#a0e7e5", "#7ef0b2", "#ffe08a", "#ff7a8a"],
  ["Forest", "#0c120c", "#131c13", "#26382a", "#e1ecdf", "#8ea58c", "#7bc96f", "#e0b45c", "#7bc96f", "#e0b45c", "#e06c5c"],
  ["Sandstorm", "#16120c", "#201a11", "#3d3221", "#f1e6d2", "#ad9d80", "#e5a54b", "#5fb3b3", "#9ccf6a", "#e5c34b", "#e4684f"],
  ["High Contrast", "#000000", "#0a0a0a", "#ffffff", "#ffffff", "#d0d0d0", "#ffff00", "#00ffff", "#00ff66", "#ffcc00", "#ff3355"],
];

function hex(c) { const n = parseInt(c.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
function mix(a, b, w) {   // w of b into a
  const x = hex(a), y = hex(b);
  return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * w).toString(16).padStart(2, "0")).join("");
}
// fill in the shades nobody needs to pick by hand
export function complete(c) {
  return { ...c, panel2: c.panel2 || mix(c.panel, c.text, 0.05), panel3: c.panel3 || mix(c.panel, c.bg, 0.5), hover: c.hover || mix(c.panel, c.accent, 0.12) };
}

export const PRESETS = [
  ...Object.entries(MODE_DEFAULTS).map(([m, v]) => ({ id: "m:" + m, name: v.name, vars: v })),
  ...EXTRA.map(([name, bg, panel, border, text, muted, accent, accent2, good, warn, bad]) => ({
    id: "x:" + name.toLowerCase().replace(/[^a-z0-9]+/g, "-"), name, vars: complete({ bg, panel, border, text, muted, accent, accent2, good, warn, bad }) })),
];

export function varsFor(mode, choice) {
  if (!choice || choice.preset === "default" || (!choice.preset && !choice.custom)) return null;
  if (choice.custom) return complete({ ...MODE_DEFAULTS[mode] || MODE_DEFAULTS.shell, ...choice.custom, panel2: null, panel3: null, hover: null });
  const p = PRESETS.find((x) => x.id === choice.preset);
  return p ? p.vars : null;
}

export function themeCss(themes) {
  return Object.entries(themes || {}).map(([mode, choice]) => {
    const v = varsFor(mode, choice);
    return v ? `html body.theme-${mode} { ${KEYS.map((k) => `--${k}: ${v[k]};`).join(" ")} }` : "";
  }).join("\n");
}

export function applyThemes(themes) {
  // Every section's default colors, always present - so switching sections never shows an unthemed (white) page while that
  // section's own stylesheet is still loading. Players' choices go in the second style, which wins.
  if (!document.getElementById("base-themes")) {
    const b = document.createElement("style");
    b.id = "base-themes";
    b.textContent = Object.entries(MODE_DEFAULTS).map(([m, v]) => `body.theme-${m} { ${KEYS.filter((k) => v[k]).map((k) => `--${k}: ${v[k]};`).join(" ")} }`).join("\n");
    document.head.prepend(b);
  }
  let st = document.getElementById("user-themes");
  if (!st) { st = document.createElement("style"); st.id = "user-themes"; document.head.appendChild(st); }
  st.textContent = themeCss(themes);
}

export function swatch(v) {
  return `<span class="th-sw">${["bg", "panel", "text", "accent", "accent2", "good", "bad"].map((k) => `<i style="background:${v[k]}"></i>`).join("")}</span>`;
}
