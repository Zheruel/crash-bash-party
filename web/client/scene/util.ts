import * as THREE from 'three';

export function canvasTex(w: number, h: number, draw: (g: CanvasRenderingContext2D, w: number, h: number) => void, nearest = false): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d')!, w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  if (nearest) { t.magFilter = THREE.NearestFilter; t.minFilter = THREE.NearestFilter; t.generateMipmaps = false; }
  t.anisotropy = 4;
  return t;
}

export const FONT = '"Almendra SC", Georgia, serif';

/** Name plate sprite (always faces the camera): dark panel, olive border, orange lettering like the game's menus. */
export function labelSprite(text: string, hex: string): THREE.Sprite {
  const tex = canvasTex(512, 128, (g, w, h) => {
    g.font = `700 60px ${FONT}`;
    const label = text.toUpperCase();
    const tw = Math.min(w - 40, g.measureText(label).width + 56);
    const x = (w - tw) / 2;
    g.fillStyle = 'rgba(2,10,14,.85)';
    g.fillRect(x, 16, tw, h - 32);
    g.lineWidth = 5; g.strokeStyle = '#cfd024'; g.strokeRect(x, 16, tw, h - 32);
    g.fillStyle = hex; g.fillRect(x, h - 24, tw, 8);
    g.textAlign = 'center'; g.textBaseline = 'middle';
    const gr = g.createLinearGradient(0, 24, 0, 84);
    gr.addColorStop(0, '#fff8d0'); gr.addColorStop(0.5, '#ffb23a'); gr.addColorStop(1, '#f0561a');
    g.lineJoin = 'round'; g.lineWidth = 7; g.strokeStyle = '#100300';
    g.strokeText(label, w / 2, h / 2 - 6, w - 80);
    g.fillStyle = gr;
    g.fillText(label, w / 2, h / 2 - 6, w - 80);
  });
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  s.scale.set(3.2, 0.8, 1);
  s.renderOrder = 10;
  return s;
}

export const ease = {
  out: (t: number) => 1 - Math.pow(1 - t, 3),
  inOut: (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
  back: (t: number) => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); },
};
export const clamp01 = (t: number) => Math.min(1, Math.max(0, t));
