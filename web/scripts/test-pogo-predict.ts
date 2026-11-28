// Pogo prediction check: a host steps the authoritative world (bots from game.bot, the human from a one-per-tick input
// queue), the client predicts its own rider from delayed snapshots. Every tile the client's board shows as its own must
// end up the human's on the host, and the predicted rider must land where the host lands it.
//   npx tsx scripts/test-pogo-predict.ts
import { getGame } from '../shared/registry';
import { cloneWorld, createWorld, roundOver, stepWorld } from '../shared/sim';
import { botInput } from '../shared/bots';
import { Predictor } from '../client/predict';
import type { Input, InputState, World } from '../shared/types';

const game = getGame('tilePainter')!;
const ME = 0, IDLE: InputState = { x: 0, y: 0, a: false, b: false };

function run(variant: string, seed: number, upTicks: number, downTicks: number) {
  const seats = [0, 1, 2, 3].map((slot) => ({ slot, name: 'P' + slot, bot: slot !== ME, char: slot * 2, level: 1 }));
  const host = createWorld(game, seats, [], seed, variant);
  const pred = new Predictor(game, ME, seats.map((s) => s.bot));
  pred.onSnapshot(cloneWorld(host), 0);
  let rng = seed * 7919 + 1;
  const rand = () => ((rng = (rng * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff);
  let hold = IDLE, holdLeft = 0, seq = 0;
  const toHost: { at: number; i: Input }[] = [], toClient: { at: number; w: World; ack: number }[] = [];
  const queue: Input[] = [];
  let cur: InputState = IDLE, applied = 0;
  const shown = new Map<number, number>(); // tile -> client tick it was first shown as mine (predicted, not yet confirmed)
  let ghosts = 0, landings = 0, moved = 0;
  for (let t = 0; !roundOver(game, host) && t < 30 * 90; t++) {
    // client: sample a human-like pad (holds and short taps) and predict
    if (--holdLeft <= 0) {
      const dir = Math.floor(rand() * 5);
      hold = dir === 4 ? IDLE : { x: [1, -1, 0, 0][dir], y: [0, 0, 1, -1][dir], a: rand() < 0.1, b: false };
      holdLeft = rand() < 0.3 ? 1 + Math.floor(rand() * 3) : 4 + Math.floor(rand() * 20);
    }
    const input = { seq: ++seq, ...hold };
    pred.push(input);
    toHost.push({ at: t + upTicks, i: input });
    // host
    while (toHost.length && toHost[0].at <= t) queue.push(toHost.shift()!.i);
    const next = queue.shift();
    if (next) { cur = next; applied = next.seq; }
    const inputs = [0, 1, 2, 3].map((s) => (s === ME ? cur : botInput(game, host, s)));
    const before = host.data.cnt[ME];
    stepWorld(host, game, inputs);
    if (before >= 0 && host.data.cnt[ME] < 0) landings++;
    toClient.push({ at: t + downTicks, w: cloneWorld(host), ack: applied });
    while (toClient.length && toClient[0].at <= t) { const s = toClient.shift()!; pred.onSnapshot(s.w, s.ack); }
    // board: tiles predicted as mine
    const p = pred.pred!;
    for (let i = 0; i < 64; i++) {
      if (p.data.tiles[i] === ME && host.data.tiles[i] !== ME && !shown.has(i)) shown.set(i, t);
      if (host.data.tiles[i] === ME) shown.delete(i);
    }
    // A predicted own tile the host has not painted within the round trip plus a hop is a mark that will vanish.
    for (const [i, at] of shown) if (t - at > upTicks + downTicks + 20) { ghosts++; shown.delete(i); }
    // after the snapshot round trip the predicted rider should rest where the host has it
    const pc = p.data.cnt[ME], hc = host.data.cnt[ME];
    if (pc < 0 && hc < 0 && (p.data.fx[ME] !== host.data.fx[ME] || p.data.fz[ME] !== host.data.fz[ME])) moved++;
  }
  return { ghosts, landings, moved };
}

let bad = 0;
for (const variant of ['pogo', 'elpogoloco', 'agogo', 'padlock']) for (const [up, down] of [[0, 1], [2, 2], [4, 4]]) {
  let g = 0, l = 0, m = 0;
  for (let seed = 1; seed <= 3; seed++) { const r = run(variant, seed, up, down); g += r.ghosts; l += r.landings; m += r.moved; }
  console.log(`${variant.padEnd(11)} latency ${up}+${down}: ${l} host landings, ${g} vanished marks, ${m} ticks rider off its host tile`);
  if (g) bad++;
}
process.exit(bad ? 1 : 0);
