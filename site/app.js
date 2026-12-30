"use strict";
const $ = id => document.getElementById(id);
// Source text is only ever inserted with textContent, never as HTML.
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}
const SOURCES = { g: "גמל והשתלמות", p: "פנסיה", i: "ביטוח" };
const MIN_PEERS = 5, MAX_RESULTS = 30, MAX_BARS = 16;
const num = (v, d = 1) => v.toLocaleString("he-IL", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (v, d = 2) => v === null ? "אין נתון" : num(v, d) + "%";
const month = p => `${String(p).slice(4)}/${String(p).slice(0, 4)}`;
const short = n => n.replace(/\s*בע["״']+מ\.?/g, "").replace(/\s*[-–]\s*חברה מנהלת/g, "").trim();
const norm = s => s.replace(/["'״׳\-–]/g, " ").replace(/\s+/g, " ").trim().toLowerCase();
let flows, funds;

function drawFlows() {
  const range = Number($("range").value), all = flows.periods.length;
  const months = range ? Math.min(range, all) : all;
  const rows = Object.entries(flows.products[$("product").value])
    .map(([name, m]) => ({ name, total: m.flow.slice(-months).reduce((a, b) => a + b, 0) }))
    .filter(r => Math.abs(r.total) >= 1)
    .sort((a, b) => Math.abs(b.total) - Math.abs(a.total)).slice(0, MAX_BARS)
    .sort((a, b) => b.total - a.total);
  $("bars").replaceChildren();
  if (!rows.length) { $("flows-lead").textContent = "אין העברות בתקופה הזו."; return; }
  const max = Math.max(...rows.map(r => Math.abs(r.total)));
  const label = v => Math.abs(v) >= 1000 ? `${num(Math.abs(v) / 1000)} מיליארד ₪` : `${num(Math.abs(v), 0)} מיליון ₪`;
  for (const r of rows) {
    const side = r.total > 0 ? "in" : "out";
    const li = el("li"), line = el("div", "row"), track = el("div", "track"), fill = el("div", `fill ${side}`);
    const name = el("span", "", short(r.name));
    line.append(name, el("span", `value ${side}-text`, (r.total > 0 ? "+" : "−") + num(Math.abs(r.total) / 1000, 2)));
    fill.style.width = `${50 * Math.abs(r.total) / max}%`;
    track.append(fill); li.append(line, track); $("bars").append(li);
  }
  const top = rows[0], low = rows[rows.length - 1], parts = [];
  if (top.total > 0) parts.push(`${short(top.name)} קלטה ${label(top.total)} נטו`);
  if (low.total < 0) parts.push(`מ${short(low.name)} יצאו ${label(low.total)} נטו`);
  $("flows-lead").textContent = parts.join(", ") + ".";
  const from = flows.periods[all - months], to = flows.periods[all - 1];
  $("flows-note").textContent = `מיליארדי ₪, העברות נטו בין קופות, ${from === to ? month(to) : `${month(from)} עד ${month(to)}`}. ` +
    `מוצגים עד ${MAX_BARS} הגופים עם התנועה הגדולה ביותר. לא כולל הפקדות ומשיכות. כל קופה משויכת לגוף שמדווח כמנהל אותה במאגר.` +
    ($("product").value.startsWith("תגמולים") ? " במוצר הזה נכנס כסף גם ממוצרים אחרים, ולכן הסכומים לא מתאזנים." : "");
}

const peersOf = f => f.source === "g" && f.track
  ? funds.funds.filter(x => x.source === "g" && x.kind === f.kind && x.track === f.track && x.assets > 0) : [];
const median = a => { const s = [...a].sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };

function metric(f, peers, key, title, lowerWord) {
  const box = el("div", "metric"), line = el("div", "row");
  line.append(el("span", "", title), el("span", "value", pct(f[key])));
  box.append(line);
  const values = peers.map(p => p[key]).filter(v => v !== null);
  if (f[key] === null || values.length < MIN_PEERS) {
    box.append(el("p", "meta", "אין מספיק נתונים להשוואה.")); return box;
  }
  const others = values.length - 1;
  const beaten = values.filter(v => lowerWord ? v > f[key] : v < f[key]).length;
  const min = Math.min(...values), max = Math.max(...values);
  const scale = el("div", "scale"), dot = el("span", "dot");
  dot.style.right = `${max === min ? 50 : 100 * (f[key] - min) / (max - min)}%`;
  scale.append(dot);
  box.append(scale, el("p", "meta", `${lowerWord || "גבוהה"} מ-${beaten} מתוך ${others} קופות אחרות. חציון המסלול: ${pct(median(values))}. טווח: ${pct(min)} עד ${pct(max)}.`));
  return box;
}

function showFund(f, focus) {
  const card = $("card"), peers = peersOf(f);
  card.replaceChildren(el("h3", "", f.name),
    el("p", "meta", [`קופה ${f.id}`, SOURCES[f.source], short(f.manager), f.kind, f.track].filter(Boolean).join(" · ")));
  if (f.population && f.population !== "כלל האוכלוסיה") card.append(el("p", "", `לא פתוחה לכולם: ${f.population}.`));
  if (f.source === "g") {
    card.append(metric(f, peers, "y3", "תשואה מצטברת, 3 שנים"), metric(f, peers, "y5", "תשואה מצטברת, 5 שנים"),
      metric(f, peers, "fee", "דמי ניהול ממוצעים מהצבירה", "נמוכים"), metric(f, peers, "std", "סטיית תקן (תנודתיות)", "נמוכה"));
  } else {
    card.append(el("p", "note", "במאגר הזה אין סיווג מסלולים, ולכן לא מוצגת השוואה."));
  }
  const dl = el("dl");
  const facts = [["תשואה בחודש", pct(f.month)], ["מתחילת השנה", pct(f.ytd)]];
  if (f.source !== "g") facts.push(["3 שנים", pct(f.y3)], ["5 שנים", pct(f.y5)], ["דמי ניהול מצבירה", pct(f.fee)]);
  facts.push(["דמי ניהול מהפקדה", pct(f.deposit_fee)], ["חשיפה למניות", pct(f.stocks, 1)], ["חשיפה לחו״ל", pct(f.foreign, 1)],
    ["חשיפה למט״ח", pct(f.currency, 1)], ["נכסים, מיליון ₪", f.assets === null ? "אין נתון" : num(f.assets, 0)]);
  for (const [k, v] of facts) { const d = el("div"); d.append(el("dt", "", k), el("dd", "", v)); dl.append(d); }
  card.append(dl, el("p", "note", `נכון ל-${month(funds.periods[f.source])}. דירוג עבר, לא המלצה.`));
  card.hidden = false;
  if (focus) { card.focus({ preventScroll: true }); card.scrollIntoView({ block: "start" }); }
}

function drawResults() {
  const words = norm($("query").value).split(" ").filter(Boolean);
  const list = $("results"); list.replaceChildren();
  if (!words.length) { $("count").textContent = `${funds.funds.length.toLocaleString("he-IL")} קופות, קרנות ומסלולים במאגר.`; return; }
  const hits = funds.funds.filter(f => words.every(w => f.search.includes(w)))
    .sort((a, b) => (String(b.id) === words[0]) - (String(a.id) === words[0]) || (b.assets || 0) - (a.assets || 0));
  $("count").textContent = !hits.length ? "לא נמצאה קופה. נסו מילה אחת או מספר קופה."
    : hits.length > MAX_RESULTS ? `${hits.length} תוצאות, מוצגות ${MAX_RESULTS} הגדולות.` : `${hits.length} תוצאות.`;
  for (const f of hits.slice(0, MAX_RESULTS)) {
    const li = el("li"), b = el("button"); b.type = "button";
    b.append(el("strong", "", f.name), el("span", "meta", `${f.id} · ${SOURCES[f.source]} · ${short(f.manager)}`));
    b.addEventListener("click", () => { history.replaceState(null, "", `#fund-${f.source}-${f.id}`); showFund(f, true); });
    li.append(b); list.append(li);
  }
}

function openFromHash() {
  const m = /^#fund-([gpi])-(\d{1,9})$/.exec(location.hash);
  const f = m && funds.funds.find(x => x.source === m[1] && x.id === Number(m[2]));
  if (f) showFund(f, true);
}

async function load(name) {
  const r = await fetch(`data/${name}.json`);
  if (!r.ok) throw new Error(`${name}: ${r.status}`);
  return r.json();
}

(async () => {
  try {
    [flows, funds] = await Promise.all([load("flows"), load("funds")]);
  } catch (e) {
    console.error(e);
    $("flows-lead").textContent = "הנתונים לא נטענו. רעננו את העמוד.";
    return;
  }
  for (const f of funds.funds) f.search = norm(`${f.id} ${f.name} ${f.manager} ${f.kind} ${f.track}`);
  for (const name of Object.keys(flows.products)) $("product").append(new Option(name, name));
  $("product").value = "קרנות השתלמות";
  $("product").addEventListener("change", drawFlows);
  $("range").addEventListener("change", drawFlows);
  $("query").addEventListener("input", drawResults);
  addEventListener("hashchange", openFromHash);
  drawFlows(); drawResults(); openFromHash();
})();
