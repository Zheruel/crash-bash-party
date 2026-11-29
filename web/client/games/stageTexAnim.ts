// Stage texture animation, as the main game frame runs it: FUN_80092edc calls FUN_8001ddb4 -> FUN_80029100 on the
// level's stage pack (PTR_PTR_80058ad0) on every unpaused update. The t08 extra section holds two lists (tools/t08.py
// writes them to meta.json):
//  - texture_anims (FUN_80029100): phase += speed per update; frame = phase >> 8 (wrapping at frames * 256); LoadImage
//    copies that frame over the texture's VRAM, so every polygon using the texture shows it.
//  - texture_scrolls (FUN_80028f28): phase += speed per update (wrapping at height * 256); two MoveImage packets rebuild
//    the texture from its pristine copy so row y shows source row (y + (phase >> 8)) mod height.
import * as THREE from 'three';
import { ASSET_BASE } from '../crash';

interface Anim { frames: number; speed: number; phase: number; png: string[] }
interface Scroll { speed: number; phase: number; height: number }
interface TexMeta { dir: string; anims: Map<number, Anim>; scrolls: Map<number, Scroll> }

const metaCache = new Map<number, Promise<TexMeta | null>>();
const frameCache = new Map<string, THREE.Texture>();

/** The model's t08 folder comes from its glTF image URIs (`../textures/NNNN/texNNN.png`). */
function modelTexMeta(model: number): Promise<TexMeta | null> {
  let p = metaCache.get(model);
  if (!p) {
    p = (async () => {
      const gltf = await fetch(`${ASSET_BASE}models/${String(model).padStart(4, '0')}.gltf`).then(r => (r.ok ? r.json() : null)).catch(() => null);
      const images: { uri?: string; extras?: { sourceUri?: string } }[] = gltf?.images ?? [];
      const uri = images.map(image => image.extras?.sourceUri ?? image.uri).find(path => path?.includes('textures/'));
      const dir = uri?.match(/textures\/(\d{4})\//)?.[1];
      if (!dir) return null;
      const meta = await fetch(`${ASSET_BASE}textures/${dir}/meta.json`).then(r => (r.ok ? r.json() : null)).catch(() => null);
      if (!meta?.texture_anims && !meta?.texture_scrolls) return null;
      const anims = new Map<number, Anim>((meta.texture_anims ?? []).map((a: Anim & { tex: number }) => [a.tex, a]));
      const scrolls = new Map<number, Scroll>((meta.texture_scrolls ?? []).map((s: Scroll & { tex: number }) => [s.tex, s]));
      return { dir, anims, scrolls };
    })();
    metaCache.set(model, p);
  }
  return p;
}

function frameTexture(dir: string, png: string) {
  const key = `${dir}/${png}`;
  let t = frameCache.get(key);
  if (!t) {
    t = new THREE.TextureLoader().load(`${ASSET_BASE}textures/${key}`);
    t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.generateMipmaps = false;
    t.magFilter = t.minFilter = THREE.NearestFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
    frameCache.set(key, t);
  }
  return t;
}

interface Entry { mat: THREE.MeshBasicMaterial; dir: string; anim?: Anim; scroll?: Scroll }
let entries: Entry[] = [];
let updates = 0, acc = 0;

/** Animate the stage pack's materials under `root` (replaces the previous stage). */
export function registerStageTextures(root: THREE.Object3D, model: number) {
  entries = []; updates = 0; acc = 0;
  void modelTexMeta(model).then(meta => {
    if (!meta) return;
    const seen = new Set<THREE.Material>();
    root.traverse(node => {
      const mats = (node as THREE.Mesh).material;
      for (const m of (Array.isArray(mats) ? mats : mats ? [mats] : []) as THREE.MeshBasicMaterial[]) {
        if (seen.has(m) || !m.map) continue;
        seen.add(m);
        const tex = (m.userData as { texture_index?: number }).texture_index;
        if (tex === undefined) continue;
        const anim = meta.anims.get(tex), scroll = meta.scrolls.get(tex);
        if (!anim && !scroll) continue;
        if (scroll) { m.map.wrapT = THREE.RepeatWrapping; m.map.needsUpdate = true; }
        entries.push({ mat: m, dir: meta.dir, anim, scroll });
      }
    });
  });
}

const wrap = (v: number, n: number) => ((v % n) + n) % n;

/** One call per rendered frame; advances whole 30 Hz level updates. */
export function tickStageTextures(dt: number) {
  if (!entries.length) return;
  acc += dt * 30;
  const whole = Math.floor(acc);
  acc -= whole; updates += whole;
  for (const e of entries) {
    if (e.anim) {
      const f = wrap(Math.floor((e.anim.phase + updates * e.anim.speed) / 256), e.anim.frames);
      const t = frameTexture(e.dir, e.anim.png[f]);
      if (e.mat.map !== t) {
        if (e.scroll) { t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; }
        e.mat.map = t;
      }
    }
    if (e.scroll && e.mat.map) {
      const rows = wrap(Math.floor((e.scroll.phase + updates * e.scroll.speed) / 256), e.scroll.height);
      e.mat.map.offset.y = rows / e.scroll.height;
    }
  }
}
