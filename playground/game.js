// The rules of the game: which weeks come up, what counts, and what to say.
// No drawing code. Everything here can run in Node.
import { holtWinters, seasonalNaive, mae } from "./forecast.js";

export const PAST = 104, AHEAD = 8, SEASON = 52;

// A small seeded generator (mulberry32), so a game can be replayed.
export function random(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const pick = (rng, n) => Math.floor(rng() * n);

// Start dates are drawn at random, not chosen to make a point.
export function makeGame(data, seed) {
  const rng = random(seed);
  const real = (key) => {
    const s = data.real[key];
    const at = pick(rng, s.values.length - PAST - AHEAD + 1);
    const y = s.values.slice(at, at + PAST + AHEAD);
    const day = new Date(Date.parse(s.start) + (at + PAST) * 7 * 864e5);
    const from = day.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
    return round(key, s, y, `Real data. The forecast starts in the week of ${from}.`, null);
  };
  const made = (key) => {
    const s = data.simulated, one = s[key][pick(rng, s[key].length)];
    return round(key, s, one.values, "Made-up data from a formula plus random noise.", one.jump ?? null);
  };
  const last = [() => real("births"), () => made("calm"), () => made("jump")];
  for (let i = last.length - 1; i > 0; i--) {
    const j = pick(rng, i + 1);
    [last[i], last[j]] = [last[j], last[i]];
  }
  return [real("co2"), real("seattle"), ...last.map((f) => f())];
}

function round(key, s, y, about, jump) {
  const past = y.slice(0, PAST), truth = y.slice(PAST);
  return {
    key, title: s.title, unit: s.unit, digits: s.digits, about, jump, floor: s.floor, past, truth, counts: jump === null,
    lazy: seasonalNaive(past, AHEAD, SEASON), hw: holtWinters(past, AHEAD, SEASON),
  };
}

export function score(round, drawn) {
  if (drawn.length !== AHEAD || drawn.some((v) => !Number.isFinite(v))) throw new Error("draw all eight weeks first");
  const error = { you: mae(round.truth, drawn), lazy: mae(round.truth, round.lazy.mean), hw: mae(round.truth, round.hw.mean) };
  const winner = Object.keys(error).reduce((a, b) => (error[b] < error[a] ? b : a));
  return { error, winner, beatLazy: error.you < error.lazy };
}

export function format(value, digits) {
  return value.toLocaleString("en-GB", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

// One line on what just happened, starting with all three errors.
export function explain(round, result) {
  const say = (v) => format(v, round.digits), { you, lazy, hw } = result.error;
  const errors = `You missed by ${say(you)} ${round.unit} a week, last year's copy by ${say(lazy)}, Holt-Winters by ${say(hw)}.`;
  if (round.jump) {
    const { week, size } = round.jump;
    return `${errors} In week ${week} the level ${size < 0 ? "dropped" : "jumped"} by ${say(Math.abs(size))}. `
      + "That was a random draw. Nobody could see it coming, so this round does not count.";
  }
  if (result.winner === "lazy") return `${errors} Copying last year beat both you and the model.`;
  return `${errors} ` + {
    co2: "The line keeps rising, so last year's copy starts a year behind.",
    seattle: "The season is clear, but single weeks still wander.",
    births: "The level drifts from year to year, so last year's copy can start too high or too low.",
    calm: round.floor && `Even someone who knew the formula would miss by about ${say(round.floor)}, because of the noise.`,
  }[round.key];
}

export function tally(results) {
  const counted = results.filter((r) => r.counts);
  return {
    counted: counted.length,
    wins: Object.fromEntries(["you", "lazy", "hw"].map((k) => [k, counted.filter((r) => r.winner === k).length])),
    youBeatLazy: counted.filter((r) => r.error.you < r.error.lazy).length,
    hwBeatLazy: counted.filter((r) => r.error.hw < r.error.lazy).length,
  };
}
