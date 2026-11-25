// `import { scene } from '@motion'` — everything a scene.tsx needs. Remotion itself is importable too ('remotion', '@remotion/paths').
export { scene, component, objects, useK, makeKit, clamp, E, componentNames } from './kit';
export type { Kit, Pt, O, Spec, CompClock } from './kit';
export { makeRoot } from './root';
export { THREE } from './three';
export type { ThreeOpts } from './three';
export * as macro from './looks/macro';
export * as sketch from './looks/sketch';
export * as seedling from './models/seedling';
