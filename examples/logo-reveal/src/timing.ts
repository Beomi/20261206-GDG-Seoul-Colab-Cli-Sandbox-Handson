// All beats in frames @ 30fps. tools/make_sound.py uses the same numbers.
export const FPS = 30;
export const DURATION = 240; // 8s

export const F = {
  rulerIn: 0, // 0–0.6s ruler fades in
  fall: 18, // 0.6s ball enters upper left
  contact: 48, // 1.6s squash on the ruler
  rebound: 50, // leaves the ruler
  apex: 81, // 2.7s top of the bounce, handles snap
  land: 93, // 3.1s ball becomes the period, wordmark slams
  ringsOut: 150, // 5s rings gone
  type: 150, // 5–5.5s subtitle types on
};

// Ball path relative to the final dot position (px, y down).
export const P = {
  start: { x: -1250, y: -660 },
  contact: { x: -560, y: 0 },
  apex: { x: -250, y: -400 },
  land: { x: 0, y: 0 },
};

export const SUBTITLE = "gdg seoul.ai";
export const TYPE_STEP = 1.25; // frames per letter
