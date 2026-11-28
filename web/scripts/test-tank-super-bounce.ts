// Port modifier Super Bounce: extra wall bounces refill a shell's range. Default params keep the disc behaviour.
import assert from 'node:assert/strict';
import { tankArena } from '../shared/games/tankArena';
import { MODIFIERS } from '../shared/modifiers';
import { createWorld, stepWorld } from '../shared/sim';
import { IDLE, type World } from '../shared/types';

const lineup = [0, 2, 3, 4].map((char, slot) => ({ char, slot, name: String(slot), bot: false }));
const ricochet = MODIFIERS.find(m => m.id === 'ricochet')!;

function flight(variant: string, mods: typeof MODIFIERS) {
  const w: World = createWorld(tankArena, lineup, mods, 42, variant);
  for (let i = 0; i < 61; i++) stepWorld(w, tankArena, [{ ...IDLE, a: i === 60 }]);
  const shot = w.data.shells.find((s: { o: number }) => s.o === 0);
  assert(shot, `${variant}: no shell fired`);
  const L = { bx: Math.max(...w.data.tk.map((t: { x: number }) => t.x)) };
  // Put the shell just inside the far x bound, flying into it, with a short range left.
  shot.flag = 0; shot.y = -300; shot.vz = 0; shot.vx = 144; shot.x = 0x1100 + 0x100 - 72; shot.z = 0x400; shot.life = 6;
  let ticks = 0;
  while (w.data.shells.some((s: { id: number }) => s.id === shot.id) && ticks < 600) { stepWorld(w, tankArena, [IDLE]); ticks++; }
  void L;
  return { ticks, rb: shot.rb ?? 0 };
}

const base = flight('swamp', []), sb = flight('swamp', [ricochet]);
console.log('default', base, 'super bounce', sb);
assert.equal(base.rb, 0, 'default rules never refill a shell');
assert(sb.rb >= 1 && sb.ticks > base.ticks, 'Super Bounce refills the range on a wall bounce');
console.log('ok');
