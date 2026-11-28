import { DT, type Input, type InputState, type MiniGame, type World } from '../shared/types';
import { cloneWorld, stepWorld } from '../shared/sim';
import { botInput } from '../shared/bots';

/**
 * Client-side prediction of the local player: keep the last authoritative world,
 * replay unacknowledged inputs on a copy with the same shared step function.
 */
export class Predictor {
  auth: World | null = null;
  pred: World | null = null;
  pending: Input[] = [];
  seq = 0;
  openingPad?: InputState;

  /** `bots` marks the seats the host drives with the game's bot, so the prediction runs them the same way. */
  constructor(private game: MiniGame, public slot: number | null, private bots: boolean[] = []) {}

  private step(i: Input) {
    if (!this.pred) return;
    if (this.pred.tick === 0 && this.slot != null && this.openingPad) {
      this.game.primeCountdownPad?.(this.pred, this.slot, this.openingPad);
    }
    const arr: (InputState | null)[] = [null, null, null, null];
    // Host bots react to the world each tick (Party.tick). Left idle here they would never reserve or take a tile, so the
    // local rider could be predicted onto a tile the host gives a bot: a mark that appears and then vanishes.
    for (let s = 0; s < arr.length; s++) {
      if (s === this.slot || !this.bots[s]) continue;
      let b = botInput(this.game, this.pred, s);
      if (this.pred.params.mirror) b = { ...b, x: -b.x, y: -b.y, l: b.r, r: b.l }; // stepWorld flips it back
      arr[s] = b;
    }
    if (this.slot != null) arr[this.slot] = i;
    stepWorld(this.pred, this.game, arr, DT);
  }

  onSnapshot(w: World, ack: number) {
    this.seq = Math.max(this.seq, ack);
    this.auth = w;
    // Inputs still in flight cannot change a round the host has already settled.
    this.pending = w.finished ? [] : this.pending.filter((i) => i.seq > ack);
    this.pred = cloneWorld(w);
    for (const i of this.pending) this.step(i);
  }

  push(i: Input) {
    if (this.auth?.finished) return;
    this.pending.push(i);
    if (this.pending.length > 30) this.pending.shift();
    this.step(i);
  }
}
