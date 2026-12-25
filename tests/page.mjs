// Opens the page in Chrome at two sizes and presses every control.
//   node tests/page.mjs [folder for screenshots]
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { readFile, mkdir } from "node:fs/promises";
import { extname, join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const { chromium } = createRequire(import.meta.url)("playwright");
const root = join(dirname(fileURLToPath(import.meta.url)), "..", "playground");
const shots = process.argv[2];
if (shots) await mkdir(shots, { recursive: true });
const types = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".png": "image/png" };
const server = createServer(async (req, res) => {
  const path = new URL(req.url, "http://x").pathname;
  try {
    const body = await readFile(join(root, path === "/" ? "index.html" : path));
    res.writeHead(200, { "content-type": types[extname(path === "/" ? ".html" : path)] ?? "text/html" }).end(body);
  } catch { res.writeHead(404).end(); }
}).listen(0);
const home = `http://localhost:${server.address().port}/`;
const browser = await chromium.launch();

async function open(options, query = "") {
  const context = await browser.newContext(options), page = await context.newPage();
  const problems = [], outside = new Set();
  page.on("console", (m) => { if (["error", "warning"].includes(m.type())) problems.push(m.text()); });
  page.on("pageerror", (e) => problems.push(String(e)));
  page.on("request", (r) => { const h = new URL(r.url()).host; if (!home.includes(h)) outside.add(h); });
  await page.goto(home + query);
  await page.waitForTimeout(600);
  return { context, page, problems, outside };
}
const text = (page, id) => page.locator(`#${id}`).innerText();
const shoot = async (page, name) => shots && page.screenshot({ path: join(shots, `${name}.png`) });

// Where the eight weeks are, using the same split as app.js.
async function zone(page) {
  const b = await page.locator("#chart").boundingBox(), phone = b.width < 600;
  const left = b.x + (phone ? 40 : 64), right = b.x + b.width - (phone ? 10 : 28);
  return { start: left + (right - left) * (phone ? 0.5 : 0.58), end: right, mid: b.y + b.height / 2, b };
}
async function draw(page) {
  const z = await zone(page);
  await page.mouse.move(z.start + 3, z.mid);
  await page.mouse.down();
  for (let i = 1; i <= 6; i++) await page.mouse.move(z.start + ((z.end - z.start - 4) * i) / 6, z.mid - 12 * i);
  await page.mouse.up();
}

for (const [name, options] of [
  ["phone", { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }],
  ["desktop", { viewport: { width: 1360, height: 820 } }],
]) {
  const { context, page, problems, outside } = await open(options);
  await shoot(page, `${name}-1-open`);
  const wide = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  assert.ok(wide <= 0, `${name}: scrolls sideways by ${wide}px`);
  for (const b of await page.locator("button").all()) {
    const { height } = await b.boundingBox();
    assert.ok(height >= 44, `${name}: a button is only ${height}px high`);
  }

  await page.click("#main");
  assert.match(await text(page, "line"), /Not yet: draw the eight weeks/);
  const z = await zone(page);
  await page.mouse.click(z.b.x + 100, z.mid);
  assert.match(await text(page, "line"), /already happened/);
  await page.click("#peek");
  assert.match(await text(page, "line"), /whole lazy forecast/);
  await shoot(page, `${name}-2-peek`);
  await page.click("#peek");
  await draw(page);
  assert.match(await text(page, "line"), /All eight weeks drawn/);
  await page.click("#clear");
  assert.match(await text(page, "line"), /Cleared/);

  for (let round = 1; round <= 5; round++) {
    await draw(page);
    await shoot(page, `${name}-3-drawn-${round}`);
    await page.click("#main");
    await page.waitForTimeout(1600);
    await shoot(page, `${name}-4-round-${round}`);
    for (const who of ["you", "lazy", "hw"]) {
      assert.match(await page.locator(`#row-${who} td`).first().innerText(), /^[\d,.]+ \S+/, `round ${round}: ${who} has an error`);
    }
    assert.match(await text(page, "line"), /^You missed by .* Holt-Winters by [\d,.]+/);
    if (round === 1) {
      await page.click("#range"); assert.match(await text(page, "line"), /band is off/);
      await page.click("#range"); assert.match(await text(page, "line"), /9 weeks in 10/);
    }
    if (round < 5) await page.click("#main");
  }
  assert.match(await text(page, "line"), /Game over: .* of 4 rounds that count/);
  assert.equal(await page.locator("#dots li.off").count(), 1, "exactly one round does not count");
  await page.click("#main");
  assert.match(await text(page, "about"), /Round 1 of 5/);
  await page.click("#again");
  assert.match(await text(page, "about"), /Round 1 of 5/);

  if (name === "phone") {
    await page.mouse.wheel(0, 0);
    await page.evaluate(() => scrollTo(0, document.body.scrollHeight));
    await page.waitForTimeout(100);
    const top = (await page.locator(".stage").boundingBox()).y;
    assert.ok(Math.abs(top) < 1, "the chart stays at the top while the controls scroll");
    await shoot(page, "phone-5-scrolled");
    await page.evaluate(() => scrollTo(0, 0));
    const t = await zone(page), cdp = await context.newCDPSession(page);
    const touch = (type, x, y) => cdp.send("Input.dispatchTouchEvent", { type, touchPoints: type === "touchEnd" ? [] : [{ x, y }] });
    await touch("touchStart", t.start + 4, t.mid);
    for (let i = 1; i <= 8; i++) await touch("touchMove", t.start + ((t.end - t.start - 4) * i) / 8, t.mid + 5 * i);
    await touch("touchEnd");
    assert.match(await text(page, "line"), /All eight weeks drawn/, "touch draws");
  }
  assert.deepEqual(problems, [], `${name}: console`);
  assert.deepEqual([...outside].filter((h) => !/^fonts\.(googleapis|gstatic)\.com$/.test(h)), [], "only the fonts leave the page");
  await context.close();
}

// Keyboard alone, with reduced motion: the page must hold still.
{
  const { context, page, problems } = await open({ viewport: { width: 1360, height: 820 }, reducedMotion: "reduce" }, "?seed=7");
  const one = await page.locator("#chart").screenshot();
  await page.waitForTimeout(500);
  assert.ok(one.equals(await page.locator("#chart").screenshot()), "nothing moves with reduced motion");
  await page.keyboard.press("Tab");
  for (let i = 0; i < 8; i++) { await page.keyboard.press("ArrowRight"); await page.keyboard.press("ArrowUp"); }
  assert.match(await text(page, "line"), /Week 8: .* 8 of 8 drawn/);
  await shoot(page, "keyboard");
  await page.keyboard.press("Enter");
  assert.match(await page.locator("#row-you td").first().innerText(), /^[\d,.]+ ppm/);
  await page.keyboard.press("Enter");
  assert.match(await text(page, "about"), /Round 2 of 5/);
  assert.deepEqual(problems, [], "keyboard: console");
  await context.close();
}
// And without it, something moves before anyone touches the page.
{
  const { context, page } = await open({ viewport: { width: 1360, height: 820 } });
  const one = await page.locator("#chart").screenshot();
  await page.waitForTimeout(300);
  assert.ok(!one.equals(await page.locator("#chart").screenshot()), "something is moving when the page opens");
  await context.close();
}
await browser.close();
server.close();
console.log("page: phone, desktop, touch, keyboard and reduced motion all pass");
