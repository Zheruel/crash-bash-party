import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { playerPose } from '../client/games/playerPose';
import { Predictor } from '../client/predict';
import { botInput } from '../shared/bots';
import { IDLE } from '../shared/types';
import { versusClock } from '../shared/games/common';
import { createDragonDropResult, dragonCupFrame, dragonDrop, dragonResultFrames, dragonRiderScript, RD_INTRO_GONG, RD_INTRO_TARGETS, RD_TICKS, type DragonDropData } from '../shared/games/dragonDrop';
import { createWorld, roundOver, stepWorld } from '../shared/sim';

const seats = [4, 4, 0, 2].map((char, slot) => ({ char, slot, name: String(slot), bot: false }));
const start = () => createWorld(dragonDrop, seats, [], 0);
const initial = start();
assert.equal(RD_INTRO_GONG, 80);
assert.deepEqual(RD_INTRO_TARGETS[99], { phase: 1188, th: 747, tx: 2570, tz: 1148, tyaw: 750, troll: 1500, gcd: 71 });
assert.deepEqual(initial.data.ord[0], [2, 0, 3, 1]);
// L28 requests the reset 122 frames after the cup cue, or on frame 120 of a draw.
assert.equal(dragonCupFrame(4), 105); // Includes the Scam Altman name call.
assert.equal(dragonResultFrames(false, 4), 227);
assert.equal(dragonResultFrames(true, 4), 120);
const beforeResult = JSON.stringify(initial);
createDragonDropResult(initial, undefined).advance(120);
assert.equal(JSON.stringify(initial), beforeResult);

// L28 four-human tie with all four riders coasting into contact on the verdict.
const contact = start();
contact.data.random = [4114502064, 2456576070];
contact.data.ord = '0132130213021302201332013210012313201203120310233201103212033210'.match(/.{4}/g)!.map(row => Array.from(row, Number));
for (const [slot, [x, z, vx, vz, yaw, hd, dc]] of [
  [-810, 300, 70, 0, 2461, 2461, 9], [-640, 375, -130, 0, 592, 512, 6],
  [-570, 390, -45, 30, 512, 512, 9], [-520, 410, 155, 5, 2953, 3072, 6],
].entries()) Object.assign(contact.data.P[slot], { x, z, vx, vz, yaw, hd, dc });
const coast = createDragonDropResult(contact, undefined);
const skipped = createDragonDropResult(JSON.parse(JSON.stringify(contact)), undefined);
assert.deepEqual(coast.advance(1).map(e => [e.k, e.v]), [['bump', 0], ['bump', 3], ['bump', 0]]);
assert.deepEqual(coast.advance(1), []);
assert.deepEqual(coast.advance(2).map(e => [e.k, e.v]), [['bump', 2]]);
assert.deepEqual(skipped.advance(2).map(e => e.v), [0, 3, 0, 2]);
assert.deepEqual(coast.players, skipped.players);
assert.deepEqual(coast.players.map(p => [p!.x, p!.z]), [[-1190, 245], [271, 789], [-633, 423], [24, 539]]);

// L28 recorded barge, relative to the frame before the button went down.
const barge = start();
const runner = barge.data.P[1];
Object.assign(runner, { x: 368, z: 499, yaw: 572, hd: 512, vx: -58, vz: -58, st: 100 });
for (let tick = 1; tick <= 51; tick++) {
  stepWorld(barge, dragonDrop, [null, { ...IDLE, a: tick === 1 }]);
  if (tick === 2) assert.deepEqual(runner.puff, { x: 231, z: 385, age: 0 });
  if (tick === 3) assert.deepEqual(runner.puff, { x: 189, z: 350, age: 1 });
  if (tick === 13) {
    assert.deepEqual(runner.tracks, [{ x: -945, z: -515, yaw: 2620, age: 1 }]);
    assert.deepEqual(runner.puff, { x: -559, z: -231, age: 11 });
    assert(barge.ev.some(e => e.k === 'bargesound' && e.t === barge.tick - 1));
    const original = JSON.stringify(barge);
    const replay = createDragonDropResult(barge, undefined);
    replay.advance(33);
    assert.equal(replay.players[1]?.puff, undefined);
    assert.equal(JSON.stringify(barge), original);
  }
  if (tick === 20) assert.equal(runner.puff, undefined);
  if (tick === 44) assert.equal(runner.tracks?.[0].age, 32);
  if (tick === 51) assert.equal(runner.tracks, undefined);
}

// A disconnected rider gets the same inputs, speed and throw boost as a roster CPU.
for (const slot of [0, 1]) {
  const host = start();
  const reference = start();
  reference.data.P[slot].bot = true;
  const inputs = seats.map(() => IDLE);
  inputs[slot] = botInput(dragonDrop, host, slot);
  for (let tick = 0; tick < 150; tick++) {
    stepWorld(host, dragonDrop, inputs);
    stepWorld(reference, dragonDrop, []);
    const { bot, cpuFallback, ...actual } = host.data.P[slot];
    const { bot: rosterCPU, ...expected } = reference.data.P[slot];
    assert.equal(bot, false);
    assert.equal(cpuFallback, true);
    assert.equal(rosterCPU, true);
    assert.deepEqual(actual, expected);
    assert.deepEqual(host.data.J, reference.data.J);
  }
  const spectator = new Predictor(dragonDrop, null);
  spectator.onSnapshot(JSON.parse(JSON.stringify(host)), 0);
  spectator.push({ ...IDLE, seq: 1 });
  stepWorld(host, dragonDrop, inputs);
  assert.equal(JSON.stringify(spectator.pred), JSON.stringify(host));

  const rider = host.data.P[slot];
  rider.lock = 0;
  const keyboard = { ...IDLE, x: -1, seq: 2 };
  const rejoined = new Predictor(dragonDrop, slot);
  rejoined.onSnapshot(JSON.parse(JSON.stringify(host)), 1);
  rejoined.push(keyboard);
  inputs[slot] = keyboard;
  stepWorld(host, dragonDrop, inputs);
  assert.equal(rider.cpuFallback, undefined);
  assert.equal(rider.pad, 0x80);
  assert.equal(JSON.stringify(rejoined.pred), JSON.stringify(host));
}

// L28 state 0 at the input unlock. The opening pair have already spun in place.
assert.deepEqual(initial.data.J.map((j: { st: number; yaw: number }) => [j.st, j.yaw]), [[0, 3136], [0, 3136], [6, 0]]);
for (const flightState of [3, 4]) {
  const w = start(), j = w.data.J[0], rider = w.data.P[0];
  const step = () => stepWorld(w, dragonDrop, []);
  Object.assign(j, { st: flightState, owner: 0, x: 0, y: 0, z: 0, vx: 10, vz: 0, vy: 256, b: 4 });
  j.shadow = { x: 0, z: 0, visible: true };
  step();
  assert.equal(j.st, 0);
  assert.equal(j.x, 10);
  assert.equal(j.tracked, flightState === 4);
  assert.equal(j.shadow.x, 0);
  step();
  assert.equal(j.shadow.x, 10);

  Object.assign(j, { x: rider.x + 200, y: -64, z: rider.z, vx: -12 });
  j.shadow.x = j.x;
  step();
  assert.equal(j.st, 1);
  assert.equal(j.tracked, false);
  assert.equal(j.shadow.visible, true);
  assert.equal(j.shadow.x, j.x + 12);
  step();
  assert.equal(j.shadow.visible, false);

  // Throw and knock-loose both restore the full-size jewel and ground marker on this tick.
  j.st = flightState === 3 ? 2 : 5;
  rider.carry = -1;
  const resumed = structuredClone(w);
  step();
  stepWorld(resumed, dragonDrop, []);
  assert.deepEqual(w, resumed);
  assert.equal(j.st, flightState);
  assert.equal(j.tracked, true);
  assert.deepEqual(j.shadow, { x: j.x, z: j.z, visible: true });
}

assert.equal(versusClock(28), 90);
assert.equal(versusClock(29), 89);
for (let second = 5; second >= 0; second--) {
  const tick = RD_TICKS - 30 * second;
  assert.equal(versusClock(tick - 1), second + 1);
  assert.equal(versusClock(tick), second);
}

// USA capture: the rolled target pushes the jewel against the rim on the scoring tick.
const edge = start();
edge.data.th = 17;
const shot = edge.data.J[0];
Object.assign(shot, { x: 70, y: -2231, z: 2715, vx: 151, vy: -1024, vz: -73, yaw: 3456, st: 3, mult: 3, owner: 0 });
stepWorld(edge, dragonDrop, []);
assert.deepEqual([shot.x, shot.y, shot.z, shot.yaw, shot.vx, shot.vz, shot.cd, edge.data.score[0]],
  [352, -2350, 2790, 3586, 118, -118, 19, 3]);

for (const points of [0, 1, 3, 5]) {
  const w = start();
  w.tick = w.data.t = RD_TICKS - 1;
  w.time = w.tick / 30;
  w.data.score[0] = points;
  for (let extra = 0; extra <= points; extra++) {
    const resumed = JSON.parse(JSON.stringify(w));
    stepWorld(w, dragonDrop, []);
    stepWorld(resumed, dragonDrop, []);
    assert.equal(w.data.shown[0], Math.min(extra + 1, points));
    assert.equal(roundOver(dragonDrop, w), extra === points);
    assert.equal(JSON.stringify(w), JSON.stringify(resumed));
  }
  assert.equal(dragonDrop.isDraw!(w, dragonDrop.placements(w)), points === 0);
}
// Three complete USA L28 captures, starting from the disc's order table and RNG at GO.
const firstOrder = '0132123002311230032121031032230121301230120332100123123023101320';
for (const capture of [
  {
    mode: 'Normal', rng: [1246185985, 2713100104], order: '1230023112300321210310322301213012301203321001231230231013201230',
    digest: 'bc08db3c19924efe6f365ba79474eff8ede80c00f5b80953b0134ffb5542225a',
    resultDigest: '054cbb3af174b9cc21d9214c80aea5901aa900027ead20b935b074aa5979185b',
  },
  {
    mode: 'Hard', rng: [2754134720, 1885585218], order: firstOrder,
    digest: '3e14b48461b5e6d23af29f62c88fab64e500198387f22468dcbb5c81eaa8b654',
    resultDigest: '2b139292cfcea31f9e3b5af7c8759ed2223d0ead054e4eae5243042369ff15ee',
  },
  {
    mode: 'Human', rng: [2171508062, 3975092396], order: firstOrder,
    digest: 'c474dad8506a1e3bf0e2ba0cb83ee947e474e3948d6ce3fa8e2a71779dbd1422',
    resultDigest: '0ddec40c6f2c2133351bbdb6fab9c2a486080864d4cc48feaeabae5fc8b7b829',
  },
]) {
  const roster = [1, 4, 7, 6].map((char, slot) => ({
    char, slot, name: String(slot), bot: capture.mode !== 'Human' && slot > 0, level: capture.mode === 'Hard' ? 2 : 1,
  }));
  const w = createWorld(dragonDrop, roster, [], 0);
  const d = w.data as DragonDropData;
  d.random = [capture.rng[0], capture.rng[1]];
  d.ord = capture.order.match(/.{4}/g)!.map(row => Array.from(row, Number));
  const hash = createHash('sha256');
  for (let tick = 1; tick <= RD_TICKS; tick++) {
    const input = { ...IDLE };
    if (tick > 1 && capture.mode !== 'Normal') {
      const phase = (tick - 1) % 140;
      if (phase < 36) input.x = 1;
      else if (phase < 65) input.y = -1;
      else if (phase < 96) input.y = 1;
      else input.x = -1;
    }
    stepWorld(w, dragonDrop, [input]);
    const values = [...d.random];
    for (let slot = 0; slot < 4; slot++) {
      const p = d.P[slot]!;
      values.push(p.x, p.z, p.yaw, p.hd, p.vx, p.vz, p.st, p.cd, p.carry, p.pad, d.score[slot]);
    }
    for (const j of d.J) values.push(j.x, j.y, j.z, j.st, j.owner);
    for (const p of d.P) if (p) values.push(playerPose(dragonRiderScript(p.st), p.id, p.poseFrame!)!);
    hash.update(values.join(',') + '\n');
  }
  assert.equal(hash.digest('hex'), capture.digest, capture.mode);
  assert(roundOver(dragonDrop, w));
  const snapshot = JSON.stringify(w);
  const result = createDragonDropResult(w, d.draw ? undefined : d.winner);
  const resultHash = createHash('sha256');
  for (let frame = 0; frame < 90; frame++) {
    result.advance(frame);
    const values: number[] = [];
    for (const rider of result.players) if (rider) {
      values.push(rider.x, rider.z, rider.yaw, rider.st);
      if (d.draw) values.push(playerPose(dragonRiderScript(rider.st), rider.id, rider.poseFrame!)!);
    }
    resultHash.update(values.join(',') + '\n');
  }
  assert.equal(resultHash.digest('hex'), capture.resultDigest, capture.mode + ' result');
  assert.equal(JSON.stringify(w), snapshot);
}
console.log('Dragon Drop opening, jewel contacts, score roll, reconnect and three full USA round replays passed.');
