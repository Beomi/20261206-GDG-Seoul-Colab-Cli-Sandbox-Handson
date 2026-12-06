import { loadFont as loadMono } from "@remotion/google-fonts/JetBrainsMono";
import { loadFont as loadSans } from "@remotion/google-fonts/Montserrat";
import { Audio } from "@remotion/media";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import {
  AbsoluteFill,
  continueRender,
  delayRender,
  Easing,
  interpolate,
  random,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { ballAt, velocityAt, Vec } from "./physics";
import { F, P, SUBTITLE, TYPE_STEP } from "./timing";

const { fontFamily: SANS } = loadSans("normal", { weights: ["900"], subsets: ["latin"] });
const { fontFamily: MONO } = loadMono("normal", { weights: ["400"], subsets: ["latin"] });

const BG = "#0F0F11";
const RED = "#FF3311";
const ORANGE = "#FF6B35";
const FONT_SIZE = 168;
const DOT = Math.round(FONT_SIZE * 0.2); // ball diameter = the period
const R = DOT / 2;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

const bloom = (px: number) => `drop-shadow(0 0 ${px * 0.35}px ${RED}) drop-shadow(0 0 ${px}px rgba(255,90,40,0.55))`;

/* Film grain + vignette */
const Grain: React.FC = () => {
  const frame = useCurrentFrame();
  return (
    <>
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 35%, rgba(0,0,0,0.82) 100%)" }} />
      <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, opacity: 0.32, mixBlendMode: "overlay" }}>
        <filter id="grain" x="0" y="0" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={frame % 97} stitchTiles="stitch" />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="100%" height="100%" filter="url(#grain)" />
      </svg>
    </>
  );
};

/* Thin timeline ruler on the baseline */
const Ruler: React.FC<{ y: number; fadeOut: number }> = ({ y, fadeOut }) => {
  const frame = useCurrentFrame();
  const grow = interpolate(frame, [F.rulerIn, F.fall], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const ticks = [];
  for (let x = 60; x <= 1860; x += 30) {
    const major = (x - 960) % 150 === 0;
    const reveal = interpolate(frame, [4 + Math.abs(x - 960) / 90, 10 + Math.abs(x - 960) / 90], [0, 1], clamp);
    ticks.push(
      <line key={x} x1={x} x2={x} y1={y} y2={y - (major ? 16 : 7)} stroke="#d8d8de" strokeOpacity={(major ? 0.55 : 0.28) * reveal} strokeWidth={1} />,
    );
    if (major) {
      ticks.push(
        <text key={`t${x}`} x={x + 5} y={y - 22} fill="#8a8a94" fillOpacity={0.6 * reveal} fontFamily={MONO} fontSize={12} letterSpacing={1}>
          {String(Math.round((x - 60) / 7.5)).padStart(3, "0")}
        </text>,
      );
    }
  }
  return (
    <g opacity={fadeOut}>
      <line x1={960 - 900 * grow} x2={960 + 900 * grow} y1={y} y2={y} stroke="#e6e6ea" strokeOpacity={0.5} strokeWidth={1} />
      {ticks}
    </g>
  );
};

const Diamond: React.FC<{ at: Vec; from: number; size?: number; filled?: boolean }> = ({ at, from, size = 15, filled }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: frame - from, fps, config: { damping: 11, stiffness: 260, mass: 0.5 } });
  if (frame < from) return null;
  return (
    <rect
      x={-size / 2}
      y={-size / 2}
      width={size}
      height={size}
      transform={`translate(${at.x} ${at.y}) rotate(45) scale(${s})`}
      fill={filled ? ORANGE : BG}
      stroke={ORANGE}
      strokeWidth={2}
    />
  );
};

export const LogoReveal: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Measure where the period sits once the fonts are in, so the ball lands exactly on it.
  const rootRef = useRef<HTMLDivElement>(null);
  const slotRef = useRef<HTMLSpanElement>(null);
  const [handle] = useState(() => delayRender("measure logo"));
  const [dot, setDot] = useState<Vec | null>(null);
  const measure = useCallback(async () => {
    await document.fonts.load(`900 ${FONT_SIZE}px ${SANS}`);
    await document.fonts.ready;
    // Wait until the ghost row is laid out, then sum offsets up to the root.
    // Offsets ignore CSS transforms, so Studio zoom and --scale do not matter.
    for (let tries = 0; tries < 120; tries++) {
      const slot = slotRef.current;
      const root = rootRef.current;
      if (slot && root && slot.offsetWidth > 0 && root.offsetWidth > 0) {
        let x = 0;
        let y = 0;
        let el: HTMLElement | null = slot;
        while (el && el !== root) {
          x += el.offsetLeft;
          y += el.offsetTop;
          el = el.offsetParent as HTMLElement | null;
        }
        if (el === root && Number.isFinite(x) && Number.isFinite(y)) {
          setDot({ x: x + slot.offsetWidth / 2, y: y + slot.offsetHeight / 2 });
          return;
        }
      }
      await new Promise((res) => requestAnimationFrame(() => res(null)));
    }
    throw new Error("Could not measure the logo layout");
  }, []);
  useLayoutEffect(() => {
    measure();
  }, [measure]);
  useEffect(() => {
    if (dot) continueRender(handle); // only after the measured layout is committed
  }, [dot, handle]);

  const origin = dot ?? { x: 1200, y: 560 };
  const abs = (v: Vec) => ({ x: origin.x + v.x, y: origin.y + v.y });
  const baseline = origin.y + R;

  // Ball
  const landed = frame >= F.land;
  const pos = abs(ballAt(Math.min(frame, F.land)));
  const vel = velocityAt(Math.min(frame, F.land - 0.5));
  const speed = Math.hypot(vel.x, vel.y);
  const angle = (Math.atan2(vel.y, vel.x) * 180) / Math.PI;
  let sx = 1 + Math.min(speed / 140, 0.45);
  let sy = 1 / sx;
  let rot = angle;
  const squash = (at: number, amount: number) => {
    const k = spring({ frame: frame - at, fps, config: { damping: 9, stiffness: 320, mass: 0.45 } });
    const s = interpolate(k, [0, 1], [amount, 0]);
    sx = 1 + s * 0.55;
    sy = 1 - s * 0.45;
    rot = 0;
  };
  if (frame >= F.contact && frame < F.rebound + 3) squash(F.contact, 1);
  if (landed) squash(F.land, 0.9);
  const ballVisible = frame >= F.fall;

  // Path drawn behind the ball
  const pts: string[] = [];
  for (let f = F.fall; f <= Math.min(frame, F.land); f += 0.25) {
    const p = abs(ballAt(f));
    pts.push(`${p.x.toFixed(1)},${p.y.toFixed(1)}`);
  }
  const uiFade = interpolate(frame, [F.land, F.land + 14], [1, 0], clamp);

  // Tangent handles at the apex
  const apex = abs(P.apex);
  const handleK = spring({ frame: frame - (F.apex - 1), fps, config: { damping: 13, stiffness: 420, mass: 0.4 } });
  const handleLen = 175 * handleK;

  // Wordmark slam
  const slamScale = frame < F.land - 3 ? 0 : interpolate(frame, [F.land - 3, F.land - 2, F.land - 1, F.land, F.land + 1, F.land + 3], [2.3, 1.7, 1.18, 0.985, 1.004, 1], clamp);
  const slamOpacity = interpolate(frame, [F.land - 3, F.land - 1], [0, 1], clamp);
  const depth = interpolate(frame, [F.land, F.land + 4], [2, 9], clamp);
  const extrude = Array.from({ length: Math.round(depth) }, (_, i) => {
    const t = i / 9;
    const c = Math.round(160 - t * (160 - 51));
    return `${i + 1}px ${i + 1}px 0 rgb(${c},${c},${c})`;
  });
  const chroma = frame >= F.land && frame < F.land + 8 ? (1 - (frame - F.land) / 8) * (frame % 2 ? 6 : -4) : 0;
  const textShadow = [
    ...(chroma ? [`${-chroma}px 0 0 rgba(255,40,70,0.85)`, `${chroma}px 0 0 rgba(0,225,255,0.75)`] : []),
    ...extrude,
    "18px 22px 40px rgba(0,0,0,0.55)",
  ].join(", ");

  // Impact shake
  const shakeAmt = frame >= F.land && frame < F.land + 7 ? (1 - (frame - F.land) / 7) * 9 : 0;
  const shakeX = (random(`sx${frame}`) - 0.5) * 2 * shakeAmt;
  const shakeY = (random(`sy${frame}`) - 0.5) * 2 * shakeAmt;
  const flash = frame >= F.land ? interpolate(frame, [F.land, F.land + 2], [0.1, 0], clamp) : 0;

  // Rings + sparks from the dot
  const rings = [0, 4, 9].map((d, i) => {
    const t = interpolate(frame, [F.land + d, F.land + d + 38], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
    if (frame < F.land + d || t >= 1) return null;
    return <circle key={i} cx={origin.x} cy={origin.y} r={R + t * (300 - i * 50)} fill="none" stroke={i === 0 ? ORANGE : RED} strokeWidth={3.5 * (1 - t) + 0.5} strokeOpacity={1 - t} />;
  });
  const sparks = Array.from({ length: 16 }, (_, i) => {
    const t = interpolate(frame, [F.land, F.land + 16], [0, 1], { ...clamp, easing: Easing.out(Easing.quad) });
    if (frame < F.land || t >= 1) return null;
    const a = (i / 16) * Math.PI * 2 + random(`a${i}`) * 0.3;
    const r0 = R + 14 + t * (120 + random(`r${i}`) * 90);
    const len = 26 * (1 - t);
    return (
      <line key={i} x1={origin.x + Math.cos(a) * r0} y1={origin.y + Math.sin(a) * r0} x2={origin.x + Math.cos(a) * (r0 + len)} y2={origin.y + Math.sin(a) * (r0 + len)} stroke={ORANGE} strokeWidth={2.5} strokeLinecap="round" />
    );
  });

  // Ball glow on the ruler when it is close
  const near = Math.max(0, 1 - Math.abs(baseline - (pos.y + R)) / 220);
  const glowPulse = landed ? 0.75 + 0.25 * Math.sin((frame - F.land) / 9) : 1;

  // Subtitle type-on
  const typed = Math.max(0, Math.min(SUBTITLE.length, Math.floor((frame - F.type) / TYPE_STEP) + 1));
  const caretOn = frame >= F.type - 6 && Math.floor(frame / 9) % 2 === 0;

  return (
    <AbsoluteFill ref={rootRef} style={{ backgroundColor: BG, overflow: "hidden" }}>
      <Audio src={staticFile("sound.wav")} />
      {/* Invisible ghost of the wordmark row, only for measuring the period position */}
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", visibility: "hidden" }}>
        <div style={{ display: "flex", alignItems: "baseline", marginTop: -40 }}>
          <span style={{ fontFamily: SANS, fontWeight: 900, fontSize: FONT_SIZE, letterSpacing: -4, lineHeight: 1 }}>GDG Seoul</span>
          <span ref={slotRef} style={{ display: "inline-block", width: DOT, height: DOT, marginLeft: FONT_SIZE * 0.035 }} />
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{ transform: `translate(${shakeX}px, ${shakeY}px)` }}>
        {/* Wordmark row: "GDG Seoul" + period slot, centered on the axis */}
        <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
          <div style={{ display: "flex", alignItems: "baseline", marginTop: -40 }}>
            <span
              style={{
                fontFamily: SANS,
                fontWeight: 900,
                fontSize: FONT_SIZE,
                letterSpacing: -4,
                color: "#FFFFFF",
                lineHeight: 1,
                opacity: slamOpacity,
                transform: `scale(${slamScale})`,
                transformOrigin: "50% 75%",
                textShadow,
                display: "inline-block",
              }}
            >
              GDG Seoul
            </span>
            <span style={{ display: "inline-block", width: DOT, height: DOT, marginLeft: FONT_SIZE * 0.035 }} />
          </div>
        </AbsoluteFill>

        <svg width={1920} height={1080} style={{ position: "absolute", inset: 0, overflow: "visible" }}>
          <Ruler y={baseline} fadeOut={uiFade} />
          <g style={{ filter: bloom(10) }} opacity={uiFade}>
            {pts.length > 1 ? <polyline points={pts.join(" ")} fill="none" stroke={RED} strokeWidth={2.5} strokeLinejoin="round" strokeLinecap="round" /> : null}
            {frame >= F.apex - 1 ? (
              <g>
                <line x1={apex.x - handleLen} y1={apex.y} x2={apex.x + handleLen} y2={apex.y} stroke={ORANGE} strokeWidth={1.5} />
                <Diamond at={{ x: apex.x - handleLen, y: apex.y }} from={F.apex - 1} size={11} filled />
                <Diamond at={{ x: apex.x + handleLen, y: apex.y }} from={F.apex - 1} size={11} filled />
                <text x={apex.x + 14} y={apex.y - 20} fill={ORANGE} fillOpacity={0.85 * handleK} fontFamily={MONO} fontSize={14} letterSpacing={1.5}>
                  {`ease-out · f${String(F.apex).padStart(3, "0")}`}
                </text>
              </g>
            ) : null}
            <Diamond at={{ x: abs(P.contact).x, y: baseline }} from={F.contact} />
            <Diamond at={apex} from={F.apex} size={13} />
            {frame >= F.contact ? (
              <text x={abs(P.contact).x + 14} y={baseline + 32} fill={ORANGE} fillOpacity={0.8} fontFamily={MONO} fontSize={14} letterSpacing={1.5}>
                {`contact · f${String(F.contact).padStart(3, "0")}`}
              </text>
            ) : null}
          </g>
          {/* light pool on the ruler under the ball */}
          {ballVisible && !landed ? <ellipse cx={pos.x} cy={baseline} rx={90} ry={6} fill={ORANGE} opacity={0.35 * near} style={{ filter: "blur(6px)" }} /> : null}
          <g style={{ filter: bloom(14) }}>
            {rings}
            {sparks}
          </g>
        </svg>

        {/* The ball */}
        {ballVisible ? (
          <div
            style={{
              position: "absolute",
              left: pos.x - R,
              top: pos.y - R,
              width: DOT,
              height: DOT,
              borderRadius: "50%",
              background: `radial-gradient(circle at 34% 30%, #FFD2B8 0%, ${ORANGE} 30%, ${RED} 68%, #B81A04 100%)`,
              boxShadow: `0 0 ${18 * glowPulse}px ${5 * glowPulse}px rgba(255,70,30,0.75), 0 0 ${60 * glowPulse}px ${18 * glowPulse}px rgba(255,60,20,0.35)`,
              transform: `rotate(${rot}deg) scale(${sx}, ${sy})`,
              transformOrigin: frame >= F.contact && frame < F.rebound + 3 ? "50% 100%" : landed ? "50% 100%" : "50% 50%",
            }}
          />
        ) : null}

        {/* Subtitle */}
        <div
          style={{
            position: "absolute",
            top: baseline + 92,
            width: "100%",
            textAlign: "center",
            fontFamily: MONO,
            fontSize: 30,
            letterSpacing: "0.55em",
            color: "#A9A9B2",
            paddingLeft: "0.55em",
          }}
        >
          {/* untyped letters stay in the layout (transparent) so the line never shifts */}
          {SUBTITLE.split("").map((ch, i) => (
            <span key={i} style={{ opacity: i < typed ? 1 : 0 }}>
              {ch}
            </span>
          ))}
          <span style={{ position: "absolute", marginLeft: `${-(SUBTITLE.length - typed) * 1.15 - 0.45}em`, opacity: caretOn && frame < F.type + 75 ? 1 : 0, color: ORANGE }}>▍</span>
        </div>

        <AbsoluteFill style={{ backgroundColor: "#FFE9DF", opacity: flash, mixBlendMode: "screen" }} />
      </AbsoluteFill>
      <Grain />
    </AbsoluteFill>
  );
};
