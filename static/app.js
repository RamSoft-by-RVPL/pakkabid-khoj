const EXAMPLES = [
  ["hi", "हिन्दी", "हम स्टील के बर्तन बनाते हैं"],
  ["mr", "मराठी", "आम्ही सीसीटीव्ही कॅमेरे विकतो आणि बसवतो"],
  ["gu", "ગુજરાતી", "અમે લાકડાનું ઓફિસ ફર્નિચર બનાવીએ છીએ"],
  ["ta", "தமிழ்", "நாங்கள் அறுவை சிகிச்சை கையுறைகள் மற்றும் ஊசிகளை வழங்குகிறோம்"],
  ["bn", "বাংলা", "আমরা এলইডি আলো তৈরি করি"],
  ["te", "తెలుగు", "మేము ఆసుపత్రి పరికరాలు సరఫరా చేస్తాము"],
  ["kn", "ಕನ್ನಡ", "ನಾವು ಸೌರ ಫಲಕಗಳನ್ನು ಅಳವಡಿಸುತ್ತೇವೆ"],
  ["en", "Hinglish", "hum office ke liye computer aur printer bechte hain"],
  ["ml", "മലയാളം", "ഞങ്ങൾ പിവിസി പൈപ്പുകളും ഫിറ്റിംഗുകളും നിർമ്മിക്കുന്നു"],
  ["pa", "ਪੰਜਾਬੀ", "ਅਸੀਂ ਚਮੜੇ ਦੇ ਜੁੱਤੇ ਅਤੇ ਸੇਫਟੀ ਬੂਟ ਬਣਾਉਂਦੇ ਹਾਂ"],
  ["or", "ଓଡ଼ିଆ", "ଆମେ ପ୍ଲାଷ୍ଟିକ ଡଷ୍ଟବିନ ଓ ବାଲ୍ଟି ତିଆରି କରୁ"],
];

const $ = (s) => document.querySelector(s);
const asked = new URLSearchParams(location.search);
let lang = I18N[asked.get("lang")] ? asked.get("lang") : localStorage.getItem("khoj-lang") || "en";
let meta = { tenders: 7552 };
let last = null;

const T = (k, vars = {}) => {
  let s = (I18N[lang] && I18N[lang][k]) ?? I18N.en[k] ?? k;
  for (const [a, b] of Object.entries(vars)) s = s.replace(`{${a}}`, b);
  return s;
};
const checkName = (n) => (I18N[lang].checks || {})[n] || checkNameIn(lang, n);
const num = (n) => Number(n).toLocaleString("en-IN");

function paint() {
  document.documentElement.lang = lang;
  for (const el of document.querySelectorAll("[data-t]")) el.textContent = T(el.dataset.t);
  $("#lede").textContent = T("lede", { n: num(meta.tenders) });
  $("#q").placeholder = T("ph");
  if (last) last();
}

const sel = $("#ui-lang");
for (const [code, d] of Object.entries(I18N)) sel.add(new Option(d.name, code, false, code === lang));
sel.onchange = () => { lang = sel.value; localStorage.setItem("khoj-lang", lang); paint(); if (shared) share(shared); };

for (const [code, label, text] of EXAMPLES) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "chip";
  b.lang = code;
  b.innerHTML = `<b>${label}</b>`;
  b.append(text);
  b.onclick = () => { $("#q").value = text; run(); };
  $("#chips").append(b);
}

const FIRM = ["is_mse", "is_oem", "is_startup", "has_bis", "turnover", "years", "qty", "local"];
try {
  const kept = JSON.parse(localStorage.getItem("khoj-firm") || "{}");
  for (const id of FIRM) if (id in kept) $("#" + id)[$("#" + id).type === "checkbox" ? "checked" : "value"] = kept[id];
} catch {}
for (const id of FIRM) $("#" + id).addEventListener("change", () => {
  const kept = {};
  for (const k of FIRM) kept[k] = $("#" + k).type === "checkbox" ? $("#" + k).checked : $("#" + k).value;
  localStorage.setItem("khoj-firm", JSON.stringify(kept));
});

function profile() {
  return {
    is_mse: $("#is_mse").checked,
    is_oem: $("#is_oem").checked,
    is_startup: $("#is_startup").checked,
    has_bis: $("#has_bis").checked,
    avg_turnover_lakh: Number($("#turnover").value) || 0,
    experience_years: Number($("#years").value) || 0,
    max_similar_qty_one_year: Number($("#qty").value) || 0,
    local_content_pct: Number($("#local").value) || 0,
  };
}
const filters = () => ({ profile: profile(), only_open: $("#only_open").checked, can_bid: $("#can_bid").checked, state: $("#state").value });

const date = (s) => s ? new Date(s).toLocaleDateString(lang === "en" ? "en-IN" : lang + "-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "";
const rupees = (n) => n ? "₹" + num(n) : "";

async function post(path, body) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await r.json();
  if (!r.ok) throw Object.assign(new Error(data.error || r.statusText), { near: data.near });
  return data;
}

function render(results, heading, weak) {
  const list = $("#list");
  list.replaceChildren();
  $("#res-h").hidden = false;
  $("#res-h").textContent = heading();
  $("#warn").hidden = !weak;
  $("#status").textContent = results.length ? "" : T("none");
  const can = results.filter((t) => t.verdict === "eligible" || t.verdict === "eligible_with_exemption").length;
  const short = {};
  for (const t of results) for (const k of t.checks) if (k.status === "fail") short[k.name] = (short[k.name] || 0) + 1;
  const top = Object.entries(short).sort((a, b) => b[1] - a[1])[0];
  $("#summary").hidden = !results.length;
  $("#summary").textContent = T("summary", { a: can, b: results.length }) + (top && can < results.length ? " " + T("gap", { c: checkName(top[0]) }) : "");
  for (const t of results) {
    const li = $("#row").content.firstElementChild.cloneNode(true);
    const v = li.querySelector(".verdict");
    v.textContent = T(t.verdict);
    v.classList.add("v-" + t.verdict);
    const b = li.querySelector(".band");
    b.textContent = T(t.band === "weak" ? "weakb" : t.band);
    b.classList.add("b-" + t.band);
    b.title = `cosine ${t.score}`;
    const c = li.querySelector(".closes");
    c.textContent = T(t.open ? "closes" : "closed", { d: date(t.end_date) });
    if (!t.open) c.classList.add("closed");
    const pick = $("#state").value, sts = [...(t.states || [])].sort((a, b) => (b === pick) - (a === pick));
    li.querySelector(".where").textContent = sts.slice(0, 3).join(", ") + (sts.length > 3 ? ` +${sts.length - 3}` : "");
    const one = t.n_items <= 1;
    li.querySelector(".item").textContent = one ? t.item : t.matched;
    li.querySelector(".also").textContent = one ? "" : T("one_of", { n: t.n_items });
    li.querySelector(".buyer").textContent = [t.organisation || t.department, t.ministry].filter(Boolean).join(", ");
    li.querySelector(".facts").textContent = [t.bid_no, t.quantity && `${num(t.quantity)} ${T("units")}`, rupees(t.estimated_value)].filter(Boolean).join(" · ");
    const gem = li.querySelector(".gem");
    gem.textContent = T("doc");
    if (t.pdf) gem.href = t.pdf; else gem.remove();
    const pb = li.querySelector(".pb");
    if (t.open && ["eligible", "eligible_with_exemption", "needs_review"].includes(t.verdict)) {
      pb.textContent = T("pb");
      pb.href = "https://pakkabid.ramyaventures.in/?from=khoj&bid=" + encodeURIComponent(t.bid_no);
    } else pb.remove();
    const box = li.querySelector(".checks");
    let english = false;
    for (const k of t.checks) {
      const row = document.createElement("li");
      row.innerHTML = `<span class="st st-${k.status}"></span><span><b></b> <span></span></span>`;
      row.children[0].textContent = T(k.status);
      row.querySelector("b").textContent = checkName(k.name);
      const said = lang === "en" ? k.reason : reasonIn(lang, k.reason);
      if (said === null) english = true;
      row.querySelector("b + span").textContent = said ?? k.reason;
      box.querySelector("ul").append(row);
    }
    if (english) box.querySelector(".note").textContent = T("reasons_en");
    const why = li.querySelector(".why");
    why.textContent = T("why");
    why.onclick = () => { box.hidden = !box.hidden; why.textContent = T(box.hidden ? "why" : "hide"); };
    const more = li.querySelector(".more");
    more.textContent = T("more");
    more.onclick = () => similar(t);
    list.append(li);
  }
}

let seq = 0;  // a newer search wins, whichever answer arrives last

async function busy(label, fn) {
  const mine = ++seq;
  const go = $("#go");
  go.disabled = true;
  $("#status").classList.remove("err");
  $("#status").textContent = T(label);
  try { await fn(() => mine === seq); }
  catch (e) {
    if (mine !== seq) return;
    last = null;
    $("#list").replaceChildren();
    $("#res-h").hidden = $("#warn").hidden = $("#summary").hidden = $("#share").hidden = true;
    $("#status").classList.toggle("err", !e.near);
    $("#status").textContent = e.near ? T("closed_api") : e.message;
    for (const q of e.near || []) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "chip near";
      b.textContent = q;
      b.onclick = () => { $("#q").value = q; run(); };
      $("#status").append(b);
    }
  }
  finally { if (mine === seq) go.disabled = false; refreshMeta(); }
}

function run() {
  const q = $("#q").value.trim();
  if (!q) return;
  busy("searching", async (current) => {
    const d = await post("/api/search", { q, k: 20, ...filters() });
    if (!current()) return;
    last = () => render(d.results, () => T("results", { q }), d.best === "weak");
    last();
    share(q);
  });
}

// The search goes in the address, so it can be bookmarked or sent on WhatsApp and opens with its results.
let shared = null;
function share(q) {
  shared = q;
  history.replaceState(null, "", `?q=${encodeURIComponent(q)}&lang=${lang}`);
  const a = $("#share");
  a.textContent = T("share");
  a.href = "https://wa.me/?text=" + encodeURIComponent(T("share_text", { q }) + " " + location.href);
  a.hidden = false;
}

function similar(t) {
  busy("finding", async (current) => {
    const d = await post("/api/similar", { id: t.id, k: 10, ...filters() });
    if (!current()) return;
    const name = t.n_items <= 1 ? t.item : t.matched;
    last = () => render(d.results, () => T("more_h", { q: name }), false);
    $("#share").hidden = true; shared = null;
    last();
    $("#res-h").scrollIntoView({ behavior: "smooth", block: "start" });
  });
}

async function refreshMeta() {
  try {
    meta = await post("/api/meta", {});
    $("#calls").textContent = num(Object.values(meta.calls).reduce((a, b) => a + b, 0));
    $("#model").textContent = meta.model;
    $("#facts").textContent = `${num(meta.tenders)} tenders · ${num(meta.open)} open · ${num(meta.items)} items`;
    const st = $("#state");
    if (st.options.length === 1) for (const s of meta.states) st.add(new Option(s, s));
    $("#lede").textContent = T("lede", { n: num(meta.tenders) });
  } catch (e) { /* the page still works without the counters */ }
}

$("#ask-form").onsubmit = (e) => { e.preventDefault(); run(); };
paint();
refreshMeta();
if (asked.get("q")) { $("#q").value = asked.get("q"); run(); }
