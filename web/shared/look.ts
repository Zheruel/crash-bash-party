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
  { id: 'scam-altman', name: 'Scam Altman', discId: 3, portrait: 'portraits/scam-altman.png', hud: 'hud/scam-altman-ps1.png' },
  { id: 'bijan-bowen', name: 'Bijan Bowen', discId: 4, rigId: 3, portrait: 'portraits/bijan-bowen.png', hud: 'hud/bijan-bowen-ps1.png' },
  // The original asset key for Rilla Roo is 'koala'. Koala Kong used 'rilla' and now hosts Top G.
  { id: 'koala', name: 'Rilla Roo', discId: 8 },
  { id: 'top-g', name: 'Top G', discId: 6, rigId: 3, portrait: 'portraits/top-g.png', hud: 'hud/top-g-ps1.png' },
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
const customNameTicks: Readonly<Record<string, number>> = { 'scam-altman': 42, 'elon-musk': 35, 'top-g': 36, 'bijan-bowen': 44 };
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

const replacedIds: Readonly<Record<string, string>> = { coco: 'elon-musk', cortex: 'scam-altman', brio: 'bijan-bowen', rilla: 'top-g' };

export function sanitizeLook(l: unknown): Look {
  const o = (l ?? {}) as Partial<SavedLook>;
  const n = (v: unknown, len: number) => (typeof v === 'number' && isFinite(v) ? ((Math.floor(v) % len) + len) % len : 0);
  // Numeric-only profiles from earlier rosters used both 8 and 9 for Top G.
  // The ten-fighter roster saved Bijan at 9 with his stable ID.
  const id = o.characterId && (replacedIds[o.characterId] ?? o.characterId);
  const saved = CHARACTERS.findIndex(c => c.id === id);
  const legacy = o.char === 8 || o.char === 9 ? CHARACTERS.findIndex(c => c.id === 'top-g') : o.char;
  const char = saved >= 0 ? saved : legacy;
  return { char: n(char, CHARACTERS.length), color: n(o.color, COLORS.length) };
}

export const EMOTE_LABELS = ['Thumbs up', 'Laugh', 'Angry', 'Wave'];
export const EMOTES = ['👍', '😂', '😡', '👋'];
