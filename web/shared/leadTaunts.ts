import bijan from '../../assets/audio/bijan-quotes.json';
import elon from '../../assets/audio/elon-quotes.json';
import sam from '../../assets/audio/sam-quotes.json';
import tate from '../../assets/audio/tate-quotes.json';
import type { World } from './types';

const cueFiles = (bank: { cues: number[]; file: string }[]) =>
  bank.filter(take => take.cues.includes(2)).map(take => take.file);

export const leadLines: Readonly<Record<string, readonly string[]>> = {
  'scam-altman': cueFiles(sam.takes),
  'bijan-bowen': cueFiles(bijan.takes), 'elon-musk': cueFiles(elon.takes), 'top-g': cueFiles(tate.takes),
};

/** Draw on the host so every listener hears the same line, even after joining mid-party. */
export class LeadLineDeck {
  private bags = new Map<string, { remaining: number[]; last: number }>();

  draw(character: string) {
    const files = leadLines[character];
    if (!files || files.length < 2) return 0;
    let bag = this.bags.get(character);
    if (!bag) {
      bag = { remaining: [], last: -1 };
      this.bags.set(character, bag);
    }
    const refill = bag.remaining.length === 0;
    if (refill) bag.remaining = files.map((_, index) => index).filter(index => index !== bag.last);
    const index = Math.floor(Math.random() * bag.remaining.length);
    const [take] = bag.remaining.splice(index, 1);
    if (refill && bag.last >= 0) bag.remaining.push(bag.last);
    bag.last = take;
    return take;
  }
}

const margins: Readonly<Record<string, number>> = {
  ballDefence: 3, crateToss: 6, tankArena: 30, tilePainter: 12, ringDing: 4,
  dragonDrop: 3, malletMash: 12, kegKaboom: 20, dashRace: 1, pushOff: 2,
};

/** Round-local standings only. An eliminated rival cannot serve as the runner-up. */
function standing(game: string, w: World, slot: number, kos: number[]): number | undefined {
  const d = w.data;
  switch (game) {
    case 'ballDefence': return d.pl[slot].score > 0 ? d.pl[slot].score : undefined;
    case 'crateToss': return d.hp[slot] > 0 ? d.hp[slot] : undefined;
    case 'tankArena': return d.tk[slot].hp > 0 ? d.tk[slot].hp : undefined;
    case 'pushOff': return d.elim[slot] < 0 ? kos[slot] : undefined;
    case 'dashRace': return d.lap[slot];
    case 'malletMash': case 'kegKaboom': return d.p[slot].score;
    case 'tilePainter': case 'ringDing': case 'dragonDrop': return d.score[slot];
  }
}

export class RoundTaunts {
  private kos = [0, 0, 0, 0];
  private spoken = new Set<number>();
  private candidate = -1;
  private since = 0;
  private next = 0;

  constructor(private slots: number[]) {}

  /** Called once per authoritative play tick, after the game rules and before its snapshot. */
  update(game: string, w: World, endTime: number): number | undefined {
    if (game === 'pushOff') {
      for (const e of w.ev) {
        // Events emitted inside stepWorld carry the tick before the world clock advanced.
        if (e.t === w.tick - 1 && e.k === 'ko' && e.o >= 0 && e.o < this.kos.length && e.o !== e.s) this.kos[e.o]++;
      }
    }
    if (w.finished || w.time < 7 || endTime - w.time <= 10 || w.time < this.next || !(game in margins)) return;
    let leader = -1, best = -Infinity, second = -Infinity;
    for (const slot of this.slots) {
      const value = standing(game, w, slot, this.kos);
      if (value === undefined) continue;
      if (value > best) { second = best; best = value; leader = slot; }
      else second = Math.max(second, value);
    }
    const candidate = Number.isFinite(second) && best - second >= margins[game] && !this.spoken.has(leader) ? leader : -1;
    if (candidate !== this.candidate) { this.candidate = candidate; this.since = w.time; }
    // A checkpoint lead has to survive the chasing pack crossing the lap line.
    if (candidate < 0 || w.time - this.since < (game === 'dashRace' ? 4 : 2)) return;
    this.spoken.add(candidate);
    this.candidate = -1;
    this.next = w.time + 16;
    return candidate;
  }
}
