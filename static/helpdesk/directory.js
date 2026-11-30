// Help Desk - Directory (Active Directory: users, groups, computers) and Microsoft 365 (licenses, MFA, sign-ins, sessions, mailboxes).
import { $, $$, esc, toast, modal, closeModal, confirmBox, debounce } from "/static/core.js";
import { S, hd, ago, when } from "./ctx.js";
import { go } from "./app.js";

let Q = "";

export async function admin(act, args) {
  try {
    const r = await hd("admin", { act, args });
    toast("Done", r.msg, "good", 6500);
    return r;
  } catch (e) {
    toast(e.message.startsWith("Access denied") ? "Access denied" : "Couldn't do that", e.message, "bad", 8000);
    return null;
  }
}

const badge = (u) => `${!u.enabled ? `<span class="tag bad">Disabled</span>` : ""}${u.locked ? `<span class="tag bad">Locked</span>` : ""}${u.pw_expired ? `<span class="tag warn">Pwd expired</span>` : ""}`;

// ================================================================== Directory
export async function directory(el, arg) {
  if (arg?.sam) { S.dtab = "users"; S.selUser = arg.sam; Q = ""; }
  if (arg?.computer) { S.dtab = "computers"; S.selComputer = arg.computer; }
  el.innerHTML = `<div class="tool"><div class="tool-head"><h2>👥 Active Directory Users and Computers</h2><span class="muted small">harborpoint.local</span>
      <span class="grow"></span><div class="seg">${[["users", "Users"], ["groups", "Groups"], ["computers", "Computers"]].map(([k, l]) => `<button class="mini ${S.dtab === k ? "on" : ""}" data-tab="${k}">${l}</button>`).join("")}</div></div>
    <div class="tool-body" id="dr-tb"></div></div>`;
  $$("[data-tab]", el).forEach((b) => b.onclick = () => { S.dtab = b.dataset.tab; directory(el); });
  const body = $("#dr-tb", el);
  if (S.dtab === "groups") return groups(body);
  if (S.dtab === "computers") return computers(body);
  return users(body, "ad");
}

async function users(body, mode) {
  body.innerHTML = `<div class="split"><div class="split-l"><input id="u-q" placeholder="Search name, username, employee ID, phone, PC…" value="${esc(Q)}" class="wide">
      <div class="ulist" id="u-list"></div></div><div class="split-r" id="u-det"><div class="empty muted">Pick a user.</div></div></div>`;
  const list = $("#u-list", body);
  const load = async () => {
    const r = await hd("dir", { q: Q });
    list.innerHTML = `<table class="tbl"><tr><th>Name</th><th>User</th><th>Title / site</th><th></th></tr>${r.users.map((u) => `<tr class="click ${u.sam === S.selUser ? "sel" : ""}" data-sam="${u.sam}">
        <td>${esc(u.name)}</td><td class="mono">${esc(u.sam)}</td><td class="small">${esc(u.title)}<br><span class="muted">${esc(u.site)}</span></td><td>${badge(u)}</td></tr>`).join("")}</table>
      ${r.users.length ? "" : `<p class="muted">No matches.</p>`}`;
    $$("[data-sam]", list).forEach((tr) => tr.onclick = () => { S.selUser = tr.dataset.sam; $$("[data-sam]", list).forEach((x) => x.classList.toggle("sel", x === tr)); detail(); });
    return r;
  };
  const r = await load();
  $("#u-q", body).oninput = debounce((e) => { Q = e.target.value; load(); }, 250);
  const detail = () => (mode === "ad" ? userAD : userM365)($("#u-det", body), S.selUser, r, () => { load(); detail(); });
  if (S.selUser) detail();
}

async function userAD(box, sam, dir, refresh) {
  const u = await hd("dir_user", { sam });
  box.innerHTML = `<div class="ud"><div class="ud-h"><div><h3>${esc(u.name)}</h3><div class="muted">${esc(u.title)} · ${esc(u.dept)} · ${esc(u.site)}</div></div>${badge({ ...u, pw_expired: u.pw_expired })}</div>
    <table class="kv">
      <tr><td>Username</td><td class="mono">${esc(u.sam)}</td></tr><tr><td>Employee ID</td><td class="mono">${esc(u.employee_id)}</td></tr>
      <tr><td>Manager</td><td>${esc(u.manager_name)}</td></tr><tr><td>Phone on file</td><td class="mono">${esc(u.phone)} <span class="muted">(ext ${esc(u.ext)})</span></td></tr>
      <tr><td>Email</td><td class="mono">${esc(u.email)}</td></tr><tr><td>Computer</td><td>${u.computer ? `<a href="#" id="ud-pc">${esc(u.computer)}</a>` : "-"}</td></tr>
      <tr><td>Account</td><td>${u.enabled ? "Enabled" : "<b class='bad'>Disabled</b>"} · ${u.locked ? `<b class="bad">Locked out</b> (${u.bad_pw} bad attempts)` : "Not locked"}</td></tr>
      <tr><td>Password</td><td>set ${u.pw_age} days ago · ${u.pw_expired ? "<b class='warn'>EXPIRED</b>" : `expires in ${u.pw_left} days`}${u.must_change ? " · must change at next sign-in" : ""}</td></tr>
      <tr><td>Last sign-in</td><td>${ago(u.last_logon)}</td></tr><tr><td>OU</td><td class="mono small">${esc(u.ou)}</td></tr>
      ${u.description ? `<tr><td>Description</td><td><b>${esc(u.description)}</b></td></tr>` : ""}</table>
    <div class="row wrap acts"><button id="ud-unlock" ${u.locked ? "" : "disabled"}>🔓 Unlock</button><button id="ud-reset">🔑 Reset password</button>
      ${u.enabled ? `<button class="danger" id="ud-dis">Disable</button>` : `<button id="ud-en">✔ Enable</button>`}<button class="ghost" id="ud-365">☁️ Open in Microsoft 365</button></div>
    <div class="label">Lockout status</div><p class="small">${u.lockout_source ? `Recent bad-password source: <b>${esc(u.lockout_source)}</b>` : u.locked ? "Locked - no unusual source recorded (this PC / the user typing)." : "No recent lockouts."}</p>
    <div class="label">Member of (${u.groups.length})</div>
    <div class="grp-chips">${u.groups.map((g) => `<span class="gchip ${dir.groups.find((x) => x.name === g)?.protected ? "prot" : ""}">${esc(g)}${g !== "All Staff" ? `<button class="gx" data-rm="${esc(g)}" title="Remove">✕</button>` : ""}</span>`).join("")}</div>
    <div class="row"><select id="ud-addg"><option value="">- add to group -</option>${dir.groups.filter((g) => !u.groups.includes(g.name)).map((g) => `<option value="${esc(g.name)}">${esc(g.name)}${g.protected ? " ⚠ privileged" : ""} - ${esc(g.desc)}</option>`).join("")}</select>
      <button id="ud-addb">Add</button></div></div>`;
  $("#ud-pc", box)?.addEventListener("click", (e) => { e.preventDefault(); go("directory", { computer: u.computer }); });
  $("#ud-unlock", box).onclick = async () => { await admin("unlock", { sam }); refresh(); };
  $("#ud-reset", box).onclick = () => resetDialog(u, refresh);
  $("#ud-dis", box)?.addEventListener("click", async () => { if (await confirmBox(`Disable ${u.name}? They won't be able to sign in anywhere.`, "Disable")) { await admin("disable", { sam }); refresh(); } });
  $("#ud-en", box)?.addEventListener("click", async () => { await admin("enable", { sam }); refresh(); });
  $("#ud-365", box).onclick = () => go("m365", { sam });
  $$("[data-rm]", box).forEach((b) => b.onclick = async () => { if (await confirmBox(`Remove ${u.name} from ${b.dataset.rm}?`, "Remove")) { await admin("remove_group", { sam, group: b.dataset.rm }); refresh(); } });
  $("#ud-addb", box).onclick = async () => {
    const g = $("#ud-addg", box).value;
    if (!g) return;
    const prot = dir.groups.find((x) => x.name === g)?.protected;
    if (prot && !(await confirmBox(`${g} is a PRIVILEGED group. Are you sure ${u.name} should have it?`, "Add anyway"))) return;
    await admin("add_group", { sam, group: g });
    refresh();
  };
}

function resetDialog(u, refresh) {
  const b = modal(`<div class="cf"><h3>Reset password - ${esc(u.name)}</h3>
    <label class="check"><input type="checkbox" id="rp-must" checked> User must change password at next sign-in</label>
    <p class="muted small">A temporary password is generated. Read it to the user by phone (Caller ▸ "Give them the temporary password").</p>
    <div class="row end"><button class="ghost" id="rp-no">Cancel</button><button class="primary" id="rp-yes">Reset</button></div></div>`, { sticky: true });
  $("#rp-no", b).onclick = closeModal;
  $("#rp-yes", b).onclick = async () => { const must = $("#rp-must", b).checked; closeModal(); await admin("reset_pw", { sam: u.sam, must_change: must }); refresh(); };
}

async function groups(body) {
  const r = await hd("dir", { q: "" });
  body.innerHTML = `<table class="tbl"><tr><th>Group</th><th>Description</th><th>Members</th></tr>${r.groups.map((g) => `<tr><td class="mono">${esc(g.name)}${g.protected ? ` <span class="tag bad">privileged</span>` : ""}</td><td>${esc(g.desc)}</td><td>${g.members}</td></tr>`).join("")}</table>
    <p class="muted small">Access is granted through groups: add a person to the group, never give one-off permissions. Privileged groups are never changed by the desk.</p>`;
}

async function computers(body) {
  const r = await hd("dir", { q: "" });
  body.innerHTML = `<div class="split"><div class="split-l"><table class="tbl"><tr><th>Computer</th><th>User</th><th>OU</th></tr>${r.computers.map((c) => `<tr class="click ${c.name === S.selComputer ? "sel" : ""}" data-pc="${c.name}">
      <td class="mono">${esc(c.name)}</td><td>${esc(c.user)}</td><td class="small mono">${esc(c.ou.replace("OU=Workstations,OU=", "Workstations/"))}</td></tr>`).join("")}</table></div>
    <div class="split-r" id="pc-det"><div class="empty muted">Pick a computer.</div></div></div>`;
  const show = async () => {
    const box = $("#pc-det", body);
    const c = await hd("dir_computer", { name: S.selComputer });
    box.innerHTML = `<div class="ud"><h3>🖥️ ${esc(c.name)}</h3><table class="kv"><tr><td>User</td><td>${esc(c.user)}</td></tr><tr><td>Site</td><td>${esc(c.site)}</td></tr>
        <tr><td>Model</td><td>${esc(c.model)} · ${esc(c.kind)}</td></tr><tr><td>Serial</td><td class="mono">${esc(c.serial)}</td></tr><tr><td>OS</td><td>${esc(c.os)}</td></tr>
        <tr><td>Last IP</td><td class="mono">${esc(c.last_ip || "-")}</td></tr><tr><td>OU</td><td class="mono small">${esc(c.ou)}</td></tr>
        <tr><td>Isolated (EDR)</td><td>${c.isolated ? "<b class='bad'>Yes</b>" : "No"}</td></tr></table>
      <div class="label">Move to OU (Level 2)</div><div class="row"><select id="pc-ou">${r.ous.filter((o) => o.startsWith("OU=Workstations")).map((o) => `<option ${o === c.ou ? "selected" : ""}>${esc(o)}</option>`).join("")}</select><button id="pc-mv">Move</button></div>
      <div class="label">BitLocker recovery</div><p class="small">Encryption: ${c.bitlocker_on ? "On" : "Off"} · Key ID: <span class="mono">${esc(c.key_id)}</span></p>
      <div id="pc-key"><button id="pc-show">🔑 Show recovery key (logged)</button></div>
      <div class="row acts"><button class="ghost" id="pc-rs">🖥️ Remote Support</button></div></div>`;
    $("#pc-mv", box).onclick = async () => { await admin("move_ou", { computer: c.name, ou: $("#pc-ou", box).value }); computers(body); };
    $("#pc-show", box).onclick = async () => {
      if (!(await confirmBox("Recovery key lookups are logged and must follow identity verification + key-ID match. Show it?", "Show key"))) return;
      const k = await admin("bitlocker_key", { computer: c.name });
      if (k) $("#pc-key", box).innerHTML = `<div class="keybox">Key ID <b class="mono">${esc(k.key_id)}</b><br><span class="mono big">${esc(k.key)}</span></div>`;
    };
    $("#pc-rs", box).onclick = () => go("remote", { computer: c.name });
  };
  $$("[data-pc]", body).forEach((tr) => tr.onclick = () => { S.selComputer = tr.dataset.pc; $$("[data-pc]", body).forEach((x) => x.classList.toggle("sel", x === tr)); show(); });
  if (S.selComputer) show();
}

// ================================================================== Microsoft 365
export async function m365(el, arg) {
  if (arg?.sam) { S.mtab = "users"; S.selUser = arg.sam; Q = ""; }
  el.innerHTML = `<div class="tool m365"><div class="tool-head"><h2>☁️ Microsoft 365 admin center</h2><span class="muted small">Entra ID · Exchange Online</span><span class="grow"></span>
      <div class="seg">${[["users", "Users"], ["shared", "Shared mailboxes"], ["licenses", "Licenses"]].map(([k, l]) => `<button class="mini ${S.mtab === k ? "on" : ""}" data-tab="${k}">${l}</button>`).join("")}</div></div>
    <div class="tool-body" id="m-tb"></div></div>`;
  $$("[data-tab]", el).forEach((b) => b.onclick = () => { S.mtab = b.dataset.tab; m365(el); });
  const body = $("#m-tb", el);
  if (S.mtab === "shared") return shared(body);
  if (S.mtab === "licenses") return licenses(body);
  return users(body, "m365");
}

async function userM365(box, sam, dir, refresh) {
  const u = await hd("dir_user", { sam });
  const L2 = dir.role === "L2";
  const lic = Object.entries(dir.licenses);
  box.innerHTML = `<div class="ud"><div class="ud-h"><div><h3>${esc(u.name)}</h3><div class="muted mono small">${esc(u.email)}</div></div>${u.signin_blocked ? `<span class="tag bad">Sign-in blocked</span>` : ""}</div>
    <div class="label">License</div><div class="row wrap"><b>${esc(u.license || "None - Office will be read-only")}</b><span class="grow"></span>
      <select id="m-lic">${lic.map(([n, v]) => `<option value="${esc(n)}">${esc(n)} (${v.used}/${v.total} used)</option>`).join("")}</select><button id="m-lic-b">Assign</button></div>
    <div class="label">Authentication methods (MFA)</div>
    <div class="row wrap">${u.mfa.length ? u.mfa.map((m) => `<span class="gchip">${esc(m.type)} - ${esc(m.device)}</span>`).join("") : `<span class="warn">None registered - they'll be asked to register at next sign-in</span>`}<span class="grow"></span><button id="m-mfa">Reset MFA</button></div>
    <div class="label">Sessions</div><div class="row wrap"><button id="m-rev">⛔ Revoke all sessions</button>
      <button id="m-blk" ${L2 ? "" : "title='Level 2'"}>${u.signin_blocked ? "Allow sign-in" : "Block sign-in"}</button>${u.sessions_revoked_at ? `<span class="muted small">Last revoked ${ago(u.sessions_revoked_at)}</span>` : ""}</div>
    <div class="label">Sign-in log</div>
    <div class="scroll-s"><table class="tbl small"><tr><th>When</th><th>App</th><th>IP</th><th>Location</th><th>Client</th><th>Result</th><th>MFA</th></tr>${u.signins.map((x) => `<tr class="${x.result !== "Success" ? "fail" : ""} ${/US$/.test(x.location) ? "" : "odd"}">
      <td>${when(x.t)}</td><td>${esc(x.app)}</td><td class="mono">${esc(x.ip)}</td><td>${esc(x.location)}</td><td>${esc(x.client)}</td><td>${esc(x.result)}</td><td>${esc(x.mfa)}</td></tr>`).join("")}</table></div>
    <div class="label">Mailbox</div>
    <p class="small">Type: <b>${esc(u.mailbox.type || "-")}</b> · Forwarding: ${u.mailbox.forward_to ? `<b class="bad">${esc(u.mailbox.forward_to)}</b> <button class="mini" id="m-fwd">Remove</button>` : "none"}</p>
    <div class="label">Inbox rules (${u.mailbox.rules.length})</div>
    ${u.mailbox.rules.length ? `<table class="tbl small"><tr><th>Name</th><th>When</th><th>Then</th><th></th></tr>${u.mailbox.rules.map((r) => `<tr><td class="mono">"${esc(r.name)}"</td><td>${esc(r.condition)}</td><td>${esc(r.action)}</td><td><button class="mini danger" data-rule="${esc(r.name)}">Remove</button></td></tr>`).join("")}</table>` : `<p class="muted small">No rules.</p>`}
    ${u.mailbox.type === "user" ? `<div class="row wrap acts"><label class="check inline"><input type="checkbox" id="m-mgr" checked> give their manager (${esc(u.manager_name)}) access</label><button id="m-conv">Convert to shared mailbox</button></div>` : ""}
    <div class="label">Devices</div><p class="small">${u.devices.map((d) => `${esc(d.name)} (${esc(d.type)})`).join(", ") || "-"}</p></div>`;
  $("#m-lic-b", box).onclick = async () => { await admin("assign_license", { sam, license: $("#m-lic", box).value }); refresh(); };
  $("#m-mfa", box).onclick = async () => { if (await confirmBox(`Clear all of ${u.name}'s MFA methods? (Verify identity first - this lets someone register a new phone.)`, "Reset MFA")) { await admin("reset_mfa", { sam }); refresh(); } };
  $("#m-rev", box).onclick = async () => { await admin("revoke", { sam }); refresh(); };
  $("#m-blk", box).onclick = async () => { await admin("signin_block", { sam, on: !u.signin_blocked }); refresh(); };
  $("#m-fwd", box)?.addEventListener("click", async () => { await admin("forward_clear", { mailbox: sam }); refresh(); });
  $$("[data-rule]", box).forEach((b) => b.onclick = async () => { if (await confirmBox(`Remove the inbox rule "${b.dataset.rule}"?`, "Remove")) { await admin("rule_remove", { mailbox: sam, rule: b.dataset.rule }); refresh(); } });
  $("#m-conv", box)?.addEventListener("click", async () => { if (await confirmBox(`Convert ${u.name}'s mailbox to a shared mailbox?`, "Convert")) { await admin("mailbox_convert", { mailbox: sam, grant_manager: $("#m-mgr", box).checked }); refresh(); } });
}

async function shared(body) {
  const r = await hd("dir", { q: "" });
  body.innerHTML = `<p class="muted small">Shared mailboxes have no license and no password - people get access through their access group (preferred) or direct Full Access.</p>
    ${r.shared.map((m) => `<div class="mbx"><h3>📮 ${esc(m.address || m.name + "@")}</h3><p class="small">Owner: <b>${esc(m.owner)}</b> · Full Access: ${m.full_access.map((x) => `<span class="gchip">${esc(x)}</span>`).join(" ")}</p>
      <div class="row"><select data-mu="${esc(m.name)}"><option value="">- grant Full Access to a user -</option>${r.users.map((u) => `<option value="${u.sam}">${esc(u.name)} (${u.sam})</option>`).join("")}</select>
      <button data-mg="${esc(m.name)}">Grant</button></div></div>`).join("")}`;
  $$("[data-mg]", body).forEach((b) => b.onclick = async () => {
    const sam = $(`[data-mu="${b.dataset.mg}"]`, body).value;
    if (!sam) return;
    await admin("mbx_access", { mailbox: b.dataset.mg, sam });
    shared(body);
  });
}

async function licenses(body) {
  const r = await hd("dir", { q: "" });
  body.innerHTML = `<table class="tbl"><tr><th>License</th><th>Used</th><th>Total</th><th>Free</th></tr>${Object.entries(r.licenses).map(([n, v]) => `<tr><td>${esc(n)}</td><td>${v.used}</td><td>${v.total}</td><td>${v.total - v.used}</td></tr>`).join("")}</table>
    <p class="muted small">E3: office workers (full desktop Office). F3: frontline staff (nursing, front desk - web/mobile Office). Running out = a purchase request for IT management.</p>`;
}
