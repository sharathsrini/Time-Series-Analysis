// Runs the page's own modules and prints what they say, for test_browser.py.
import { readFileSync } from "node:fs";
import * as f from "../playground/forecast.js";
import * as g from "../playground/game.js";
import data from "../playground/data.js";

const { windows, seeds } = JSON.parse(readFileSync(0, "utf8"));
const games = seeds.map((s) => g.makeGame(data, s));
console.log(JSON.stringify({
  windows: windows.map((y) => ({
    fit: f.fit(y, 52), naive: f.naive(y, 60), "seasonal naive": f.seasonalNaive(y, 60, 52), "Holt-Winters": f.holtWinters(y, 60, 52),
  })),
  random: seeds.map((s) => { const r = g.random(s); return [r(), r(), r()]; }),
  games: games.map((rounds) => rounds.map((r) => {
    const drawn = r.truth.map((v) => v + 1), result = g.score(r, drawn);
    return { key: r.key, counts: r.counts, jump: r.jump, past: r.past, truth: r.truth, lazy: r.lazy.mean, hw: r.hw.mean, result, line: g.explain(r, result) };
  })),
  tallies: games.map((rounds) => g.tally(rounds.map((r) => ({ ...g.score(r, r.truth), counts: r.counts })))),
  refused: (() => { try { g.score(games[0][0], [1, 2, null, 4, 5, 6, 7, 8]); return ""; } catch (e) { return e.message; } })(),
}));
