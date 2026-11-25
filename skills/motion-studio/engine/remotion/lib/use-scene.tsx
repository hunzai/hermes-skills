// The built-in scene that runs ONE library component (spec.use = {name, t0, t1, opts}): the intro sting, the notice,
// the end card, social images and `motion components test` all render through it, from one shared bundle.
import { scene } from './kit';

export default scene((t, k) => {
  const u = k.spec.use;
  if (!u) throw new Error('use-scene: props have no "use" block');
  return k.use(u.name, u.t0 ?? 0, u.t1 ?? null, u.opts || {});
});
