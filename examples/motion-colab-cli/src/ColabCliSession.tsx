import { AbsoluteFill, Sequence } from "remotion";
import { Background3D } from "./Background3D";
import { ArchScene, ComputeScene, DriveScene, GpuScene, OutroScene, TerminalScene } from "./scenes";
import { C, T } from "./theme";

export const TOTAL_FRAMES = T.outro.from + T.outro.dur;

// Measured on a Colab L4 session (HeavyScene benchmark). Update after re-running.
export const BENCH = { cpuSec: 762.1, gpuSec: 24.4 };

export const ColabCliSession: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: C.bg }}>
    <Background3D />
    <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, rgba(7,11,22,0.15) 0%, rgba(7,11,22,0.75) 100%)" }} />
    <Sequence from={T.terminal.from} durationInFrames={T.terminal.dur}><TerminalScene /></Sequence>
    <Sequence from={T.compute.from} durationInFrames={T.compute.dur}><ComputeScene /></Sequence>
    <Sequence from={T.arch.from} durationInFrames={T.arch.dur}><ArchScene /></Sequence>
    <Sequence from={T.drive.from} durationInFrames={T.drive.dur}><DriveScene /></Sequence>
    <Sequence from={T.gpu.from} durationInFrames={T.gpu.dur}><GpuScene {...BENCH} /></Sequence>
    <Sequence from={T.outro.from} durationInFrames={T.outro.dur}><OutroScene /></Sequence>
  </AbsoluteFill>
);
