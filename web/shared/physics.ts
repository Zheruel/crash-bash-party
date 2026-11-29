import type { Body, GameEvent, World } from './types';


/** Deterministic PRNG (mulberry32) whose state lives in the world. */
export function rand(w: World): number {
  let t = (w.rng = (w.rng + 0x6d2b79f5) >>> 0);
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}

/** The two starting words in the USA executable. Online rooms mix their round seed into the first. */
export function discRandomState(seed: number): [number, number] {
  return [(0x00c587c1 ^ seed) >>> 0, 0x0573cec9];
}

/** FUN_80015590. Original snapshots without this pair keep their previous deterministic stream. */
export function discRandomInt(w: World, limit: number): number {
  const state: [number, number] | undefined = w.data.random;
  if (!state) return Math.floor(rand(w) * limit);
  return drawDiscRandom(state, limit);
}

export function drawDiscRandom(state: [number, number], limit: number): number {
  if (limit < 2) return 0;
  const sum = (state[0] + state[1]) >>> 0;
  state[0] = sum;
  state[1] = (state[1] + sum + (sum >>> 31)) >>> 0;
  return sum % limit;
}

/** Record a one-shot event for clients (sound / particles / shake). */
export function emit(w: World, k: string, x: number, z: number, s = -1, v = 1, o = -1, yaw?: number, y?: number): void {
  const event: GameEvent = { id: w.evId++, t: w.tick, k, x, z, s, o, v };
  if (yaw !== undefined) event.yaw = yaw;
  if (y !== undefined) event.y = y;
  w.ev.push(event);
}

export function addBody(w: World, kind: string, slot: number, x: number, z: number, r: number, m: number): Body {
  const b: Body = {
    id: w.nextId++, kind, slot, x, y: 0, z, vx: 0, vy: 0, vz: 0, r, m,
    face: 0, alive: true, fall: false, cd: 0, dash: 0,
  };
  w.bodies.push(b);
  return b;
}

export const clamp = (v: number, lo: number, hi: number) => (v < lo ? lo : v > hi ? hi : v);
