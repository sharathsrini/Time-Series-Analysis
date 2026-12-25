// The three forecasters. No drawing code, so Node can test this file.
// The arithmetic follows lazyforecast/holtwinters.py line by line.

export const Z90 = 1.6448536269514722;
const GRID = [0, 0.2, 0.4, 0.6, 0.8, 1];
const ROUNDS = 12;

export function initialStates(y, m) {
  if (y.length < 2 * m) throw new Error(`need two full seasons (${2 * m} points), got ${y.length}`);
  let first = 0, second = 0;
  for (let i = 0; i < m; i++) { first += y[i]; second += y[i + m]; }
  const slope = (second / m - first / m) / m;
  const level = (first + second) / (2 * m) - slope * (m + 0.5);
  const season = [];
  for (let i = 0; i < m; i++) {
    season.push(((y[i] - level - slope * (i + 1)) + (y[i + m] - level - slope * (i + m + 1))) / 2);
  }
  return { level, slope, season };
}

export function run(y, m, alpha, beta, gamma, start) {
  let { level, slope } = start;
  const season = start.season.slice();
  let sse = 0;
  for (let t = 0; t < y.length; t++) {
    const k = t % m;
    const error = y[t] - (level + slope + season[k]);
    level = level + slope + alpha * error;
    slope = slope + alpha * beta * error;
    season[k] = season[k] + gamma * error;
    sse = sse + error * error;
  }
  return { sse, level, slope, season };
}

function triples(a, b, c) {
  const out = [];
  for (const i of a) for (const j of b) for (const k of c) out.push([i, j, k]);
  return out;
}

export function fit(y, m) {
  const start = initialStates(y, m);
  let points = triples(GRID, GRID, GRID), best = null, bestSse = Infinity, step = GRID[1];
  for (let round = 0; round <= ROUNDS; round++) {
    for (const p of points) {
      const { sse } = run(y, m, p[0], p[1], p[2] * (1 - p[0]), start);
      if (sse < bestSse) { best = p; bestSse = sse; }
    }
    step /= 2;
    points = triples(...best.map((v) => [-2, -1, 0, 1, 2].map((d) => Math.min(1, Math.max(0, v + d * step)))));
  }
  const [alpha, beta, share] = best;
  const gamma = share * (1 - alpha);
  const end = run(y, m, alpha, beta, gamma, start);
  const free = y.length - (m + 4);
  return { alpha, beta, gamma, ...end, sigma: free > 0 ? Math.sqrt(end.sse / free) : NaN, n: y.length };
}

function withRange(mean, sd) {
  return { mean, low: mean.map((v, i) => v - Z90 * sd[i]), high: mean.map((v, i) => v + Z90 * sd[i]) };
}

const steps = (n) => Array.from({ length: n }, (_, i) => i);
const rms = (v) => Math.sqrt(v.reduce((s, x) => s + x * x, 0) / v.length);

export function naive(y, horizon) {
  const sigma = rms(y.slice(1).map((v, i) => v - y[i]));
  return withRange(steps(horizon).map(() => y[y.length - 1]), steps(horizon).map((h) => sigma * Math.sqrt(h + 1)));
}

export function seasonalNaive(y, horizon, m) {
  const n = y.length;
  if (n < m) throw new Error(`need one full season (${m} points), got ${n}`);
  const sigma = n > m ? rms(y.slice(m).map((v, i) => v - y[i])) : NaN;
  return withRange(steps(horizon).map((h) => y[n - m + (h % m)]),
    steps(horizon).map((h) => sigma * Math.sqrt(Math.floor(h / m) + 1)));
}

export function holtWinters(y, horizon, m) {
  const s = fit(y, m);
  const mean = [], sd = [];
  let total = 1;
  for (let h = 1; h <= horizon; h++) {
    mean.push(s.level + h * s.slope + s.season[(s.n + h - 1) % m]);
    sd.push(s.sigma * Math.sqrt(total));
    const c = s.alpha * (1 + h * s.beta) + (h % m === 0 ? s.gamma : 0);
    total += c * c;
  }
  return withRange(mean, sd);
}

export function mae(truth, guess) {
  return truth.reduce((s, v, i) => s + Math.abs(v - guess[i]), 0) / truth.length;
}
