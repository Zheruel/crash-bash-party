// Render catalog props into cached menu icons.
import * as THREE from 'three';
import { getCatalog, ModelInstance } from '../crash';

let renderer: THREE.WebGLRenderer | null = null;
const SIZE = 160;

export function initPropIcons(r: THREE.WebGLRenderer) { renderer = r; }
export function resetPropIcons() { iconCache.clear(); }

const iconCache = new Map<string, string>();
/** Icon rendered from a catalog prop model (e.g. 'wumpa', 'crystal'); '' when the catalog has no such prop. */
export function propIcon(name: string): string {
  const hit = iconCache.get(name);
  if (hit != null) return hit;
  let url = '';
  const ref = getCatalog().props?.[name];
  if (ref) {
    try {
      const mi = new ModelInstance(ref);
      if (mi.build()) {
        // A single trophy is part 0 of the entire HUD mesh pack. Frame that part alone.
        const part = ref.parts?.length === 1 ? mi.root.getObjectByName(ref.parts[0]) : null;
        if (part) {
          const group = new THREE.Group();
          group.attach(part);
          url = shot(group);
        } else url = shot(mi.root);
      }
    } catch (e) { console.warn('icon failed', name, e); }
  }
  if (url) iconCache.set(name, url);
  return url;
}

function shot(model: THREE.Object3D): string {
  const r = renderer;
  if (!r) return '';
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a7a6a, 2.2));
  const sun = new THREE.DirectionalLight(0xffffff, 2);
  sun.position.set(2, 4, 5);
  scene.add(sun);
  scene.add(model);
  scene.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(model, true);
  const size = box.getSize(new THREE.Vector3());
  if (!isFinite(size.y) || size.y <= 0) return '';
  const regionH = Math.max(size.y, size.x, size.z);
  const cy = (box.min.y + box.max.y) / 2;
  const cx = (box.min.x + box.max.x) / 2;
  const cam = new THREE.PerspectiveCamera(28, 1, 0.1, 100);
  const dist = (regionH * 0.5) / Math.tan((28 * Math.PI) / 360) * 1.12;
  cam.position.set(cx + dist * 0.18, cy + dist * 0.1, (box.min.z + box.max.z) / 2 + dist);
  cam.lookAt(cx, cy, (box.min.z + box.max.z) / 2);

  const rt = new THREE.WebGLRenderTarget(SIZE, SIZE, { samples: 4, colorSpace: THREE.SRGBColorSpace });
  const prevRT = r.getRenderTarget();
  const prevAlpha = r.getClearAlpha();
  const prevColor = new THREE.Color();
  r.getClearColor(prevColor);
  r.setRenderTarget(rt);
  r.setClearColor(0x000000, 0);
  r.clear();
  r.render(scene, cam);
  const buf = new Uint8Array(SIZE * SIZE * 4);
  r.readRenderTargetPixels(rt, 0, 0, SIZE, SIZE, buf);
  r.setRenderTarget(prevRT);
  r.setClearColor(prevColor, prevAlpha);
  rt.dispose();

  const cv = document.createElement('canvas');
  cv.width = cv.height = SIZE;
  const g = cv.getContext('2d')!;
  const img = g.createImageData(SIZE, SIZE);
  for (let y = 0; y < SIZE; y++) img.data.set(buf.subarray((SIZE - 1 - y) * SIZE * 4, (SIZE - y) * SIZE * 4), y * SIZE * 4);
  g.putImageData(img, 0, 0);
  return cv.toDataURL('image/png');
}
