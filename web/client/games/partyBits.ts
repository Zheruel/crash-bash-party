// Small shared helpers for the Ring Ding / Dragon Drop / Mallet Mash / Keg Kaboom views.
import * as THREE from 'three';
import type { ModelRef } from '../crash';
import { canvasTexture, catalogInstance, fitObject } from './kit';

/**
 * The purple "?" special crate of the disc (power-up crate). Lives in the Mallet Mash / Keg Kaboom file groups
 * (t29 0569 / 0583, identical to 0355 / 0333 elsewhere). Models 0569 / 0583 are the same mesh; 0569 is used here.
 */
export const SPECIAL_CRATE_REF: ModelRef = { model: 569 };

/** Procedural stand-in for the special crate. */
function proceduralCrate(size: number): THREE.Object3D {
  const g = new THREE.Group();
  const tex = canvasTexture(128, (c, s) => {
    c.fillStyle = '#8a3fd6'; c.fillRect(0, 0, s, s);
    c.strokeStyle = '#4b1f86'; c.lineWidth = s * 0.1; c.strokeRect(s * 0.05, s * 0.05, s * 0.9, s * 0.9);
    c.fillStyle = '#ffe14a'; c.font = `900 ${s * 0.7}px system-ui, sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.fillText('?', s / 2, s * 0.56);
  });
  const m = new THREE.Mesh(new THREE.BoxGeometry(size, size, size), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.6 }));
  m.position.y = size / 2;
  g.add(m);
  return g;
}

export function specialCrate(size = 1.3): THREE.Object3D {
  const inst = catalogInstance(SPECIAL_CRATE_REF);
  return inst ? fitObject(inst.root, size) : proceduralCrate(size);
}

/** Faceted jewel (octahedron) with a glossy emissive material. */
export function makeJewel(color: THREE.ColorRepresentation, size = 0.5): THREE.Object3D {
  const g = new THREE.Group();
  const col = new THREE.Color(color);
  const m = new THREE.Mesh(
    new THREE.OctahedronGeometry(size, 0),
    new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 0.55, roughness: 0.15, metalness: 0.2, flatShading: true }),
  );
  m.scale.set(0.8, 1.15, 0.8);
  m.name = 'spin';
  m.position.y = size * 1.15;
  g.add(m);
  return g;
}
