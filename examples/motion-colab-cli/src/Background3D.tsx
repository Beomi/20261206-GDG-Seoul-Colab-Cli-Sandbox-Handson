import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { useLayoutEffect, useMemo, useRef } from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import * as THREE from "three";
import { T } from "./theme";

const COUNT = 9000;
const PALETTE = ["#4285F4", "#EA4335", "#FBBC04", "#34A853"].map((c) => new THREE.Color(c));

// One GPU-heavy 3D field behind every scene. Its energy rises in the GPU scene.
const Field: React.FC<{ energy: number; burst: number }> = ({ energy, burst }) => {
  const frame = useCurrentFrame();
  const ref = useRef<THREE.InstancedMesh>(null);
  const seeds = useMemo(
    () =>
      Array.from({ length: COUNT }, (_, i) => {
        const u = ((i * 7919) % 10007) / 10007;
        const v = ((i * 104729) % 10009) / 10009;
        const theta = u * Math.PI * 2;
        const phi = Math.acos(2 * v - 1);
        const r = 9 + ((i * 31) % 997) / 997 * 14;
        return {
          dir: new THREE.Vector3(Math.sin(phi) * Math.cos(theta), Math.cos(phi), Math.sin(phi) * Math.sin(theta)),
          r,
          s: 0.06 + ((i * 13) % 100) / 900,
          spin: 0.4 + (i % 7) * 0.15,
          c: PALETTE[i % 4],
        };
      }),
    [],
  );

  useLayoutEffect(() => {
    const mesh = ref.current;
    if (!mesh) return;
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const e = new THREE.Euler();
    const p = new THREE.Vector3();
    const sc = new THREE.Vector3();
    const t = frame / 30;
    seeds.forEach((s, i) => {
      const wobble = Math.sin(t * s.spin + i) * 0.6 * energy;
      const radius = s.r * (1 + burst * 0.9) + wobble;
      p.copy(s.dir).multiplyScalar(radius);
      p.applyAxisAngle(new THREE.Vector3(0, 1, 0), t * 0.08 * (1 + energy));
      e.set(t * s.spin, t * s.spin * 0.7, 0);
      q.setFromEuler(e);
      const size = s.s * (1 + energy * 1.6);
      sc.set(size, size, size);
      m.compose(p, q, sc);
      mesh.setMatrixAt(i, m);
      mesh.setColorAt(i, s.c);
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }, [frame, seeds, energy, burst]);

  return (
    <instancedMesh ref={ref} args={[undefined, undefined, COUNT]} castShadow>
      <icosahedronGeometry args={[1, 2]} />
      <meshStandardMaterial roughness={0.3} metalness={0.5} emissive="#0a1430" />
    </instancedMesh>
  );
};

const CameraRig: React.FC<{ z: number; x: number }> = ({ z, x }) => {
  const camera = useThree((st) => st.camera);
  useLayoutEffect(() => {
    camera.position.set(x, 2, z);
    camera.lookAt(0, 0, 0);
  }, [camera, z, x]);
  return null;
};

export const Background3D: React.FC = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const g0 = T.gpu.from;
  const energy = interpolate(frame, [g0 - 20, g0 + 30, g0 + T.gpu.dur - 20, g0 + T.gpu.dur + 20], [0, 1, 1, 0.15], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const burst = interpolate(frame, [g0 + 20, g0 + 60, g0 + 150], [0, 1, 0.35], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const camZ = interpolate(frame, [0, g0, g0 + 90, 900], [38, 30, 22, 34], { extrapolateRight: "clamp" });
  return (
    <ThreeCanvas width={width} height={height} dpr={1} camera={{ position: [0, 2, camZ], fov: 55 }}>
      <color attach="background" args={["#070b16"]} />
      <fog attach="fog" args={["#070b16", 18, 60]} />
      <ambientLight intensity={0.35} />
      <directionalLight position={[10, 18, 12]} intensity={2} />
      <pointLight position={[0, 0, 0]} intensity={80 * (0.3 + energy)} color="#ff7a45" />
      <pointLight position={[-14, -6, 10]} intensity={40} color="#4285F4" />
      <CameraRig z={camZ} x={Math.sin(frame / 120) * 4} />
      <Field energy={energy} burst={burst} />
    </ThreeCanvas>
  );
};
