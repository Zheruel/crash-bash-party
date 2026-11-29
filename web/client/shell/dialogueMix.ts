// Spoken sentences last much longer than the disc's grunts. Keep one intelligible
// line in front, with game-time announcements retaining their scheduled starts.
import { characterTakes } from '../../shared/characterVoices';

export enum Speech { Movement = 1, Hit, Lead, Result, Announcer }
const fighterLines = new Map<string, Speech>();
for (const takes of Object.values(characterTakes)) {
  for (const take of takes) {
    fighterLines.set(take.file, take.cues.some(cue => cue >= 3 && cue <= 6) ? Speech.Hit : Speech.Movement);
  }
}

export function speechType(path: string) {
  if (path.startsWith('sfx/custom/stages/') || path.startsWith('sfx/custom/') && path.endsWith('/name.mp3')) return Speech.Announcer;
  // The original countdown, tie and wins share the custom announcer's mix.
  if (/^sfx\/0277\/(8|9|10|11)\.mp3$/.test(path) || path === 'sfx/0278/13.mp3' || path === 'sfx/0278/14.mp3') return Speech.Announcer;
  return fighterLines.get(path);
}

interface Line { start: number; end: number; priority: Speech; cut: (at: number) => void }

export class DialogueMix {
  readonly voice: GainNode;
  readonly music: GainNode;
  readonly effects: GainNode;
  private lines = new Set<Line>();
  private resultMusic = false;

  constructor(private ctx: AudioContext, master: AudioNode) {
    this.voice = ctx.createGain();
    this.music = ctx.createGain();
    this.effects = ctx.createGain();
    for (const bus of [this.voice, this.music, this.effects]) bus.connect(master);
  }

  setLevel(level: number) {
    this.voice.gain.value = level;
    this.duck();
  }

  setResultMusic(active: boolean) {
    if (this.resultMusic === active) return;
    this.resultMusic = active;
    this.duck();
  }

  /** Preserve the original result animation clock while leaving room for the
   * decoded tail of the name / “Wins” sample on slower devices. */
  afterAnnouncer(start: number) {
    for (const line of this.lines) {
      if (line.priority === Speech.Announcer && line.start <= start && line.end > start) start = line.end + .025;
    }
    return start;
  }

  reserve(line: Line) {
    const overlaps = [...this.lines].filter(other => other.start < line.end && line.start < other.end);
    // A second hit or jump can wait for its next trigger. The announcer can cut
    // in, including when scrolling between two names in the character picker.
    if (overlaps.some(other => other.priority > line.priority ||
      (other.priority === line.priority && line.priority < Speech.Announcer))) return;
    for (const other of overlaps) {
      other.end = Math.min(other.end, line.start);
      other.cut(line.start);
    }
    this.lines.add(line);
    this.duck();
    return () => { if (this.lines.delete(line)) this.duck(); };
  }

  clear() {
    for (const line of this.lines) line.cut(this.ctx.currentTime);
    this.lines.clear();
    this.duck();
  }

  private duck() {
    const now = this.ctx.currentTime;
    const times: {start: number; end: number}[] = [];
    if (this.voice.gain.value > 0) {
      for (const line of [...this.lines].sort((a,b) => a.start - b.start)) {
        if (line.end <= now || line.end <= line.start) continue;
        const last = times[times.length - 1];
        if (last && line.start < last.end + .12) last.end = Math.max(last.end, line.end);
        else times.push({start: Math.max(now, line.start), end: line.end});
      }
    }
    // Independent of the user's sliders and the disc's existing result-music fade.
    for (const [gain, level] of [[this.music.gain, this.resultMusic ? 1 : .50], [this.effects.gain, .63]] as const) {
      gain.cancelScheduledValues(now);
      if (!times.length || times[0].start > now) gain.setTargetAtTime(1, now, .10);
      for (const {start, end} of times) {
        gain.setTargetAtTime(level, start, .012);
        gain.setTargetAtTime(1, end, .10);
      }
    }
  }
}
