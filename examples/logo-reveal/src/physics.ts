import { F, P } from "./timing";

export type Vec = { x: number; y: number };
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const clamp01 = (t: number) => Math.min(1, Math.max(0, t));

// Ball center (relative to the final dot) at a fractional frame.
export const ballAt = (f: number): Vec => {
  if (f <= F.contact) {
    // Fall: constant horizontal speed, accelerating vertical drop (gravity).
    const t = clamp01((f - F.fall) / (F.contact - F.fall));
    return { x: lerp(P.start.x, P.contact.x, t), y: lerp(P.start.y, P.contact.y, t * t) };
  }
  if (f <= F.rebound) return P.contact; // squash, glued to the ruler
  if (f <= F.apex) {
    // Rebound: decelerate into the apex.
    const t = clamp01((f - F.rebound) / (F.apex - F.rebound));
    return { x: lerp(P.contact.x, P.apex.x, t), y: P.apex.y * (1 - (1 - t) * (1 - t)) };
  }
  // Drop: accelerate from the apex into the logo.
  const t = clamp01((f - F.apex) / (F.land - F.apex));
  return { x: lerp(P.apex.x, P.land.x, t), y: P.apex.y * (1 - t * t) };
};

export const velocityAt = (f: number): Vec => {
  const a = ballAt(f - 0.5);
  const b = ballAt(f + 0.5);
  return { x: b.x - a.x, y: b.y - a.y };
};
