// Drawing and controls. The forecasts are in forecast.js, the rules in game.js.
import data from "./data.js";
import { AHEAD, PAST, SEASON, makeGame, score, explain, format, tally } from "./game.js";

const C = { head: "#f1f3f7", text: "#c5ccd8", quiet: "#8b94a5", grid: "#1a212c", zone: "#141b26", blue: "#6ea0ff", amber: "#ffb400" };
const WEEKS = Array.from({ length: AHEAD }, (_, i) => i);
const $ = (id) => document.getElementById(id);
const canvas = $("chart"), ctx = canvas.getContext("2d");
const still = matchMedia("(prefers-reduced-motion: reduce)");

let seed = Number(new URLSearchParams(location.search).get("seed")) || 1;
let game, at, drawn, results, result, touched, week, peek = false, showRange = true;
let revealed = 0, view, drag = null, box = {}, clock = 0;

const round = () => game[at];
const drawnCount = () => drawn.filter((v) => v !== null).length;

function newGame() {
  game = makeGame(data, seed);
  at = 0; results = [];
  startRound("Drag across the lit area on the right to draw the next eight weeks.");
}

function startRound(message) {
  drawn = WEEKS.map(() => null);
  result = null; revealed = 0; week = 0; touched = false; drag = null;
  view = limits(round().past);
  say(message, "open");
  update();
}

// The first view uses the past only, so the axis gives nothing away.
function limits(values) {
  const low = Math.min(...values), high = Math.max(...values), pad = (high - low) * 0.22;
  return { low: low - pad, high: high + pad };
}

function say(message, mood) {
  $("line").textContent = message;
  $("line").className = `line ${mood}`;
}

function check() {
  const missing = AHEAD - drawnCount();
  if (missing) {
    say(`Not yet: ${missing === AHEAD ? "draw the eight weeks" : `${missing} of the eight weeks ${missing === 1 ? "is" : "are"} still empty`}. Drag across the whole lit area.`, "bad");
    return;
  }
  const r = round();
  result = score(r, drawn);
  results.push({ ...result, counts: r.counts });
  const seen = [r.past, r.truth, drawn, r.lazy.mean, r.hw.low, r.hw.high].flat();
  const goal = limits(seen), from = { ...view }, begin = performance.now(), time = still.matches ? 0 : 1400;
  const step = (now) => {
    if (!result) return;
    const p = time ? Math.min(1, Math.max(0, (now - begin) / time)) : 1, ease = 1 - (1 - p) ** 3;
    revealed = p;
    view = { low: from.low + (goal.low - from.low) * ease, high: from.high + (goal.high - from.high) * ease };
    paint();
    if (p < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
  const last = at === game.length - 1;
  const t = tally(results);
  const ending = last ? ` Game over: you beat last year's copy in ${t.youBeatLazy} of ${t.counted} rounds that count. Holt-Winters did in ${t.hwBeatLazy}.` : "";
  say(explain(r, result) + ending, !r.counts ? "bad" : result.beatLazy ? "good" : "bad");
  update();
}

function next() {
  if (at === game.length - 1) { seed += 1; newGame(); return; }
  at += 1;
  startRound(`Round ${at + 1}: ${round().title}. Draw the next eight weeks.`);
}

function act() { if (result) next(); else check(); }

function update() {
  const r = round();
  $("title").textContent = `${r.title}`;
  $("about").textContent = `Round ${at + 1} of ${game.length}. ${r.about}`;
  $("dots").replaceChildren(...game.map((_, i) => {
    const li = document.createElement("li"), done = results[i];
    li.className = done ? (!done.counts ? "off" : done.beatLazy ? "win" : "loss") : i === at ? "now" : "";
    li.setAttribute("aria-label", `Round ${i + 1}: ${done ? (!done.counts ? "does not count" : done.beatLazy ? "you beat last year" : "last year beat you") : i === at ? "now" : "to come"}`);
    return li;
  }));
  $("main").textContent = !result ? "Check my forecast" : at === game.length - 1 ? "Play five new rounds" : "Next round";
  $("clear").disabled = Boolean(result) || drawnCount() === 0;
  $("peek").disabled = Boolean(result);
  $("peek").setAttribute("aria-pressed", String(peek));
  $("range").setAttribute("aria-pressed", String(showRange));
  const t = tally(results);
  for (const who of ["you", "lazy", "hw"]) {
    const row = $(`row-${who}`), cells = row.querySelectorAll("td");
    cells[0].textContent = result ? `${format(result.error[who], r.digits)} ${r.unit}` : "–";
    cells[1].textContent = `${t.wins[who]} won`;
    row.className = result && r.counts && result.winner === who ? "best" : "";
  }
  $("total").textContent = t.counted ? `You beat last year in ${t.youBeatLazy} of ${t.counted}.` : "No rounds counted yet.";
  paint();
}

// ---- geometry: two years on the left, eight wide weeks on the right ----

function resize() {
  const dpr = devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
  canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const phone = w < 600;
  box = { w, h, phone, left: phone ? 40 : 64, right: w - (phone ? 10 : 28), top: phone ? 30 : 56, bottom: h - (phone ? 26 : 48) };
  box.zone = box.left + (box.right - box.left) * (phone ? 0.5 : 0.58);
  box.week = (box.right - box.zone) / AHEAD;
  paint();
}
const xPast = (i) => box.left + ((i + 0.5) / PAST) * (box.zone - box.left);
const xNext = (i) => box.zone + (i + 0.5) * box.week;
const yOf = (v) => box.bottom - ((v - view.low) / (view.high - view.low)) * (box.bottom - box.top);
const valueAt = (y) => view.low + ((box.bottom - Math.min(box.bottom, Math.max(box.top, y))) / (box.bottom - box.top)) * (view.high - view.low);

// ---- painting ----

function line(points, colour, width, dash = []) {
  if (!points.length) return;
  ctx.beginPath();
  points.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
  ctx.strokeStyle = colour; ctx.lineWidth = width; ctx.setLineDash(dash);
  ctx.lineJoin = "round"; ctx.lineCap = "round"; ctx.stroke(); ctx.setLineDash([]);
}
function dot(x, y, r, colour) { ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = colour; ctx.fill(); }
function label(text, x, y, colour, align = "left", font = `600 ${box.phone ? 11 : 13}px "Nunito Sans", sans-serif`) {
  ctx.font = font; ctx.textAlign = align; ctx.fillStyle = colour; ctx.fillText(text, x, y);
}
function ticks() {
  const span = view.high - view.low, raw = span / 5, size = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((k) => k * size).find((s) => s >= raw), out = [];
  for (let v = Math.ceil(view.low / step) * step; v <= view.high; v += step) out.push(v || 0); // || 0 turns -0 into 0
  return { out, digits: Math.max(0, -Math.floor(Math.log10(step))) };
}

function paint() {
  if (!box.w || !game) return;
  const r = round(), { left, right, top, bottom, zone, phone } = box;
  ctx.clearRect(0, 0, box.w, box.h);
  ctx.fillStyle = C.zone; ctx.fillRect(zone, top, right - zone, bottom - top);
  const { out, digits } = ticks();
  for (const v of out) {
    line([[left, yOf(v)], [right, yOf(v)]], C.grid, 1);
    const text = !phone || v < 10000 ? format(v, digits) : `${format(v / 1000, v % 1000 ? 1 : 0)}k`;
    label(text, left - 6, yOf(v) + 4, C.quiet, "right", `${phone ? 10 : 12}px "JetBrains Mono", monospace`);
  }
  const foot = bottom + (phone ? 16 : 24), middle = (zone + right) / 2;
  label(phone ? "2 yr ago" : "2 years ago", left, foot, C.quiet);
  label(phone ? "1 yr ago" : "1 year ago", xPast(SEASON), foot, C.quiet, phone ? "left" : "center");
  label(phone ? "next 8 weeks" : "next 8 weeks, drawn wider", middle, foot, C.head, "center");
  label(r.title, left, phone ? 18 : 32, C.head, "left", `800 ${phone ? 13 : 18}px "Nunito Sans", sans-serif`);
  if (!phone) label(r.unit, left, 49, C.quiet);
  if (!result && !drawnCount()) label("Draw here", middle, top + (phone ? 18 : 28), C.amber, "center", `800 ${phone ? 14 : 18}px "Nunito Sans", sans-serif`);

  const now = [xPast(PAST - 1), yOf(r.past[PAST - 1])];
  line(r.past.map((v, i) => [xPast(i), yOf(v)]), C.head, phone ? 1.3 : 1.8);
  dot(...now, 3.5, C.head);

  if (peek || result) line(WEEKS.map((i) => [xNext(i), yOf(r.lazy.mean[i])]), C.quiet, 2.5, [7, 6]);
  if (result && showRange) {
    ctx.beginPath();
    WEEKS.forEach((i) => ctx.lineTo(xNext(i), yOf(r.hw.high[i])));
    WEEKS.slice().reverse().forEach((i) => ctx.lineTo(xNext(i), yOf(r.hw.low[i])));
    ctx.fillStyle = "rgba(110,160,255,.17)"; ctx.fill();
  }
  if (result) line(WEEKS.map((i) => [xNext(i), yOf(r.hw.mean[i])]), C.blue, 2.5);

  const mine = WEEKS.filter((i) => drawn[i] !== null).map((i) => [xNext(i), yOf(drawn[i])]);
  if (drawn[0] !== null) mine.unshift(now);
  line(mine, C.amber, 3);
  WEEKS.forEach((i) => { if (drawn[i] !== null) dot(xNext(i), yOf(drawn[i]), phone ? 3.5 : 4.5, C.amber); });
  if (document.activeElement === canvas && !result && touched) {
    line([[xNext(week), top], [xNext(week), bottom]], "rgba(255,180,0,.35)", 1);
  }

  if (result) {
    const reach = xPast(PAST - 1) + (right - xPast(PAST - 1)) * revealed;
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, reach, box.h); ctx.clip();
    line([now, ...WEEKS.map((i) => [xNext(i), yOf(r.truth[i])])], "#ffffff", 3);
    WEEKS.forEach((i) => dot(xNext(i), yOf(r.truth[i]), 3.5, "#ffffff"));
    ctx.restore();
    if (r.jump && revealed === 1) {
      const x = zone + (r.jump.week - 1) * box.week;
      line([[x, top], [x, bottom]], "#ff6a5e", 1.5, [4, 4]);
      label("sudden change", Math.min(x + 6, right - (phone ? 84 : 98)), top + 16, "#ff6a5e");
    }
  }
  if (!result && !touched) hint(now);
}

// Until the first touch, a dot shows the gesture without suggesting an answer.
function hint(now) {
  const p = still.matches ? 1 : (clock % 2600) / 2000, middle = (box.top + box.bottom) / 2;
  const path = [];
  for (let k = 0; k <= 40 * Math.min(1, p); k++) {
    const u = k / 40;
    path.push([xNext(0) + u * (AHEAD - 1) * box.week, middle + Math.sin(u * 9) * box.week * 0.35]);
  }
  ctx.globalAlpha = p > 1 && !still.matches ? Math.max(0, 1 - (p - 1) * 3.3) : 0.75;
  line(path, C.amber, 2, [2, 7]);
  if (path.length) { const [x, y] = path[path.length - 1]; dot(x, y, 9, "rgba(255,180,0,.3)"); dot(x, y, 5, C.amber); }
  ctx.globalAlpha = 1;
}
function tick(now) {
  clock = now;
  if (!touched && !result && !still.matches) paint();
  requestAnimationFrame(tick);
}

// ---- input ----

function put(i, value) { drawn[i] = value; week = i; }

function drawTo(x, y) {
  const spot = Math.min(AHEAD - 1, Math.max(0, Math.floor((x - box.zone) / box.week)));
  if (drag && drag.week !== spot) {
    // Fill the weeks a fast finger skipped.
    const dir = Math.sign(spot - drag.week), gap = Math.abs(spot - drag.week);
    for (let k = 1; k < gap; k++) put(drag.week + dir * k, valueAt(drag.y + ((y - drag.y) * k) / gap));
  }
  put(spot, valueAt(y));
  drag = { week: spot, y };
}

function progress() {
  const n = drawnCount();
  say(n < AHEAD ? `${n} of 8 weeks drawn. Keep dragging to the right edge.` : "All eight weeks drawn. Change any of them, or check your forecast.", "open");
}

canvas.addEventListener("pointerdown", (e) => {
  if (result) { say("This round is finished. Press the yellow button to go on.", "open"); return; }
  if (e.offsetX < box.zone - box.week / 2) { say("That part has already happened. Draw in the lit area on the right.", "bad"); return; }
  canvas.setPointerCapture(e.pointerId);
  touched = true; drag = null;
  drawTo(e.offsetX, e.offsetY); progress(); update();
});
canvas.addEventListener("pointermove", (e) => { if (drag) { drawTo(e.offsetX, e.offsetY); progress(); update(); } });
for (const type of ["pointerup", "pointercancel"]) canvas.addEventListener(type, () => { drag = null; });

canvas.addEventListener("keydown", (e) => {
  if (e.key === "Enter") { e.preventDefault(); act(); return; }
  if (result || !["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)) return;
  e.preventDefault();
  const r = round(), carry = () => drawn[week] ?? (week ? drawn[week - 1] : null) ?? r.past[PAST - 1];
  if (!touched) { touched = true; put(0, carry()); }
  else if (e.key === "ArrowLeft") week = Math.max(0, week - 1);
  else if (e.key === "ArrowRight") { week = Math.min(AHEAD - 1, week + 1); put(week, carry()); }
  if (e.key === "ArrowUp" || e.key === "ArrowDown") {
    const move = (view.high - view.low) * (e.shiftKey ? 0.1 : 0.02) * (e.key === "ArrowUp" ? 1 : -1);
    put(week, Math.min(view.high, Math.max(view.low, carry() + move)));
  }
  const value = drawn[week];
  say(`Week ${week + 1}: ${value === null ? "empty" : `${format(value, r.digits)} ${r.unit}`}. ${drawnCount()} of 8 drawn.`, "open");
  update();
});
canvas.addEventListener("focus", paint);
canvas.addEventListener("blur", paint);

$("main").addEventListener("click", act);
$("clear").addEventListener("click", () => { drawn = WEEKS.map(() => null); week = 0; touched = false; say("Cleared. Draw the eight weeks again.", "open"); update(); });
$("peek").addEventListener("click", () => {
  peek = !peek;
  say(peek ? "The dashed line is the same eight weeks one year ago. That is the whole lazy forecast." : "Last year is hidden again.", "open");
  update();
});
$("range").addEventListener("click", () => {
  showRange = !showRange;
  const when = result ? "" : " You will see it after you check a forecast.";
  say(showRange ? `The blue band is where Holt-Winters expects 9 weeks in 10 to land. In our tests fewer did.${when}` : "The blue band is off.", "open");
  update();
});
$("again").addEventListener("click", () => { seed += 1; newGame(); });

newGame();
new ResizeObserver(resize).observe(canvas);
document.fonts?.ready.then(paint);
requestAnimationFrame(tick);
