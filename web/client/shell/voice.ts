// Character voices, as the game plays them. Each character has a voice bank per game family (disc t0c 0182-0213, picked
// per level at load by FUN_80022140 from the exe table 0x80058f0c[family - 0x101][engineChar - 1]). A VAB tone carries
// its own sound id (FUN_8002aca0), and ids are block*0x32 + n per character. Hit voice = one of the four ids at
// 0x8009e080 + engineChar*8 (rand(4)), the same in every level dump. tools/sfx_pitch.py builds
// assets/audio/voices.json {families, ids} and pitch.json from the VABs. Proofs: docs/audio.md.
import elonQuotes from '../../../assets/audio/elon-quotes.json';
import bijanQuotes from '../../../assets/audio/bijan-quotes.json';
import samQuotes from '../../../assets/audio/sam-quotes.json';
import tateQuotes from '../../../assets/audio/tate-quotes.json';
import { leadLines } from '../../shared/leadTaunts';
import { sfx, sfxRate } from './sound';
import { CHARACTERS, rigFamily, WINNER_NAME_FRAME, winnerCheerFrame } from '../../shared/look';
import { ASSET_BASE } from '../crash';
export { winnerCheerFrame } from '../../shared/look';

/** Voice-bank family per game (exe table 0x80058f0c; banks 0182-, 0190-, 0198-, 0206-). */
export type VoiceFamily = 'tank' | 'a2' | 'b' | 'c';

/**
 * Every voice and announcer id keys at volume 0x1000 and pitch 0x1e00 without a position (FUN_8008a200, the anim
 * script op 0x8008, the title overlay): one level for all of them.
 */
export const VOICE_VOL = 0.9;

/** engine character id (1..8) per CHARACTERS index (the canonical look -> engine table) */
const ENGINE = CHARACTERS.map((_, index) => rigFamily(index));
/** 0x8009e080: four hit-voice ids per engine character (index 1..8) */
const HIT: number[][] = [[], [3, 4, 5, 6], [0x35, 0x36, 0x37, 0x38], [0x67, 0x68, 0x69, 0x6a], [0x99, 0x9a, 0x9b, 0x9c],
  [0x12f, 0x130, 0x131, 0x132], [0x161, 0x162, 0x163, 0x164], [0xfd, 0xfe, 0xff, 0x100], [0xcb, 0xcc, 0xcd, 0xce]];

interface Voices { families: Record<VoiceFamily, string[]>; ids: Record<string, Record<string, string>> }
let data: Voices | null = null;
let loading: Promise<void> | null = null;
function load() {
  loading ??= fetch(`${ASSET_BASE}audio/voices.json`).then((r) => r.json()).then((j: Voices) => { data = j; }).catch(() => {});
  return loading;
}

const engineOf = (char: number) => ENGINE[((char % CHARACTERS.length) + CHARACTERS.length) % CHARACTERS.length] ?? 1;

// Custom rigs use Cortex's scripts. Recorded lines override voiced cues while the bank supplies foley.
type CueBank = Partial<Record<number, string[]>>;
function recordedCues(id: string, takes: { cues: number[]; file: string }[]): CueBank {
  const bank: CueBank = { 1: [`sfx/custom/${id}/name.mp3`] };
  for (const take of takes) {
    for (const cue of take.cues) (bank[cue] ??= []).push(take.file);
  }
  return bank;
}
const customBanks: Partial<Record<string, CueBank>> = {
  'scam-altman': recordedCues('scam-altman', samQuotes.takes),
  'top-g': recordedCues('top-g', tateQuotes.takes),
  'bijan-bowen': recordedCues('bijan-bowen', bijanQuotes.takes),
  'elon-musk': recordedCues('elon-musk', elonQuotes.takes),
};
const customBank = (char: number) => customBanks[CHARACTERS[char]?.id];

// Shuffle wins and Tate’s Matrix complaints without repeating a take until all have played.
const rotations = new Map<string[], { remaining: string[]; last?: string }>();

function customCue(char: number, n: number): string | undefined {
  // The four native hit IDs share a rotation, including stages that request only the first ID.
  const matrix = CHARACTERS[char]?.id === 'top-g' && n >= 3 && n <= 6;
  const files = customBank(char)?.[matrix ? 3 : n];
  if (!files?.length) return undefined;
  if (files.length === 1) return files[0];
  if (!matrix && n !== 7) return files[Math.floor(Math.random() * files.length)];

  let rotation = rotations.get(files);
  if (!rotation) {
    rotation = { remaining: [...files] };
    rotations.set(files, rotation);
  }
  // Set the previous line aside for the first draw of the next cycle.
  const held = rotation.remaining.length === 0 ? rotation.last : undefined;
  if (held) rotation.remaining = files.filter(file => file !== held);
  const index = Math.floor(Math.random() * rotation.remaining.length);
  [rotation.last] = rotation.remaining.splice(index, 1);
  if (held) rotation.remaining.push(held);
  return rotation.last;
}
/** Plays a cue; a returned function cuts it (the sound handle of the original). */
type PlayCue = (file: string, volume: number, rate: number) => void | (() => void);
const playCue: PlayCue = (file, volume, rate) => sfx.startSample(file, null, volume, rate)?.stop;

/** Play sound id `id` from the voice bank of the family that owns it (id / 0x32 = voice block). */
export function playVoiceId(family: VoiceFamily, id: number, vol = VOICE_VOL, play = playCue) {
  if (!data) { void load().then(() => { if (data) playVoiceId(family, id, vol, play); }); return; }
  const bank = data.families[family]?.[Math.floor(id / 0x32)];
  const f = bank && data.ids[bank]?.[String(id)];
  // the tone's own pitch for this id (several ids share a sample at different pitches, e.g. the last two hit voices)
  if (f) play(f, vol, sfxRate(bank, id));
}

/** One sound handle per player: a new hit take cuts the previous one (FUN_80022660's handle argument). */
const hitHandles = new Map<string, () => void>();

/**
 * The game's hit voice: rand(4) of the character's four hit ids (0x8009e080). Keyed on the player's handle, so a new take
 * cuts the last one; pass `slot` (the player's seat) so two players with one character keep separate handles.
 */
export function hitVoice(family: VoiceFamily, char: number | undefined, vol = VOICE_VOL, variation = -1, play: PlayCue = playCue, stockCue?: () => void, slot?: number) {
  if (char == null) return;
  const take = variation >= 0 ? variation & 3 : Math.floor(Math.random() * 4);
  const custom = customCue(char, 3 + take);
  if (!custom && stockCue) { stockCue(); return; }
  const key = `${family}:${slot ?? 'c' + char}`;
  const onHandle: PlayCue = (file, volume, rate) => {
    hitHandles.get(key)?.();
    const stop = play(file, volume, rate);
    if (stop) hitHandles.set(key, stop); else hitHandles.delete(key);
  };
  if (custom) {
    onHandle(custom, vol, 1);
    return;
  }
  playVoiceId(family, HIT[engineOf(char)][take], vol, onHandle);
}

/** Play Tate’s hit complaint on his seat’s voice handle. Other fighters use the stage’s original sound. */
export function matrixHit(family: VoiceFamily, char: number | undefined, slot: number, play?: PlayCue) {
  if (char == null || CHARACTERS[char]?.id !== 'top-g') return false;
  hitVoice(family, char, VOICE_VOL, 0, play, undefined, slot);
  return true;
}

/** voice block (id / 0x32) of a character = the block its hit ids sit in */
export const voiceBlock = (char: number) => Math.floor(HIT[engineOf(char)][0] / 0x32);

/**
 * A voice from a character's anim script (`0x8008 id`, id = block*0x32 + n with the same n for every character),
 * optionally after `delay` 30 Hz ticks. Some original scripts use a different character's sound id.
 */
export function charVoice(family: VoiceFamily, char: number | undefined, n: number, delay = 0, vol = VOICE_VOL, discId?: number, player = playCue) {
  if (char == null) return;
  const custom = customCue(char, n);
  const id = discId ?? voiceBlock(char) * 0x32 + n;
  const play = () => custom ? player(custom, vol, 1) : playVoiceId(family, id, vol, player);
  if (delay > 0) setTimeout(play, (delay * 1000) / 30);
  else play();
}

/** A vehicle can supply a level-bank sound for stock pilots and a roster cue for custom pilots. */
export function vehicleVoice(char: number, cue: number, stock: () => void) {
  const custom = customCue(char, cue);
  if (custom) playCue(custom, VOICE_VOL, 1);
  else stock();
}

const RESULT_BANK: Record<string, VoiceFamily> = {
  ballDefence: 'a2', tilePainter: 'a2', dashRace: 'a2', tankArena: 'tank',
  pushOff: 'b', ringDing: 'c', crateToss: 'c', dragonDrop: 'b', malletMash: 'c', kegKaboom: 'c',
};

/** The host picks the speaker and take. Keep a handle so the result call can cut in. */
export function playLeadTaunt(game: string, char: number, take: number): () => void {
  const custom = leadLines[CHARACTERS[char]?.id]?.[take];
  if (custom) return sfx.startSample(custom, null, VOICE_VOL, 1)?.stop ?? (() => {});
  let cancelled = false;
  let stop: void | (() => void);
  playVoiceId(RESULT_BANK[game], voiceBlock(char) * 50 + 2, VOICE_VOL, (file, volume, rate) => {
    if (!cancelled) stop = playCue(file, volume, rate);
  });
  return () => { cancelled = true; stop?.(); };
}

/** The announcer's name call of the result sequence (id block*0x32 + 1, FUN_8008a200 case 0). */
export function announceHero(char: number, family: VoiceFamily = 'c') {
  charVoice(family, char, 1);
}

function stageCall(game: string, variant?: string | null) {
  return `sfx/custom/stages/${game}${variant ? '_' + variant : ''}.mp3`;
}

export function preloadStageCall(game: string, variant?: string | null) {
  sfx.preloadFile(stageCall(game, variant));
}

/** The stage wheel and round intro use locally recorded stage names. */
export function announceStage(game: string, variant?: string | null) {
  sfx.playFile(stageCall(game, variant), .85, true);
}

/** FUN_80089fa4 / FUN_8008a200, individual versus. A wait of N skips N whole updates. */
export function winnerVoice(game: string, char: number, previousFrame: number, frame: number) {
  const family = RESULT_BANK[game];
  if (!family) return;
  if (previousFrame < 0 && frame >= 0) sfx.enterRoundResult('winner');
  const cheerFrame = winnerCheerFrame(char);
  const crosses = (at: number) => previousFrame < at && at <= frame;
  if (crosses(WINNER_NAME_FRAME)) announceHero(char, family);
  if (crosses(cheerFrame - 31)) sfx.playFile(WINS, VOICE_VOL, true, sfxRate('0278', 0x1b0));
  if (crosses(cheerFrame)) charVoice(family, char, 7);
}
/** "wins", id 0x1b0 of the versus announcer bank 0278 */
const WINS = 'sfx/0278/14.mp3';

/** Family b voice ids Polar Push keys: n 0x14-0x1c (steps, dash, throw, win cheers, on-foot dash). */
const POLAR_VOICES = [0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1a, 0x1b, 0x1c];

/** Warm the round's announcer cues before the match countdown. */
export function preloadRoundVoices(game: string, chars: number[]) {
  for (const index of [4, 5, 8, 9, 10, 11]) sfx.preloadFile(`sfx/0277/${index}.mp3`);
  sfx.preloadFile(WINS);
  const family = RESULT_BANK[game];
  if (!family) return;
  const characters = new Set(chars);
  for (const char of characters) {
    const cues = customBank(char);
    if (cues) for (const file of new Set(Object.values(cues).flat())) {
      if (file) sfx.preloadFile(file);
    }
  }
  void load().then(() => {
    if (!data) return;
    for (const char of characters) {
      if (customBank(char)) {
        // Custom rigs use Cortex's foley (steps 0x14 / 0x15, on-foot dash 0x1c)
        if (game === 'pushOff') for (const n of POLAR_VOICES) {
          const file = data.ids[data.families[family][2]]?.[2 * 50 + n];
          if (file) sfx.preloadFile(file);
        }
        continue;
      }
      const block = voiceBlock(char);
      const bank = data.families[family][block];
      const ids = [...HIT[engineOf(char)], block * 50 + 1, block * 50 + 2, block * 50 + 7];
      if (game === 'ringDing') ids.push(...[0xc, 0xd, 0xe].map(n => block * 50 + n));
      if (game === 'pushOff') ids.push(...POLAR_VOICES.map(n => block * 50 + n));
      for (const id of ids) {
        const file = data.ids[bank]?.[id];
        if (file) sfx.preloadFile(file);
      }
    }
  });
}

/** Generic spin attack (exe states 8 / 10): engine chars 1-2 play `n 0xd` (anim 8), 3-4 `n 0xe` (anim 10), the others' spin clips are silent. */
export function spinVoice(family: VoiceFamily, char: number | undefined) {
  if (char == null) return;
  const e = engineOf(char);
  if (e <= 2) charVoice(family, char, 0xd, 1);
  else if (e <= 4) charVoice(family, char, 0xe, 1);
}
