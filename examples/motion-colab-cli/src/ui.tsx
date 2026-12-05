import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, SANS } from "./theme";

export const useIn = (delay = 0, damping = 18) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - delay, fps, config: { damping, mass: 0.7 } });
};

// Fade a whole scene in and out inside its Sequence.
export const useSceneFade = (dur: number, edge = 12) => {
  const frame = useCurrentFrame();
  return interpolate(frame, [0, edge, dur - edge, dur], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
};

export const Kicker: React.FC<{ children: React.ReactNode; color?: string; delay?: number }> = ({
  children,
  color = C.yellow,
  delay = 0,
}) => {
  const p = useIn(delay);
  return (
    <div
      style={{
        fontFamily: SANS,
        fontSize: 30,
        fontWeight: 700,
        letterSpacing: 6,
        color,
        opacity: p,
        transform: `translateY(${(1 - p) * 20}px)`,
      }}
    >
      {children}
    </div>
  );
};

export const Headline: React.FC<{ children: React.ReactNode; size?: number; delay?: number }> = ({
  children,
  size = 84,
  delay = 4,
}) => {
  const p = useIn(delay);
  return (
    <div
      style={{
        fontFamily: SANS,
        fontSize: size,
        fontWeight: 900,
        color: C.text,
        lineHeight: 1.15,
        opacity: p,
        transform: `translateY(${(1 - p) * 40}px)`,
        textShadow: "0 8px 40px rgba(0,0,0,0.6)",
      }}
    >
      {children}
    </div>
  );
};

export const Panel: React.FC<{ children: React.ReactNode; style?: React.CSSProperties; glow?: string }> = ({
  children,
  style,
  glow = C.blue,
}) => (
  <div
    style={{
      background: C.panel,
      border: `2px solid ${glow}55`,
      borderRadius: 28,
      boxShadow: `0 0 60px ${glow}33, inset 0 0 40px rgba(255,255,255,0.03)`,
      backdropFilter: "blur(14px)",
      ...style,
    }}
  >
    {children}
  </div>
);
