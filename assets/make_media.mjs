// Records assets/play.gif and playground/preview.png from the real page.
//   node assets/make_media.mjs     (needs playwright and ffmpeg)
import { execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { readFile, mkdtemp, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, extname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";
import data from "../playground/data.js";
import { makeGame } from "../playground/game.js";

const { chromium } = createRequire(import.meta.url)("playwright");
const here = dirname(fileURLToPath(import.meta.url)), root = join(here, "..", "playground");
const types = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css" };
const server = createServer(async (req, res) => {
  const path = req.url === "/" ? "/index.html" : req.url;
  try { res.writeHead(200, { "content-type": types[extname(path)] ?? "text/plain" }).end(await readFile(join(root, path))); }
  catch { res.end(); }
}).listen(0);
const browser = await chromium.launch();

// A sensible hand-drawn guess for round one: last year's shape, moved up to meet the line.
const { past, lazy } = makeGame(data, 1)[0];
const guess = lazy.mean.map((v, i) => v + 1.1 + (i % 3) * 0.2);
const low = Math.min(...past), high = Math.max(...past), pad = (high - low) * 0.22;

async function start(width, height, scale) {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: scale });
  await page.clock.install();
  await page.goto(`http://localhost:${server.address().port}/`);
  await page.evaluate(() => document.fonts.ready);
  const w = width - 380, h = height, left = 64, right = w - 28, top = 56, bottom = h - 48;
  const zone = left + (right - left) * 0.58, week = (right - zone) / 8;
  const point = (i) => [zone + (i + 0.5) * week, bottom - ((guess[i] - low + pad) / (high - low + 2 * pad)) * (bottom - top)];
  return { page, point };
}

{ // The GIF: 12 frames a second of page time.
  const { page, point } = await start(1180, 640, 1);
  const folder = await mkdtemp(join(tmpdir(), "gif-"));
  let n = 0;
  const frames = async (count) => {
    for (let i = 0; i < count; i++) {
      await page.clock.runFor(83);
      await writeFile(join(folder, `${String(n++).padStart(4, "0")}.png`), await page.screenshot());
    }
  };
  await frames(22);
  await page.mouse.move(...point(0)); await page.mouse.down(); await frames(2);
  for (let i = 1; i < 8; i++) {
    const [a, b] = [point(i - 1), point(i)];
    for (const u of [0.5, 1]) { await page.mouse.move(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u); await frames(1); }
  }
  await page.mouse.up(); await frames(8);
  await page.click("#main"); await frames(18); await frames(36);
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-framerate", "12", "-i", join(folder, "%04d.png"), "-vf",
    "scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=200:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
    join(here, "play.gif")]);
}
{ // The link preview: the end of round one, with a larger title.
  const { page, point } = await start(1280, 640, 1);
  await page.addStyleTag({ content: "h1{font-size:43px!important;letter-spacing:-1px!important}.lead{font-size:19px;margin-top:12px!important}.buttons,.small,.total,.round,#line{display:none!important}table{margin-top:26px!important}td:last-child{display:none}th,td{padding:12px 0!important;font-size:18px!important}caption{font-size:15px!important}" });
  await page.mouse.move(...point(0)); await page.mouse.down();
  for (let i = 1; i < 8; i++) await page.mouse.move(...point(i));
  await page.mouse.up();
  await page.evaluate(() => document.getElementById("main").click());
  await page.clock.runFor(2000);
  await page.screenshot({ path: join(root, "preview.png") });
}
await browser.close(); server.close();
