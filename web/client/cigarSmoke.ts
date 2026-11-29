import * as THREE from 'three';

// Keep the lit end attached to the animation, but let old smoke hang in world space.
const step = 1 / 24;
const samples = 44;
const strands = 2;
const rows = samples + 1;
const right = new THREE.Vector3();
const tip = new THREE.Vector3();
const bite = new THREE.Vector3();
const center = new THREE.Vector3();

function smokeMaterial() {
  const pixels = new Uint8Array(32 * 4);
  for (let i = 0; i < 32; i++) {
    const edge = Math.sin(Math.PI * i / 31);
    pixels.set([237, 235, 244, Math.round(255 * edge * edge)], i * 4);
  }
  const map = new THREE.DataTexture(pixels, 32, 1);
  map.magFilter = map.minFilter = THREE.LinearFilter;
  map.colorSpace = THREE.SRGBColorSpace;
  map.needsUpdate = true;
  return new THREE.MeshBasicMaterial({ map, transparent: true, vertexColors: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true });
}

class SmokeTrail {
  readonly mesh: THREE.Mesh;
  private points = Array.from({ length: samples }, () => new THREE.Vector3());
  private head = 0;
  private count = 0;
  private remainder = 0;
  private last = new THREE.Vector3();
  private phase = Math.random() * Math.PI * 2;
  private vertices = new THREE.BufferAttribute(new Float32Array(rows * strands * 2 * 3), 3).setUsage(THREE.DynamicDrawUsage);
  private colors = new THREE.BufferAttribute(new Float32Array(rows * strands * 2 * 4).fill(1), 4).setUsage(THREE.DynamicDrawUsage);

  constructor(readonly ember: THREE.Object3D, readonly scaleMarker: THREE.Object3D, material: THREE.MeshBasicMaterial) {
    const g = new THREE.BufferGeometry();
    const uv = [], indices = [];
    for (let i = 0; i < rows; i++) {
      for (let s = 0; s < strands; s++) {
        uv.push(0, 0.5, 1, 0.5);
        const a = (i * strands + s) * 2, b = a + strands * 2;
        if (i < samples) indices.push(a, a + 1, b, a + 1, b + 1, b);
      }
    }
    g.setAttribute('position', this.vertices);
    g.setAttribute('color', this.colors);
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(indices);
    g.setDrawRange(0, 0);
    this.mesh = new THREE.Mesh(g, material);
    this.mesh.name = 'Cigar smoke';
    this.mesh.frustumCulled = false;
  }

  update(dt: number, time: number) {
    this.ember.getWorldPosition(tip);
    const length = tip.distanceTo(this.scaleMarker.getWorldPosition(bite));
    if (!this.count || this.last.distanceTo(tip) > length * 12) {
      this.count = 0;
      this.remainder = step;
      this.last.copy(tip);
    }
    this.remainder += dt;
    while (this.remainder >= step) {
      this.remainder -= step;
      this.head = (this.head + 1) % samples;
      this.points[this.head].lerpVectors(this.last, tip, dt ? Math.max(0, 1 - this.remainder / dt) : 1);
      this.count = Math.min(samples, this.count + 1);
    }
    this.last.copy(tip);
    for (let i = 0; i <= this.count; i++) {
      const age = i ? (i - 1) * step + this.remainder : 0;
      const life = age / (samples * step);
      const origin = i ? this.points[(this.head - i + 1 + samples) % samples] : tip;
      for (let s = 0; s < strands; s++) {
        const curl = life * 9 - time * 1.8 + this.phase + s * 1.4;
        center.copy(origin);
        center.y += length * (2.8 * life + 0.22 * life * life);
        center.x += length * life * (0.48 + 0.48 * Math.sin(curl));
        center.z += length * life * (0.15 + 0.32 * Math.cos(curl));
        const width = length * (0.042 + life * (s ? 0.20 : 0.36));
        const alpha = (s ? 0.36 * life : 0.49) * (1 - life) ** 1.45;
        const v = (i * strands + s) * 2;
        this.vertices.setXYZ(v, center.x - right.x * width, center.y - right.y * width, center.z - right.z * width);
        this.vertices.setXYZ(v + 1, center.x + right.x * width, center.y + right.y * width, center.z + right.z * width);
        this.colors.setW(v, alpha);
        this.colors.setW(v + 1, alpha);
      }
    }
    this.vertices.needsUpdate = this.colors.needsUpdate = true;
    this.mesh.geometry.setDrawRange(0, this.count * strands * 6);
  }
}

/** Discovers visible model attachments in both miniature games and presentation scenes. */
export class CigarSmoke {
  readonly root = new THREE.Group();
  private material = smokeMaterial();
  private trails = new Map<THREE.Object3D, SmokeTrail>();
  private nextScan = 0;
  private time = 0;

  constructor(private scene: THREE.Scene) {
    this.root.name = 'Cigar effects';
    scene.add(this.root);
  }

  private remove(trail: SmokeTrail) {
    trail.mesh.removeFromParent();
    trail.mesh.geometry.dispose();
    this.trails.delete(trail.ember);
  }

  clear() {
    for (const trail of this.trails.values()) this.remove(trail);
    this.nextScan = 0;
  }

  update(dt: number, camera: THREE.Camera) {
    dt = Math.min(Math.max(0, dt), 0.12);
    this.time += dt;
    this.nextScan -= dt;
    if (this.nextScan <= 0) {
      this.nextScan = 0.20;
      this.scene.traverseVisible(node => {
        if (node.name !== 'CigarEmber' || this.trails.has(node)) return;
        const scale = node.parent?.getObjectByName('CigarSmokeScale');
        if (!scale) return;
        const trail = new SmokeTrail(node, scale, this.material);
        this.trails.set(node, trail);
        this.root.add(trail.mesh);
      });
    }
    if (!this.trails.size) return;
    camera.updateWorldMatrix(true, false);
    right.setFromMatrixColumn(camera.matrixWorld, 0).normalize();
    for (const trail of this.trails.values()) {
      let parent: THREE.Object3D | null = trail.ember;
      while (parent && parent !== this.scene && parent.visible) parent = parent.parent;
      if (parent === this.scene) trail.update(dt, this.time);
      else this.remove(trail);
    }
  }
}
