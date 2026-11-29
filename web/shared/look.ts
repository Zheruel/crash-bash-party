// Player appearance: one of the Crash Bash characters + a team colour.

export interface Look {
  char: number; // index into CHARACTERS
  color: number; // index into COLORS
}

/** Crash Bash roster (models come from assets/catalog.json, keyed by id). */
function fighter(id: string, name: string, discId: number, rigId = 3) {
  return { id, name, discId, rigId, portrait: `portraits/${id}.png`, hud: `hud/${id}-ps1.png` };
}

export const CHARACTERS = [
  fighter('potato', 'Potato', 1),
  fighter('elon-musk', 'Elon Musk', 2),
  fighter('tibo', 'Tibo', 5),
  fighter('dario-asmodeus', 'Dario Asmodeus', 7),
  fighter('scam-altman', 'Scam Altman', 3),
  fighter('bijan-bowen', 'Bijan Bowen', 4),
  fighter('jensen-hoard', 'Jensen Hoard', 8),
  fighter('top-g', 'Top G', 6),
];

/**
 * Roster index to disc character (1 Crash, 2 Coco, 3 Cortex, 4 Brio, 5 Tiny, 6 Koala Kong, 7 Dingodile, 8 Rilla Roo)
 * for movement and gameplay. A replacement can animate with a different rig family.
 */
export const DISC_CHARACTER = CHARACTERS.map(character => character.discId);

// Some replacement models were authored against a different set of disc animation tracks.
export function rigFamily(char: number, family: number = DISC_CHARACTER[char] ?? 1) {
  const entry = CHARACTERS[char];
  return entry?.rigId ?? family;
}

/** Individual versus speaks the name at tick 31, then "wins", then the character reaction. */
export const WINNER_NAME_FRAME = 31;
const customNameTicks: Readonly<Record<string, number>> = {
  potato: 28, tibo: 39, 'dario-asmodeus': 51, 'jensen-hoard': 42,
  'scam-altman': 42, 'elon-musk': 35, 'top-g': 36, 'bijan-bowen': 44,
};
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

// The original catalog keys 'koala' and 'rilla' represented Rilla Roo and Koala Kong.
const replacedIds: Readonly<Record<string, string>> = {
  crash: 'potato', coco: 'elon-musk', tiny: 'tibo', dingodile: 'dario-asmodeus',
  cortex: 'scam-altman', brio: 'bijan-bowen', koala: 'jensen-hoard', rilla: 'top-g',
};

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
