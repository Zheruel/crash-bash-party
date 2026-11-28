// TIE-BREAKER (Crate Crush level 0x20): a duel between the tied seats with the native spawns, Jungle's crate deck
// and no power-ups.  npx tsx scripts/test-crate-tie.ts
import { getGame } from '../shared/registry';
import { createWorld, roundOver, stepWorld } from '../shared/sim';
import { botInput } from '../shared/bots';
import { CT_TIE, CT_U } from '../shared/games/crateToss';

let checks = 0;
const ok = (name: string, cond: unknown) => { checks++; if (!cond) { console.error('FAIL:', name); process.exit(1); } };
const game = getGame('crateToss')!;

const run = (seed: number) => {
  const w = createWorld(game, [1, 3].map((slot) => ({ slot, name: 'B' + slot, bot: true, char: slot, level: 1 })), [], seed, CT_TIE.id);
  const start = w.bodies.filter((b) => b.kind === 'player').map((b) => [b.slot, Math.round(b.x / CT_U), Math.round(-b.z / CT_U)]);
  const kinds = new Set<string>();
  while (!roundOver(game, w)) {
    stepWorld(w, game, [0, 1, 2, 3].map((slot) => botInput(game, w, slot)));
    for (const b of w.bodies) kinds.add(b.kind);
  }
  return { w, start, kinds };
};

const a = run(7), b = run(7);
ok('variant is the TIE-BREAKER', a.w.data.variant === 'tie');
ok('only the tied seats play, at the native rules-screen spots in seat order',
  JSON.stringify(a.start) === JSON.stringify([[1, -1546, -9], [3, 1543, 20]]));
ok('empty seats rank last', JSON.stringify(game.placements(a.w).slice(2).sort()) === JSON.stringify([0, 2]));
ok('a participant wins or the duel draws', [1, 3].includes(game.placements(a.w)[0]));
ok('no power-ups drop (FUN_800b7358 levels 1-2 only)', !['boots', 'potion', 'mask', 'weight'].some((k) => a.kinds.has(k)));
ok('deterministic', JSON.stringify(a.w) === JSON.stringify(b.w));
console.log(`PASS crate tie-breaker (${checks} checks), ${a.w.tick} ticks, placements ${game.placements(a.w)}`);
