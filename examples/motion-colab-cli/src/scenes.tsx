import { AbsoluteFill, interpolate, useCurrentFrame, Easing } from "remotion";
import { C, MONO, SANS, T } from "./theme";
import { Headline, Kicker, Panel, useIn, useSceneFade } from "./ui";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/* 1. Terminal cold open */
const LINES: { text: string; at: number; out?: boolean; color?: string }[] = [
  { text: "$ colab new -s agent-house --gpu L4", at: 6 },
  { text: "[colab] Session READY.", at: 40, out: true, color: C.green },
  { text: "$ colab drivemount -s agent-house", at: 52 },
  { text: "Mounted at /content/drive", at: 84, out: true, color: C.green },
];

export const TerminalScene: React.FC = () => {
  const frame = useCurrentFrame();
  const fade = useSceneFade(T.terminal.dur);
  const box = useIn(0, 20);
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", opacity: fade }}>
      <Panel
        glow={C.green}
        style={{
          width: 1240,
          padding: "34px 48px 48px",
          transform: `scale(${0.9 + box * 0.1})`,
          opacity: box,
        }}
      >
        <div style={{ display: "flex", gap: 12, marginBottom: 28 }}>
          {[C.red, C.yellow, C.green].map((c) => (
            <div key={c} style={{ width: 20, height: 20, borderRadius: 10, background: c }} />
          ))}
          <div style={{ marginLeft: 20, fontFamily: MONO, color: C.dim, fontSize: 22 }}>LOCAL PC · TERMINAL</div>
        </div>
        {LINES.map((l, i) => {
          if (frame < l.at) return null;
          const typed = l.out ? l.text.length : Math.floor(interpolate(frame, [l.at, l.at + 26], [0, l.text.length], clamp));
          const caret = !l.out && typed < l.text.length && Math.floor(frame / 8) % 2 === 0;
          return (
            <div key={i} style={{ fontFamily: MONO, fontSize: 40, lineHeight: 1.7, color: l.color ?? C.text }}>
              {l.text.slice(0, typed)}
              {caret ? <span style={{ color: C.yellow }}>▌</span> : null}
            </div>
          );
        })}
      </Panel>
    </AbsoluteFill>
  );
};

/* 2. Tiny agent computer vs Colab L4 VM */
const Bar: React.FC<{ label: string; value: string; pct: number; color: string; delay: number }> = ({
  label,
  value,
  pct,
  color,
  delay,
}) => {
  const p = useIn(delay, 22);
  return (
    <div style={{ marginTop: 44 }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontFamily: SANS, fontSize: 38, color: C.dim }}>
        <span>{label}</span>
        <span style={{ color: C.text, fontWeight: 800 }}>{value}</span>
      </div>
      <div style={{ height: 30, borderRadius: 15, background: "rgba(255,255,255,0.08)", marginTop: 10 }}>
        <div
          style={{
            height: "100%",
            width: `${pct * p}%`,
            borderRadius: 11,
            background: color,
            boxShadow: `0 0 24px ${color}`,
          }}
        />
      </div>
    </div>
  );
};

export const ComputeScene: React.FC = () => {
  const frame = useCurrentFrame();
  const fade = useSceneFade(T.compute.dur);
  const shake = frame > 40 && frame < 70 ? Math.sin(frame * 2.3) * 4 : 0;
  return (
    <AbsoluteFill style={{ padding: "120px 120px", opacity: fade }}>
      <Kicker>WHY A REMOTE COMPUTER?</Kicker>
      <Headline size={80}>Agent 앱 컴퓨터는 작다. 일은 큰 컴퓨터에서.</Headline>
      <div style={{ display: "flex", gap: 60, marginTop: 90 }}>
        <Panel glow={C.red} style={{ flex: 1, padding: "56px 56px 70px", transform: `translateX(${shake}px)` }}>
          <div style={{ fontFamily: SANS, fontSize: 52, fontWeight: 900, color: C.red }}>Agent 앱 컴퓨터</div>
          <Bar label="CPU" value="2 cores" pct={8} color={C.red} delay={20} />
          <Bar label="RAM" value="1.45 GB (여유 540MB)" pct={6} color={C.red} delay={26} />
          <Bar label="GPU" value="없음" pct={0} color={C.red} delay={32} />
        </Panel>
        <Panel glow={C.green} style={{ flex: 1, padding: "56px 56px 70px" }}>
          <div style={{ fontFamily: SANS, fontSize: 52, fontWeight: 900, color: C.green }}>Colab L4 VM</div>
          <Bar label="CPU" value="12 vCPU" pct={48} color={C.green} delay={50} />
          <Bar label="GPU" value="NVIDIA L4" pct={100} color={C.green} delay={58} />
          <Bar label="GPU 메모리" value="23 GB" pct={92} color={C.green} delay={66} />
        </Panel>
      </div>
    </AbsoluteFill>
  );
};

/* 3. Architecture flow */
type Node = { id: string; x: number; y: number; title: string; sub: string; color: string };
const NODES: Node[] = [
  { id: "user", x: 260, y: 560, title: "유저", sub: "“이거 좀 해줘”", color: C.yellow },
  { id: "bot", x: 700, y: 560, title: "Agent", sub: "“넵”", color: C.blue },
  { id: "cli", x: 1170, y: 560, title: "Colab CLI", sub: "new · exec · mount", color: C.orange },
  { id: "vm", x: 1640, y: 380, title: "Colab VM", sub: "/content/sandbox", color: C.green },
  { id: "drive", x: 1640, y: 760, title: "Google Drive", sub: "코드 + 렌더 결과", color: C.blue },
];
const EDGES: [string, string, number][] = [
  ["user", "bot", 20],
  ["bot", "cli", 40],
  ["cli", "vm", 60],
  ["vm", "drive", 80],
];

export const ArchScene: React.FC = () => {
  const frame = useCurrentFrame();
  const fade = useSceneFade(T.arch.dur);
  const pos = (id: string) => NODES.find((n) => n.id === id)!;
  return (
    <AbsoluteFill style={{ opacity: fade }}>
      <div style={{ position: "absolute", left: 120, top: 90 }}>
        <Kicker color={C.blue}>HOW IT FLOWS</Kicker>
        <Headline size={70}>말은 채팅으로, 일은 Colab에서.</Headline>
      </div>
      <svg width={1920} height={1080} style={{ position: "absolute" }}>
        {EDGES.map(([a, b, at]) => {
          const A = pos(a);
          const B = pos(b);
          const draw = interpolate(frame, [at, at + 24], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
          const x2 = A.x + (B.x - A.x) * draw;
          const y2 = A.y + (B.y - A.y) * draw;
          const packets = [0, 0.33, 0.66].map((o) => {
            const t = ((frame - at - 24) / 45 + o) % 1;
            return frame > at + 24 ? { x: A.x + (B.x - A.x) * t, y: A.y + (B.y - A.y) * t } : null;
          });
          return (
            <g key={a + b}>
              <line x1={A.x} y1={A.y} x2={x2} y2={y2} stroke={B.color} strokeWidth={5} strokeOpacity={0.7} />
              {packets.map((p, i) =>
                p ? <circle key={i} cx={p.x} cy={p.y} r={10} fill={B.color} style={{ filter: `drop-shadow(0 0 12px ${B.color})` }} /> : null,
              )}
            </g>
          );
        })}
      </svg>
      {NODES.map((n, i) => {
        const p = interpolate(frame, [10 + i * 18, 30 + i * 18], [0, 1], { ...clamp, easing: Easing.out(Easing.back(1.6)) });
        return (
          <div
            key={n.id}
            style={{
              position: "absolute",
              left: n.x - 170,
              top: n.y - 85,
              width: 340,
              height: 170,
              transform: `scale(${p})`,
            }}
          >
            <Panel glow={n.color} style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center" }}>
              <div style={{ fontFamily: SANS, fontSize: 44, fontWeight: 900, color: n.color }}>{n.title}</div>
              <div style={{ fontFamily: n.id === "cli" || n.id === "vm" ? MONO : SANS, fontSize: 26, color: C.dim, marginTop: 8 }}>{n.sub}</div>
            </Panel>
          </div>
        );
      })}
      <div
        style={{
          position: "absolute",
          bottom: 70,
          width: "100%",
          textAlign: "center",
          fontFamily: SANS,
          fontSize: 38,
          fontWeight: 700,
          color: C.yellow,
          opacity: interpolate(frame, [110, 130], [0, 1], clamp),
        }}
      >
        Human bootstraps, Agent operates.
      </div>
    </AbsoluteFill>
  );
};

/* 4. Drive safety net */
export const DriveScene: React.FC = () => {
  const frame = useCurrentFrame();
  const fade = useSceneFade(T.drive.dur);
  const toTrash = interpolate(frame, [30, 60], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const back = interpolate(frame, [85, 115], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const t = toTrash - back;
  const vmGone = interpolate(frame, [20, 50], [1, 0.15], clamp);
  const fileX = 760 + t * 520;
  const fileY = 560 + t * 40 + Math.sin(t * Math.PI) * -160;
  return (
    <AbsoluteFill style={{ opacity: fade }}>
      <div style={{ position: "absolute", left: 120, top: 90 }}>
        <Kicker color={C.green}>SAFE STORAGE</Kicker>
        <Headline size={70}>VM은 리셋돼도, Drive엔 남는다.</Headline>
      </div>
      <Panel glow={C.red} style={{ position: "absolute", left: 120, top: 420, width: 420, height: 300, opacity: vmGone, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center" }}>
        <div style={{ fontFamily: MONO, fontSize: 34, color: C.text }}>Colab VM</div>
        <div style={{ fontFamily: MONO, fontSize: 26, color: C.red, marginTop: 14 }}>{frame > 45 ? "RESET" : "/content/sandbox"}</div>
      </Panel>
      <Panel glow={C.blue} style={{ position: "absolute", left: 620, top: 400, width: 520, height: 340 }}>
        <div style={{ fontFamily: SANS, fontSize: 34, fontWeight: 800, color: C.blue, padding: "24px 32px" }}>Google Drive</div>
      </Panel>
      <Panel glow={C.yellow} style={{ position: "absolute", left: 1260, top: 400, width: 420, height: 340, display: "flex", alignItems: "flex-start", justifyContent: "center" }}>
        <div style={{ fontFamily: SANS, fontSize: 34, fontWeight: 800, color: C.yellow, paddingTop: 24 }}>휴지통 · 버전 기록</div>
      </Panel>
      <div
        style={{
          position: "absolute",
          left: fileX,
          top: fileY,
          width: 240,
          height: 120,
          borderRadius: 18,
          background: "#f8fafc",
          color: "#0f172a",
          fontFamily: MONO,
          fontSize: 30,
          fontWeight: 700,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          boxShadow: "0 20px 50px rgba(0,0,0,0.5)",
          transform: `rotate(${t * 12}deg)`,
        }}
      >
        draft3.txt
      </div>
      <div
        style={{
          position: "absolute",
          bottom: 90,
          width: "100%",
          textAlign: "center",
          fontFamily: SANS,
          fontSize: 40,
          fontWeight: 700,
          color: frame > 100 ? C.green : C.dim,
        }}
      >
        {frame < 70 ? "Agent가 실수로 삭제…" : frame < 100 ? "휴지통에서 복원" : "복구 완료 ✓"}
      </div>
    </AbsoluteFill>
  );
};

/* 5. GPU burst with measured numbers */
export const GpuScene: React.FC<{ cpuSec: number; gpuSec: number }> = ({ cpuSec, gpuSec }) => {
  const frame = useCurrentFrame();
  const fade = useSceneFade(T.gpu.dur);
  const speed = cpuSec / gpuSec;
  const count = interpolate(frame, [70, 120], [0, speed], clamp);
  const hud = useIn(10);
  return (
    <AbsoluteFill style={{ opacity: fade }}>
      <div style={{ position: "absolute", left: 120, top: 90, opacity: hud }}>
        <Kicker color={C.orange}>NVIDIA L4 · WebGL Hardware accelerated</Kicker>
        <Headline size={78}>무거운 3D는 GPU가 그린다.</Headline>
      </div>
      <Panel glow={C.orange} style={{ position: "absolute", right: 120, bottom: 110, width: 760, padding: "36px 44px", opacity: interpolate(frame, [50, 70], [0, 1], clamp) }}>
        <div style={{ fontFamily: MONO, fontSize: 30, color: C.dim }}>HeavyScene · 150 frames · 1080p</div>
        <div style={{ fontFamily: MONO, fontSize: 36, color: C.text, marginTop: 18 }}>CPU swangle {cpuSec.toFixed(1)}s</div>
        <div style={{ fontFamily: MONO, fontSize: 36, color: C.green, marginTop: 6 }}>GPU L4 &nbsp;&nbsp;&nbsp;{gpuSec.toFixed(1)}s</div>
        <div style={{ fontFamily: SANS, fontSize: 110, fontWeight: 900, color: C.orange, marginTop: 10, lineHeight: 1 }}>
          {count.toFixed(1)}× <span style={{ fontSize: 44 }}>faster</span>
        </div>
      </Panel>
    </AbsoluteFill>
  );
};

/* 6. Outro */
export const OutroScene: React.FC = () => {
  const frame = useCurrentFrame();
  const fade = useSceneFade(T.outro.dur, 10);
  const words = ["Human", "Bootstraps,", "Agent", "Operates."]; // wraps as 2 lines at width 1300
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", opacity: fade }}>
      <div style={{ display: "flex", gap: "10px 34px", flexWrap: "wrap", justifyContent: "center", width: 1300 }}>
        {words.map((w, i) => {
          const p = interpolate(frame, [8 + i * 8, 26 + i * 8], [0, 1], { ...clamp, easing: Easing.out(Easing.back(1.4)) });
          return (
            <span
              key={w}
              style={{
                fontFamily: SANS,
                fontSize: 120,
                fontWeight: 900,
                color: i < 2 ? C.text : C.yellow,
                opacity: p,
                transform: `translateY(${(1 - p) * 60}px)`,
                display: "inline-block",
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
      <div style={{ fontFamily: SANS, fontSize: 40, color: C.dim, marginTop: 50, opacity: interpolate(frame, [50, 70], [0, 1], clamp) }}>
        Colab CLI Agent House · GDG Seoul
      </div>
      <div style={{ display: "flex", gap: 14, marginTop: 34 }}>
        {[C.blue, C.red, C.yellow, C.green].map((c, i) => (
          <div key={c} style={{ width: interpolate(frame, [60 + i * 4, 80 + i * 4], [0, 90], clamp), height: 10, borderRadius: 5, background: c }} />
        ))}
      </div>
    </AbsoluteFill>
  );
};
