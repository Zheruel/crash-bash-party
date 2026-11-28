// Standard Gamepad API indices match the four PlayStation face positions and shoulders.
export type Button = 'a' | 'b' | 'c' | 'd' | 'l' | 'r';
type Layout = Partial<Record<Button, number>>;
export const PAD_LABEL = ['×', '○', '□', '△', 'L1', 'R1'] as const;
const layouts: Record<string, Layout> = {
  ballDefence: { a: 2, c: 3, r: 5 }, pushOff: { a: 2, b: 1 }, tilePainter: { a: 2 },
  tankArena: { a: 2, b: 1, c: 3, l: 4, r: 5 }, crateToss: { a: 1, b: 2, c: 0, d: 3 },
  dashRace: { a: 2, b: 1, r: 5 }, dragonDrop: { a: 2 }, ringDing: { a: 0, b: 2, d: 3 },
  malletMash: { a: 2 }, kegKaboom: { a: 0, b: 2, c: 1 },
};
export function padLayout(game: string, variant?: string): Layout {
  if (game === 'tankArena' && variant === 'swamp') return { a: 2, b: 1, c: 3, d: 0, r: 5 };
  if (game === 'ballDefence' && variant === 'beach') return { a: 2, b: 0, c: 3, r: 5 };
  if (game === 'dashRace' && variant === 'splash') return { a: 2, b: 0, r: 5 };
  return layouts[game] ?? { a: 0, b: 1 };
}

/** A connected controller is labelled the way its own face buttons are printed. */
export type PadKind = 'xbox' | 'ps';
const PAD_NAMES: Record<PadKind, readonly string[]> = {
  ps: ['×', '○', '□', '△', 'L1', 'R1', 'L2', 'R2'],
  xbox: ['A', 'B', 'X', 'Y', 'LB', 'RB', 'LT', 'RT'],
};
const PAD_TINTS: Record<PadKind, readonly string[]> = { ps: ['x', 'o', 's', 't'], xbox: ['xa', 'xb', 'xx', 'xy'] };

export function connectedPad(): Gamepad | null {
  try { return [...(navigator.getGamepads?.() ?? [])].find((g) => g?.connected) ?? null; } catch { return null; }
}
/** Xbox pads (Microsoft vendor 045e) get letters; PlayStation pads (Sony 054c, DualShock/DualSense) get PS glyphs; anything else gets Xbox letters. */
export function padKind(pad = connectedPad()): PadKind | null {
  if (!pad) return null;
  if (/xbox|xinput|045e/i.test(pad.id)) return 'xbox';
  return /054c|playstation|dualshock|dualsense|wireless controller|ps[345]/i.test(pad.id) ? 'ps' : 'xbox';
}
export const padName = (index: number, kind: PadKind) => PAD_NAMES[kind][index] ?? `B${index}`;
export const padTint = (index: number, kind: PadKind) => PAD_TINTS[kind][index] ?? 'sh';
/** Browsers report a pad after its first button press; relabel the controls when one comes or goes. */
export function watchGamepads(refresh: () => void) {
  addEventListener('gamepadconnected', refresh);
  addEventListener('gamepaddisconnected', refresh);
}
