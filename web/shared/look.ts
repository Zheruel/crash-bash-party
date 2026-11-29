// Player appearance: one of the Crash Bash characters + a team colour.

export interface Look {
  char: number; // index into CHARACTERS
  color: number; // index into COLORS
}

/** Crash Bash roster (models come from assets/catalog.json, keyed by id). */
export const CHARACTERS = [
  { id: 'crash', name: 'Crash', discId: 1 },
  { id: 'elon-musk', name: 'Elon Musk', discId: 2, rigId: 3, portrait: 'portraits/elon-musk.png', hud: 'hud/elon-musk-ps1.png' },
  { id: 'tiny', name: 'Tiny', discId: 5 },
  { id: 'dingodile', name: 'Dingodile', discId: 7 },
  { id: 'cortex', name: 'Cortex', discId: 3 },
  { id: 'brio', name: 'N. Brio', discId: 4 },
  // The ids are asset keys from before the two were told apart: `koala` is the disc's Rilla Roo (engine 8, model 978,
  // the ape in striped trunks) and `rilla` its Koala Kong (engine 6, model 976, the grey koala). Proof: docs/audio.md.
  { id: 'koala', name: 'Rilla Roo', discId: 8 },
  { id: 'rilla', name: 'Koala Kong', discId: 6 },
  { id: 'top-g', name: 'Top G', discId: 3, portrait: 'portraits/top-g.png', hud: 'hud/top-g-ps1.png' },
  { id: 'bijan-bowen', name: 'Bijan Bowen', discId: 3, portrait: 'portraits/bijan-bowen.png', hud: 'hud/bijan-bowen-ps1.png' },
] as const;

/**
 * Roster index to disc character (1 Crash, 2 Coco, 3 Cortex, 4 Brio, 5 Tiny, 6 Koala Kong, 7 Dingodile, 8 Rilla Roo)
 * for movement and gameplay. A replacement can animate with a different rig family.
 */
export const DISC_CHARACTER = CHARACTERS.map(character => character.discId);

// Some replacement models were authored against a different set of disc animation tracks.
export function rigFamily(char: number, family: number = DISC_CHARACTER[char] ?? 1) {
  const entry = CHARACTERS[char];
  return entry && 'rigId' in entry ? entry.rigId : family;
}

/** Individual versus speaks the name at tick 31, then "wins", then the character reaction. */
export const WINNER_NAME_FRAME = 31;
const customNameTicks: Readonly<Record<string, number>> = { 'elon-musk': 35, 'top-g': 36, 'bijan-bowen': 44 };
export function winnerCheerFrame(char: number) {
  const id = CHARACTERS[char]?.id;
  const stockWait = [25, 24, 27, 24, 24, 24, 27, 27][(DISC_CHARACTER[char] ?? 1) - 1];
  return WINNER_NAME_FRAME + (customNameTicks[id] ?? stockWait) + 31;
}

export const COLORS = [
  { name: 'Tomato', hex: '#ff5a4f' },
  { name: 'Sky', hex: '#3fa7ff' },
  { name: 'Sun', hex: '#ffd23f' },
  { name: 'Lime', hex: '#4cd964' },
  { name: 'Grape', hex: '#a96bff' },
  { name: 'Peach', hex: '#ff9f6b' },
  { name: 'Mint', hex: '#3fe0c5' },
  { name: 'Candy', hex: '#ff6bc1' },
] as const;

export const colorHex = (look: Look) => COLORS[look.color % COLORS.length].hex;

/** Carry a stable roster key in profiles and client requests. Older clients sent only a slot. */
export type SavedLook = Look & { characterId?: string };
export function identifyLook(look: Look): SavedLook {
  return { ...look, characterId: CHARACTERS[look.char]?.id };
}

export function sanitizeLook(l: unknown): Look {
  const o = (l ?? {}) as Partial<SavedLook>;
  const n = (v: unknown, len: number) => (typeof v === 'number' && isFinite(v) ? ((Math.floor(v) % len) + len) % len : 0);
  // Top G previously occupied slot 9 in saved profiles and older clients.
  const id = o.characterId === 'coco' ? 'elon-musk' : o.characterId;
  const saved = CHARACTERS.findIndex(c => c.id === id);
  const legacy = o.char === 9 ? CHARACTERS.findIndex(c => c.id === 'top-g') : o.char;
  const char = saved >= 0 ? saved : legacy;
  return { char: n(char, CHARACTERS.length), color: n(o.color, COLORS.length) };
}

export const EMOTE_LABELS = ['Thumbs up', 'Laugh', 'Angry', 'Wave'];
export const EMOTES = ['👍', '😂', '😡', '👋'];
