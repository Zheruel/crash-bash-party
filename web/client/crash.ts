// Crash Bash asset access for the game client. Everything visual that comes from the disc goes
// through here, driven by assets/catalog.json (see docs/catalog.md). Missing entries -> fallbacks.
import * as THREE from 'three';
import { guestPortraits, hasJensenVictory, jensenVictory } from './scene/jensenVictory';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone as cloneSkinned } from 'three/examples/jsm/utils/SkeletonUtils.js';

/** Where /assets lives (works under a GitHub Pages sub-path). */
export const ASSET_BASE = (import.meta.env?.BASE_URL ?? '/') + 'assets/';

export interface ModelRef {
  /** model file number, e.g. 776 -> assets/models/0776.gltf */
  model: number;
  /** uniform scale applied after unit conversion (1 = as decoded) */
  scale?: number;
  /** offset applied after scaling, world units */
  offset?: [number, number, number];
  /** yaw in radians so the model faces +z at rest */
  yaw?: number;
  /** animation clip indices by role (idle, run, win, lose, ...) */
  anims?: Record<string, number>;
  /** only show these mesh part names (e.g. ["part0","part3"]) */
  parts?: string[];
}

export interface CharEntry extends ModelRef {
  id: string; // matches shared/look.ts CHARACTERS[].id
  name: string;
  /** height in world units after scale (for camera/labels) */
  height?: number;
  /** optional portrait image path relative to assets/ */
  portrait?: string;
  /** per-minigame model variants of this character: pogo, polarBear, tank (tank = driver bust only) */
  variants?: Record<string, ModelRef>;
}

export interface Catalog {
  characters: CharEntry[];
  /** keyed by MiniGame id (ballDefence, pushOff, tilePainter, tankArena, crateToss, dashRace) and 'board' */
  arenas: Record<string, ModelRef & { extra?: ModelRef[] }>;
  /** crate, ball, tank, wumpa, crystal, trophy, ... */
  props: Record<string, ModelRef>;
  /** music / sfx file references (optional) */
  audio?: Record<string, string>;
}

const EMPTY: Catalog = { characters: [], arenas: {}, props: {} };
let catalog: Catalog = EMPTY;
let catalogP: Promise<Catalog> | null = null;
const cache = new Map<number, Promise<{ scene: THREE.Object3D; anims: THREE.AnimationClip[] } | null>>();
const loader = new GLTFLoader();

/** One stage file per mini-game, owned by whoever tunes that game. Missing files are fine. */
const STAGE_FILES = ['ballDefence', 'pushOff', 'tilePainter', 'tankArena', 'crateToss', 'dashRace', 'ringDing', 'dragonDrop', 'malletMash', 'kegKaboom', 'podium'];

export function loadCatalog(): Promise<Catalog> {
  catalogP ??= fetch(ASSET_BASE + 'catalog.json')
    .then((r) => (r.ok ? r.json() : EMPTY))
    .catch(() => EMPTY)
    .then(async (c: Catalog) => {
      // per-game stage files (assets/stages/<gameId>.json: { arenas?, props? }) override catalog.json
      const parts = await Promise.all(STAGE_FILES.map((id) => fetch(`${ASSET_BASE}stages/${id}.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null)));
      const merged: Catalog = { ...EMPTY, ...c, arenas: { ...(c.arenas ?? {}) }, props: { ...(c.props ?? {}) } };
      for (const p of parts) {
        if (!p) continue;
        Object.assign(merged.arenas, p.arenas ?? {});
        Object.assign(merged.props, p.props ?? {});
      }
      return (catalog = merged);
    });
  return catalogP;
}
export const getCatalog = () => catalog;
export const charEntry = (id: string) => catalog.characters.find((c) => c.id === id);

/**
 * PS1-faithful material (unlit). Colour maths happens in "PS1 space": raw 8-bit values as the GPU saw them.
 *  - texture PNGs are raw (NoColorSpace), COLOR_0 is the raw PS1 vertex colour / 255 (0x80 = neutral);
 *  - textured: out = clamp(texel * vc / 128) (x2 modulation, so vc up to 255 over-brightens);
 *    untextured Gouraud: out = vc;
 *  - the result is converted to linear only when the renderer outputs sRGB, so the pixel on screen equals the
 *    PS1 value either way (sRGB output or LinearSRGB pass-through as the asset viewer uses). Blending then
 *    happens on the encoded framebuffer, i.e. in PS1 space too;
 *  - semi-transparent parts (material extras semi_transparent/abr) use the four GPU blend modes.
 */
export const nativeRaster = { value: false };

class DiscMaterial extends THREE.MeshBasicMaterial {
  override copy(source: this): this {
    super.copy(source);
    this.defines = { ...source.defines };
    this.onBeforeCompile = source.onBeforeCompile;
    this.customProgramCacheKey = source.customProgramCacheKey;
    return this;
  }
}

export function ps1Material(src: THREE.Material, nativeFacing = false): THREE.Material {
  const s = src as THREE.MeshStandardMaterial;
  const x = (src.userData ?? {}) as { textured?: boolean; semi_transparent?: boolean; abr?: number };
  if (s.map) {
    s.map.colorSpace = THREE.NoColorSpace;
    s.map.magFilter = THREE.NearestFilter;
    s.map.minFilter = THREE.NearestFilter;
    s.map.generateMipmaps = false;
    // PS1 UVs never wrap: a UV on the far edge must not sample the opposite edge (seams along quad borders)
    s.map.wrapS = s.map.wrapT = THREE.ClampToEdgeWrapping;
  }
  const m = new DiscMaterial({ map: s.map ?? null, vertexColors: true, side: THREE.DoubleSide, alphaTest: s.map ? 0.5 : 0 });
  m.name = src.name;
  m.userData = { ...src.userData, hadMap: !!s.map };
  if (x.semi_transparent) {
    m.transparent = true;
    m.depthWrite = false;
    m.blending = THREE.CustomBlending;
    m.blendEquationAlpha = THREE.AddEquation;
    m.blendSrcAlpha = THREE.ZeroFactor;
    m.blendDstAlpha = THREE.OneFactor;
    switch (x.abr ?? 0) {
      case 1: // B + F
        m.blendEquation = THREE.AddEquation; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneFactor; break;
      case 2: // B - F
        m.blendEquation = THREE.ReverseSubtractEquation; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneFactor; break;
      case 3: // B + 0.25 F
        m.blendEquation = THREE.AddEquation; m.blendSrc = THREE.ConstantAlphaFactor; m.blendDst = THREE.OneFactor; m.blendAlpha = 0.25; break;
      default: // 0.5 B + 0.5 F
        m.blendEquation = THREE.AddEquation; m.blendSrc = THREE.ConstantAlphaFactor; m.blendDst = THREE.ConstantAlphaFactor; m.blendAlpha = 0.5;
    }
  }
  // textured without a texture (bit-15 ids past the paired t08, source unknown): treat the texel as mid grey
  m.defines = { PS1_X2: x.textured && s.map ? '(255.0 / 128.0)' : '1.0' };
  if (nativeFacing) m.defines.PS1_FACE = 1;
  m.onBeforeCompile = (sh, renderer) => {
    sh.uniforms.nativeRaster = nativeRaster;
    const raster = `uniform bool nativeRaster;
      #ifdef PS1_FACE
        varying float vPs1Facing;
      #endif
    `;
    sh.vertexShader = raster + `#ifdef PS1_FACE
      attribute float ps1Facing;
    #endif
    ` + sh.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
      #ifdef PS1_FACE
        vPs1Facing = ps1Facing;
      #endif
      if (nativeRaster) {
        if (gl_Position.w > 0.0) {
          vec2 pixels = vec2(256.0, 120.0);
          gl_Position.xy = floor(gl_Position.xy / gl_Position.w * pixels + 0.5) * gl_Position.w / pixels;
        }
        // Cancel perspective interpolation for both parts of the PS1 textured Gouraud packet.
        #ifdef USE_MAP
          vMapUv *= gl_Position.w;
        #endif
        #if defined( USE_COLOR ) || defined( USE_COLOR_ALPHA )
          vColor.rgb *= gl_Position.w;
        #endif
      }`);
    sh.fragmentShader = raster + sh.fragmentShader.replace('#include <map_fragment>',
      THREE.ShaderChunk.map_fragment.replace('map, vMapUv', 'map, nativeRaster ? vMapUv * gl_FragCoord.w : vMapUv'));
    const srgbOut = renderer.outputColorSpace === THREE.SRGBColorSpace;
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        #ifdef PS1_FACE
          if (vPs1Facing > 0.5 && gl_FrontFacing != (vPs1Facing > 1.5)) discard;
        #endif`)
      .replace('#include <color_fragment>', `#if defined( USE_COLOR ) || defined( USE_COLOR_ALPHA )
        diffuseColor.rgb *= vColor.rgb * (nativeRaster ? gl_FragCoord.w : 1.0) * PS1_X2;
      #endif`)
      .replace('#include <opaque_fragment>', `outgoingLight = clamp( outgoingLight, 0.0, 1.0 );
if (nativeRaster) {
  const mat4 dither = mat4(-4., 2., -3., 3., 0., -2., 1., -1., -3., 3., -4., 2., 1., -1., 0., -2.);
  ivec2 pixel = ivec2(gl_FragCoord.xy);
  float bias = dither[pixel.x & 3][(239 - pixel.y) & 3];
  outgoingLight = floor(clamp(outgoingLight * 255.0 + bias, 0.0, 255.0) / 8.0) / 31.0;
}
${srgbOut ? 'outgoingLight = mix( pow( outgoingLight * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), outgoingLight * 0.0773993808, vec3( lessThanEqual( outgoingLight, vec3( 0.04045 ) ) ) );' : ''}
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'ps1';
  return m;
}

function applyDiscMaterial(mesh: THREE.Mesh) {
  const geometry = mesh.geometry;
  const facing: string | undefined = geometry.userData.ps1Facing;
  const nativeFacing = typeof facing === 'string' && !geometry.index
    && facing.length * 3 === geometry.attributes.position.count;
  if (nativeFacing) {
    const sides = new Uint8Array(facing.length * 3);
    for (let i = 0; i < facing.length; i++) sides.fill(Number(facing[i]), i * 3, i * 3 + 3);
    geometry.setAttribute('ps1Facing', new THREE.BufferAttribute(sides, 1));
  }
  mesh.material = Array.isArray(mesh.material)
    ? mesh.material.map(material => ps1Material(material, nativeFacing))
    : ps1Material(mesh.material, nativeFacing);
}

function loadModel(id: number) {
  let p = cache.get(id);
  if (!p) {
    p = loader
      .loadAsync(`${ASSET_BASE}models/${String(id).padStart(4, '0')}.gltf`)
      .then((g) => {
        g.scene.traverse((o) => {
          const m = o as THREE.Mesh;
          if (m.isMesh) applyDiscMaterial(m);
        });
        return { scene: g.scene, anims: g.animations };
      })
      .catch(() => null);
    cache.set(id, p);
  }
  return p;
}

// ---- dev-only T-pose detector (stripped from production builds). Read by scripts/pose-sweep.mjs.
export interface TPoseRecord { model: number; kind: 'bind' | 'stray' | 'role-miss' | 'word-miss' | 'hidden'; role: string; word: number | null; game: string; count: number }
let devGameId = '';
/** Dev only: which mini-game / variant is on screen, stamped on every record. */
export function devSetGame(id: string) { if (import.meta.env.DEV) devGameId = id; }
function devRecord(model: number, kind: TPoseRecord['kind'], role: string, word: number | null) {
  const w = window as unknown as { __tposes?: TPoseRecord[] };
  const list = (w.__tposes ??= []);
  const hit = list.find((r) => r.model === model && r.kind === kind && r.role === role && r.word === word && r.game === devGameId);
  if (hit) hit.count++;
  else list.push({ model, kind, role, word, game: devGameId, count: 1 });
}

/** A placed model instance. `root` is what you add to the scene; play() switches animation roles. */
export class ModelInstance {
  readonly root = new THREE.Group();
  private model?: THREE.Object3D;
  private mixer: THREE.AnimationMixer | null = null;
  private clips: THREE.AnimationClip[] = [];
  private action: THREE.AnimationAction | null = null;
  private role = '';
  private groupClips = new Map<number, { clip: number; part: string }>();
  private activePart: string | null = null;
  private modelParts: { mesh: THREE.Mesh; name: string; visible: boolean }[] = [];
  private lastWord: number | null = null;
  private driven = false;
  private victoryCostume?: ReturnType<typeof jensenVictory>;
  constructor(public ref: ModelRef | null) {}

  /** Dev only: a model with clips that is on screen with nothing playing and no part shown is in bind pose (a T-pose). */
  private devCheck() {
    if (!import.meta.env.DEV || !this.model || !this.clips.length || !this.driven) return;
    if (!this.model.visible) return;
    for (let o: THREE.Object3D | null = this.root; o; o = o.parent) if (!o.visible) return;
    if (!this.action && this.activePart === null) { devRecord(this.ref?.model ?? -1, 'bind', this.role, this.lastWord); return; }
    // With no parts filter, a part on screen that the playing clip does not drive is a stray body in bind pose (a T-posing copy).
    const driven = this.action ? /^group\d+_(part\d+)/.exec(this.action.getClip().name)?.[1] : this.activePart;
    if (driven && !this.ref?.parts && this.modelParts.some(p => p.name !== driven && p.mesh.visible))
      devRecord(this.ref?.model ?? -1, 'stray', this.role, this.lastWord);
  }

  /** Fill from cache (must be preloaded) or return false so the caller can show a fallback. */
  build(): boolean {
    const loaded = peeked.get(this.ref?.model ?? -1) ?? null;
    if (!loaded || !this.ref) return false;
    const inner = cloneSkinned(loaded.scene);
    this.model = inner;
    if (this.ref.parts) inner.traverse((o) => { if ((o as THREE.Mesh).isMesh) o.visible = this.ref!.parts!.includes(o.name) || this.ref!.parts!.includes(o.parent?.name ?? ''); });
    const s = this.ref.scale ?? 1;
    inner.scale.multiplyScalar(s);
    if (this.ref.offset) inner.position.set(...this.ref.offset);
    inner.rotation.y = this.ref.yaw ?? 0;
    this.root.add(inner);
    this.clips = loaded.anims;
    this.clips.forEach((clip, index) => {
      const match = /^group(\d+)_(part\d+)/.exec(clip.name);
      if (match) this.groupClips.set(Number(match[1]), { clip: index, part: match[2] });
    });
    // A render word draws one part, so every model tracks its parts. An actor (a ref with a role map) with no parts filter
    // shows only the parts its role clips drive: the others are alternate bodies (a kart's spare driver) in bind pose.
    const roleParts = !this.ref.parts && this.ref.anims
      ? new Set(Object.values(this.ref.anims).map(i => /^group\d+_(part\d+)/.exec(this.clips[i]?.name ?? '')?.[1]).filter(Boolean))
      : null;
    inner.traverse((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh) return;
      const name = /^part\d+$/.test(mesh.name) ? mesh.name : mesh.parent?.name ?? '';
      if (!/^part\d+$/.test(name)) return;
      if (roleParts?.size) mesh.visible = roleParts.has(name);
      this.modelParts.push({ mesh, name, visible: mesh.visible });
    });
    this.victoryCostume = jensenVictory(this.ref.model, inner, peeked.get(guestPortraits)?.scene);
    if (this.clips.length) this.mixer = new THREE.AnimationMixer(inner);
    return true;
  }

  play(role: string, fade = 0.15) {
    if (this.model) this.model.visible = true;
    this.showPart(null);
    if (import.meta.env.DEV) this.driven = true;
    if (!this.mixer || role === this.role) { this.devCheck(); return; }
    let idx = this.ref?.anims?.[role];
    let clip = idx != null ? this.clips[idx] : undefined;
    if (!clip) {
      if (import.meta.env.DEV) devRecord(this.ref?.model ?? -1, 'role-miss', role, this.lastWord);
      // A role this model lacks keeps the pose already showing. Only when nothing has ever shown (the model would sit in
      // bind pose, a T-pose) start the idle clip, or the first clip of a model with no anims map.
      if (this.action || this.activePart !== null) { this.devCheck(); return; }
      idx = this.ref?.anims?.idle ?? 0;
      clip = this.clips[idx];
      if (!clip) { this.devCheck(); return; }
      role = 'idle';
      if (role === this.role) { this.devCheck(); return; }
    }
    this.role = role;
    this.victoryCostume?.(idx === this.ref?.anims?.victory);
    const next = this.mixer.clipAction(clip);
    if (next === this.action && this.posed < 0) return;
    const previous = this.action;
    this.posed = -1;
    next.reset().setLoop(THREE.LoopRepeat, Infinity).setEffectiveWeight(1).play();
    next.clampWhenFinished = false;
    if (previous && previous !== next && fade > 0) {
      next.fadeIn(fade);
      previous.fadeOut(fade);
    } else if (previous !== next) previous?.stop();
    this.action = next;
    this.devCheck();
  }

  clipTicks(clip: number) { return (this.clips[clip]?.duration ?? 0) * 30; }

  /** Show one frame of a clip by index (30 fps frames, may be fractional): the real game's own anim scripts drive this. */
  pose(clip: number, frame: number, loop = false) {
    const c = this.clips[clip];
    if (!this.mixer || !c) return;
    if (this.model) this.model.visible = true;
    if (this.posed !== clip || !this.action) {
      this.mixer.stopAllAction();
      this.action = this.mixer.clipAction(c);
      this.action.reset().setLoop(THREE.LoopOnce, 1).setEffectiveWeight(1).play();
      this.action.clampWhenFinished = true;
      this.posed = clip;
      this.role = '';
    }
    const time = Math.max(0, frame / 30);
    this.action.time = loop && c.duration > 0 ? time % c.duration : Math.min(time, c.duration);
    this.mixer.update(0);
    this.victoryCostume?.(clip === this.ref?.anims?.victory, frame);
    if (import.meta.env.DEV) { this.driven = true; this.devCheck(); }
  }
  private posed = -1;

  private showPart(part: string | null) {
    if (part === this.activePart) return;
    for (const p of this.modelParts) p.mesh.visible = part ? p.name === part : p.visible;
    this.activePart = part;
  }

  /** A PS1 render word selects either a static part or an animation group and frame. */
  nativePose(word: number): boolean {
    if (!this.model) return false;
    if (import.meta.env.DEV) { this.lastWord = word; this.driven = true; }
    const ok = this.nativePoseInner(word);
    if (import.meta.env.DEV) {
      // models with named clips only (the custom base rigs) are never addressed by word: the kit falls back to roles
      if (!ok && this.groupClips.size) devRecord(this.ref?.model ?? -1, 'word-miss', this.role, word);
      this.devCheck();
    }
    return ok;
  }

  private nativePoseInner(word: number): boolean {
    if (!this.model) return false;
    if ((word & 0xe000) === 0x2000) {
      const part = 'part' + ((word & 0x1fff) - 1);
      if (!this.modelParts.some(p => p.name === part)) return false;
      if (this.action) {
        this.mixer?.stopAllAction();
        this.action = null;
        this.posed = -1;
        this.role = '';
      }
      this.victoryCostume?.(false);
      this.showPart(part);
      this.model.visible = true;
      return true;
    }
    const group = this.groupClips.get((word & 0x1fff) >> 7);
    if (!group || (word & 0xe000) !== 0x4000) return false;
    const frame = word & 127;
    const frames = this.clips[group.clip].userData.frames;
    // The disc submits no geometry when a word exceeds the group's frame table.
    if (typeof frames === 'number' && frame >= frames) {
      if (import.meta.env.DEV) devRecord(this.ref?.model ?? -1, 'hidden', this.role, word);
      this.model.visible = false;
      return true;
    }
    this.showPart(this.modelParts.length ? group.part : null);
    this.pose(group.clip, frame);
    return true;
  }

  /**
   * Node flag 0x400000 (FUN_80019a60): an animated word keeps its vertex frames but takes the faces (texture, UVs and
   * colours) of static part word `word` (node +0x8e). Primitives pair up by corner count and facing. Returns false when
   * the model has no such part; `null` restores the normal faces.
   */
  staticSkin(word: number | null): boolean {
    const part = word === null ? null : 'part' + ((word & 0xfff) - 1);
    if (part === this.skinPart) return this.skinned.length > 0 || part === null;
    for (const s of this.skinned) { s.mesh.geometry = s.geometry; s.mesh.material = s.material; }
    this.skinned = [];
    this.skinPart = part;
    if (part === null) return true;
    const source = this.modelParts.filter(p => p.name === part).map(p => p.mesh);
    const used = new Set<THREE.Mesh>();
    for (const { mesh, name } of this.modelParts) {
      if (name === part) continue;
      const geometry = mesh.geometry, count = geometry.attributes.position.count, facing = geometry.userData.ps1Facing;
      const from = source.find(s => !used.has(s) && s.geometry.attributes.position.count === count && s.geometry.userData.ps1Facing === facing);
      if (!from || !from.geometry.attributes.color) continue;
      used.add(from);
      let pairs = skinCache.get(geometry);
      if (!pairs) skinCache.set(geometry, pairs = new Map());
      let skin = pairs.get(from.geometry);
      if (!skin) {
        skin = geometry.clone();
        skin.setAttribute('color', from.geometry.attributes.color);
        if (from.geometry.attributes.uv) skin.setAttribute('uv', from.geometry.attributes.uv);
        pairs.set(from.geometry, skin);
      }
      this.skinned.push({ mesh, geometry, material: mesh.material });
      mesh.geometry = skin;
      mesh.material = from.material;
    }
    return this.skinned.length > 0;
  }
  private skinPart: string | null = null;
  private skinned: { mesh: THREE.Mesh; geometry: THREE.BufferGeometry; material: THREE.Material | THREE.Material[] }[] = [];

  update(dt: number) {
    this.mixer?.update(dt);
    this.devCheck();
  }
}
/** Static-skin geometries per (animated, static) geometry pair; they share the shared model's buffers. */
const skinCache = new WeakMap<THREE.BufferGeometry, Map<THREE.BufferGeometry, THREE.BufferGeometry>>();

// loadModel() resolves into this map so build() can be synchronous after preload().
const peeked = new Map<number, { scene: THREE.Object3D; anims: THREE.AnimationClip[] }>();
async function track(id: number) {
  const v = await loadModel(id);
  if (v) peeked.set(id, v);
  return v;
}

/** Convenience: instance of a catalog ref, or `fallback()` wrapped in a ModelInstance-like group. */
export function instance(ref: ModelRef | undefined, fallback: () => THREE.Object3D): ModelInstance {
  const mi = new ModelInstance(ref ?? null);
  if (!mi.build()) mi.root.add(fallback());
  return mi;
}

/** Preload a set of refs so instance() can build synchronously. */
export async function ready(refs: (ModelRef | undefined)[]): Promise<void> {
  await loadCatalog();
  const ids = new Set(refs.filter((r): r is ModelRef => !!r).map(r => r.model));
  if ([...ids].some(hasJensenVictory)) ids.add(guestPortraits);
  await Promise.all([...ids].map(track));
}
