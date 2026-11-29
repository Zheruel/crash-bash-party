// Run with tsx scripts/test-lead-taunts.ts.
import assert from 'node:assert/strict';
import { LeadLineDeck, leadLines, RoundTaunts } from '../shared/leadTaunts';
import { getGame } from '../shared/registry';
import { createWorld } from '../shared/sim';
import { FAST_TIMING, Party } from '../shared/party';
import type { GameEvent, World } from '../shared/types';
import type { S2C } from '../shared/protocol';

const slots = [0, 1, 2, 3];
const players = slots.map(slot => ({ slot, name: String(slot), bot: true }));
const game = getGame('ringDing')!;
const w = createWorld(game, players, [], 77);
const taunts = new RoundTaunts(slots);
const probe = (time: number, scores: number[]) => {
  w.time = time;
  w.data.score = scores;
  return taunts.update(game.id, w, 90);
};
assert.equal(probe(3, [0, 8, 0, 0]), undefined);
assert.equal(probe(8, [0, 8, 8, 0]), undefined);
assert.equal(probe(11, [0, 8, 7, 0]), undefined);
assert.equal(probe(12, [0, 12, 7, 0]), undefined);
assert.equal(probe(13, [0, 12, 12, 0]), undefined);
assert.equal(probe(14, [0, 18, 12, 0]), undefined);
assert.equal(probe(16, [0, 18, 12, 0]), 1);
assert.equal(probe(25, [0, 18, 32, 0]), undefined);
assert.equal(probe(34, [0, 18, 32, 0]), undefined);
assert.equal(probe(37, [0, 18, 32, 0]), 2);
assert.equal(probe(56, [0, 50, 32, 0]), undefined);
assert.equal(probe(60, [0, 50, 32, 0]), undefined);
assert.equal(probe(79, [0, 50, 32, 62]), undefined);
assert.equal(probe(82, [0, 50, 32, 62]), undefined);

const polar = createWorld(getGame('pushOff')!, players, [], 77);
const pushes = new RoundTaunts(slots);
const ko = (id: number, tick: number, victim: number): GameEvent =>
  ({ k: 'ko', t: tick, id, s: victim, o: 3, x: 0, z: 0, v: 1 });
for (let tick = 1; tick <= 420; tick++) {
  polar.tick = tick;
  polar.time = tick / 30;
  if (tick === 220 || tick === 330) {
    const victim = tick === 220 ? 0 : 1;
    polar.ev.push(ko(victim + 1, tick - 1, victim));
    polar.data.elim[victim] = tick;
  }
  assert.equal(pushes.update('pushOff', polar, 90), tick === 390 ? 3 : undefined);
}

const deck = new LeadLineDeck();
for (const [character, lines] of Object.entries(leadLines)) {
  let previous = -1;
  for (let cycle = 0; cycle < 3; cycle++) {
    const takes = lines.map(() => deck.draw(character));
    assert.notEqual(takes[0], previous);
    assert.deepEqual([...new Set(takes)].sort(), lines.map((_, i) => i).sort());
    previous = takes.at(-1)!;
  }
}

// A human and a CPU take turns running away with the same match. Both peers receive the same take.
const fixture = { ...game, step(world: World) { world.data.score = world.time < 18 ? [12, 1, 1, 1] : [12, 25, 1, 1]; } };
const party = new Party('LEADS', { games: [fixture], timing: { ...FAST_TIMING, playCap: 45 }, rounds: 1 });
const received = [new Map<number, GameEvent>(), new Map<number, GameEvent>()];
for (const [i, events] of received.entries()) {
  party.connect({ id: i + 1, send(raw) {
    const msg: S2C = JSON.parse(raw);
    if (msg.t === 'snap') for (const e of msg.w.ev) if (e.k === 'leadTaunt') events.set(e.id, e);
  } });
  party.message(i + 1, JSON.stringify({ t: 'join', name: i ? 'Spectator' : 'Host', spectate: !!i }));
}
party.message(1, JSON.stringify({ t: 'ready', ready: true }));
for (let ms = 1000; ms < 60000 && party.phase !== 'final'; ms += 34) party.update(ms);
assert.equal(party.phase, 'final');
assert.deepEqual([...received[0].values()].map(e => e.s), [0, 1]);
assert.deepEqual(received[0], received[1]);
console.log('Passed lead thresholds, reversals, cooldown, KO credit, line rotation and multiplayer delivery.');
