"""Remotion GPU vs CPU render benchmark for a Colab GPU session.

Run from your local terminal (or let your agent run it):

    colab new -s render-l4 --gpu L4
    colab drivemount -s render-l4
    colab exec -s render-l4 --timeout 0 -f scripts/remotion_gpu_render.py

The work folder and the results live in Google Drive. Programs live outside it:

    /content/drive/MyDrive/colab-agent-house/      <- Google Drive
    ├── remotion-demo/            # work folder: src/, public/, package.json
    │                             #   remotion runs with this folder as its cwd
    └── renders/<run-id>/         # cpu-swangle.mp4, gpu-angle-egl.mp4, benchmark.json

    /content/                                       <- VM disk (gone after a reset)
    ├── package.json, node_modules/   # npm packages (shared by all Drive projects)
    │   └── .remotion/                # Chrome downloads, passed via --browser-executable
    └── sandbox/                      # scaffold temp files

Node resolves packages by walking up parent folders, so code in
/content/drive/MyDrive/colab-agent-house/remotion-demo finds /content/node_modules.
node_modules (tens of thousands of small files) never touches Drive, while the
source you edit and the MP4s you keep do: they survive a VM reset, sync to every
device, and get Drive trash and version history.

What it does inside the Colab VM:
  1. Checks that Drive is mounted and that a GPU is attached, and registers the
     NVIDIA EGL driver. Colab ships libEGL_nvidia but registers only Mesa, so
     without this Chrome silently renders WebGL on the CPU (llvmpipe) even though
     chrome://gpu says "Hardware accelerated".
  2. Installs Node.js 22 if the VM's Node is missing or too old for Remotion.
  3. Installs the Linux libraries Chrome for Testing needs.
  4. First run only: scaffolds the official Remotion three.js template, adds a
     heavy benchmark composition (HeavyScene: 20,000 lit instanced meshes with
     shadows at 1080p), and saves the code (without node_modules and .git) to Drive.
  5. Installs the project's npm packages into /content/node_modules (outside Drive).
  6. Renders from the Drive work folder, twice, straight into Drive renders/<run-id>/:
       - CPU: --gl=swangle (software WebGL)
       - GPU: --gl=angle-egl --chrome-mode=chrome-for-testing (hardware WebGL)
     During the GPU render it samples nvidia-smi and warns if the GPU stayed idle.
  7. Writes benchmark.json next to the MP4s.

Measured on Colab L4 (2026-12): HeavyScene 150 frames, CPU 762.1s vs GPU 24.4s.
The light template "Scene" gains nothing (CPU 30.1s vs GPU 37.6s): GPU pays off
only when the scene is heavy.

Environment overrides:
  REMOTION_PROJECT (default: Drive colab-agent-house/remotion-demo)
  REMOTION_COMPOSITION (default "HeavyScene"; "Scene" = light template)
  REMOTION_FRAMES (default "0-149"; "0-29" for a quick check)
  REMOTION_SKIP_CPU=1 (GPU only; the CPU run of HeavyScene takes ~13 minutes)
"""

import glob
import json
import os
import re
import shutil
import subprocess
import time
from datetime import datetime, timezone

DRIVE_ROOT = "/content/drive"
DRIVE_HOUSE = os.path.join(DRIVE_ROOT, "MyDrive", "colab-agent-house")
DRIVE_PROJECT = os.environ.get("REMOTION_PROJECT", os.path.join(DRIVE_HOUSE, "remotion-demo"))
DRIVE_RENDERS = os.path.join(DRIVE_HOUSE, "renders")

# Outside Drive. /content is an ancestor of the Drive work folder, so Node finds
# /content/node_modules from there.
DEPS_DIR = "/content"
DEPS_BIN = os.path.join(DEPS_DIR, "node_modules", ".bin")
SANDBOX = "/content/sandbox"
SCAFFOLD_DIR = os.path.join(SANDBOX, "scaffold")

COMPOSITION = os.environ.get("REMOTION_COMPOSITION", "HeavyScene")
FRAMES = os.environ.get("REMOTION_FRAMES", "0-149")
SKIP_CPU = os.environ.get("REMOTION_SKIP_CPU") == "1"

NVIDIA_EGL_LIB = "/usr/lib64-nvidia/libEGL_nvidia.so.0"
NVIDIA_EGL_JSON = "/usr/share/glvnd/egl_vendor.d/10_nvidia.json"

# Never copied into Drive: installed programs and VM-only files.
# (Do not ignore *.mp4: the template's public/ folder holds a video asset.)
CODE_IGNORE = shutil.ignore_patterns("node_modules", ".git", "*.log")

CHROME_DEPS = [
    "libnss3", "libdbus-1-3", "libatk1.0-0", "libatk-bridge2.0-0", "libgbm1",
    "libasound2", "libxrandr2", "libxkbcommon0", "libxfixes3", "libxcomposite1",
    "libxdamage1", "libpango-1.0-0", "libcairo2", "libcups2",
]


def sh(cmd, cwd=None, check=True):
    print(f"$ {cmd}", flush=True)
    result = subprocess.run(cmd, shell=True, cwd=cwd, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.stdout:
        print(result.stdout[-4000:], flush=True)
    if check and result.returncode != 0:
        raise SystemExit(f"Command failed ({result.returncode}): {cmd}")
    return result


def apt_name(pkg):
    """Ubuntu 24.04 (current Colab) renamed many libs to <name>t64, e.g. libasound2t64."""
    for name in (pkg, pkg + "t64"):
        out = subprocess.run(["apt-cache", "policy", name], text=True, capture_output=True).stdout
        if "Candidate:" in out and "Candidate: (none)" not in out:
            return name
    return None


def install_chrome_deps():
    names = [apt_name(p) for p in CHROME_DEPS]
    if None in names:
        sh("apt-get update -qq")
        names = [apt_name(p) for p in CHROME_DEPS]
    missing = [p for p, n in zip(CHROME_DEPS, names) if n is None]
    if missing:
        print(f"[WARN] No apt package found for: {' '.join(missing)}", flush=True)
    sh("apt-get install -y -qq " + " ".join(n for n in names if n))


def enable_nvidia_egl():
    if not os.path.exists(NVIDIA_EGL_LIB):
        print(f"[WARN] {NVIDIA_EGL_LIB} not found: is this a GPU session?", flush=True)
        return
    if not os.path.exists(NVIDIA_EGL_JSON):
        with open(NVIDIA_EGL_JSON, "w") as f:
            json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": NVIDIA_EGL_LIB}}, f)
        print(f"[gpu] Registered NVIDIA EGL driver: {NVIDIA_EGL_JSON}", flush=True)


def node_major():
    if not shutil.which("node"):
        return 0
    out = subprocess.run(["node", "-v"], text=True, capture_output=True).stdout
    match = re.match(r"v(\d+)", out.strip())
    return int(match.group(1)) if match else 0


def add_heavy_scene(project):
    """Add the HeavyScene benchmark composition to a Remotion three.js project."""
    with open(os.path.join(project, "src", "HeavyScene.tsx"), "w") as f:
        f.write(HEAVY_SCENE_TSX)
    root = os.path.join(project, "src", "Root.tsx")
    with open(root) as f:
        src = f.read()
    if "HeavyScene" not in src:
        src = src.replace('import { Scene, myCompSchema } from "./Scene";',
                          'import { Scene, myCompSchema } from "./Scene";\nimport { HeavyScene } from "./HeavyScene";')
        src = src.replace("      />\n    </>", HEAVY_COMPOSITION + "    </>")
        with open(root, "w") as f:
            f.write(src)


def ensure_code_on_drive():
    """First run: scaffold the template on the VM, then save only its code to Drive."""
    if os.path.exists(os.path.join(DRIVE_PROJECT, "package.json")):
        if (DRIVE_PROJECT.endswith("remotion-demo")
                and not os.path.exists(os.path.join(DRIVE_PROJECT, "src", "HeavyScene.tsx"))):
            add_heavy_scene(DRIVE_PROJECT)
            print(f"[drive] Added HeavyScene to {DRIVE_PROJECT}", flush=True)
        print(f"[drive] Work folder: {DRIVE_PROJECT}", flush=True)
        return
    shutil.rmtree(SCAFFOLD_DIR, ignore_errors=True)
    os.makedirs(SCAFFOLD_DIR)
    sh("npx -y create-video@latest --yes --three remotion-demo", cwd=SCAFFOLD_DIR)
    add_heavy_scene(os.path.join(SCAFFOLD_DIR, "remotion-demo"))
    shutil.copytree(os.path.join(SCAFFOLD_DIR, "remotion-demo"), DRIVE_PROJECT,
                    ignore=CODE_IGNORE)
    shutil.rmtree(SCAFFOLD_DIR, ignore_errors=True)
    print(f"[drive] Saved render code to {DRIVE_PROJECT}", flush=True)


def install_deps_outside_drive():
    """Add the Drive project's dependencies to /content/package.json and npm install there.

    Dependencies are merged, not replaced: several Drive projects can share one
    /content/node_modules without removing each other's packages.
    """
    with open(os.path.join(DRIVE_PROJECT, "package.json")) as f:
        mine = json.load(f)
    path = os.path.join(DEPS_DIR, "package.json")
    shared = {"name": "colab-shared-deps", "private": True}
    if os.path.exists(path):
        with open(path) as f:
            shared = json.load(f)
    before = json.dumps(shared, sort_keys=True)
    for key in ("dependencies", "devDependencies"):
        shared.setdefault(key, {}).update(mine.get(key, {}))
    if json.dumps(shared, sort_keys=True) != before or not os.path.exists(f"{DEPS_BIN}/remotion"):
        with open(path, "w") as f:
            json.dump(shared, f, indent=2)
        sh("npm install --no-audit --no-fund", cwd=DEPS_DIR)
    print(f"[deps] {DEPS_DIR}/node_modules ready (outside Drive)", flush=True)
    stray = os.path.join(DRIVE_PROJECT, "node_modules")
    if os.path.isdir(stray):
        shutil.rmtree(stray)
        print(f"[deps] Removed stray {stray}", flush=True)


BROWSERS = {
    # chrome mode -> executable inside /content/node_modules/.remotion
    "headless-shell": "chrome-headless-shell/*/linux64/chrome-headless-shell-linux64/chrome-headless-shell",
    "chrome-for-testing": "chrome-for-testing/*/linux64/chrome-linux64/chrome",
}


def ensure_browser(mode):
    """Download Remotion's browser into /content (outside Drive) and return its path.

    By default Remotion downloads it into <work folder>/node_modules/.remotion,
    which would put a 200 MB browser inside Drive, where it crashes on launch.
    """
    pattern = os.path.join(DEPS_DIR, "node_modules", ".remotion", BROWSERS[mode])
    if not glob.glob(pattern):
        # The CLI's `remotion browser ensure` ignores --chrome-mode, so call the Node API.
        # Run from /content: Remotion downloads into <nearest package.json>/node_modules/.remotion.
        sh(f"""node -e "require('@remotion/renderer').ensureBrowser({{chromeMode: process.argv[1]}})" {mode}""",
           cwd=DEPS_DIR)
    found = sorted(glob.glob(pattern))
    if not found:
        raise SystemExit(f"Browser not found after download: {pattern}")
    return found[-1]


def gpu_mem_mib():
    out = subprocess.run("nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits",
                         shell=True, text=True, capture_output=True).stdout.strip()
    return int(out) if out.isdigit() else 0


def render(label, extra_flags, out_dir):
    out = os.path.join(out_dir, f"{label}.mp4")
    # cwd = Drive work folder; the remotion binary comes from /content/node_modules.
    # --bundle-cache=false keeps webpack's cache out of Drive, and
    # --browser-executable keeps Remotion from downloading Chrome into Drive.
    mode = "chrome-for-testing" if "chrome-for-testing" in extra_flags else "headless-shell"
    cmd = (f"{DEPS_BIN}/remotion render {COMPOSITION} {out} --frames={FRAMES} "
           f"--bundle-cache=false --browser-executable={ensure_browser(mode)} {extra_flags}")
    print(f"$ (cd {DRIVE_PROJECT}) {cmd}", flush=True)
    start = time.perf_counter()
    proc = subprocess.Popen(cmd, shell=True, cwd=DRIVE_PROJECT, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    peak = 0
    while proc.poll() is None:  # sample GPU memory while rendering
        peak = max(peak, gpu_mem_mib())
        time.sleep(2)
    log = proc.stdout.read()
    elapsed = time.perf_counter() - start
    print(log[-1500:], flush=True)
    if proc.returncode != 0:
        raise SystemExit(f"Command failed ({proc.returncode}): {cmd}")
    print(f"[{label}] {elapsed:.1f}s, peak GPU memory {peak} MiB -> {out}", flush=True)
    if label.startswith("gpu") and peak == 0:
        print("[WARN] GPU memory stayed at 0 MiB: Chrome rendered on the CPU, not the GPU.", flush=True)
    return {"label": label, "seconds": round(elapsed, 1), "gpu_mem_mib": peak, "path": out}


def main():
    if not os.path.ismount(DRIVE_ROOT):
        raise SystemExit("Drive is not mounted. Run first: colab drivemount -s render-l4")
    os.makedirs(SANDBOX, exist_ok=True)

    gpu = sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader", check=False)
    if gpu.returncode != 0:
        print("[WARN] No NVIDIA GPU found. Create the session with: colab new -s render-l4 --gpu L4")
    enable_nvidia_egl()

    if node_major() < 22:
        sh("curl -fsSL https://deb.nodesource.com/setup_22.x | bash -")
        sh("apt-get install -y nodejs")
    sh("node -v")
    install_chrome_deps()

    ensure_code_on_drive()
    install_deps_outside_drive()

    run_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    run_dir = os.path.join(DRIVE_RENDERS, run_id)
    os.makedirs(run_dir)

    results = []
    if not SKIP_CPU:
        results.append(render("cpu-swangle", "--gl=swangle", run_dir))
    results.append(render(
        "gpu-angle-egl",
        "--gl=angle-egl --chrome-mode=chrome-for-testing --enable-multiprocess-on-linux",
        run_dir,
    ))

    speedup = None
    if len(results) == 2 and results[1]["seconds"] > 0:
        speedup = round(results[0]["seconds"] / results[1]["seconds"], 2)
    benchmark = {
        "run_id": run_id,
        "project": DRIVE_PROJECT,
        "composition": COMPOSITION,
        "frames": FRAMES,
        "gpu": gpu.stdout.strip() if gpu.returncode == 0 else None,
        "results": [{k: r[k] for k in ("label", "seconds", "gpu_mem_mib")} for r in results],
        "speedup": speedup,
    }
    with open(os.path.join(run_dir, "benchmark.json"), "w") as f:
        json.dump(benchmark, f, indent=2)
    os.sync()
    print(f"[drive] Renders written to {run_dir}", flush=True)
    print("[drive] Drive uploads in the background: wait a few minutes before deleting anything.")

    print("\n=== Remotion render benchmark ===")
    print(f"composition={COMPOSITION} frames={FRAMES}")
    for r in results:
        print(f"{r['label']:>14}: {r['seconds']:7.1f}s")
    if speedup is not None:
        print(f"{'speedup':>14}: {speedup:7.2f}x")


HEAVY_COMPOSITION = """      />
      <Composition
        id="HeavyScene"
        component={HeavyScene}
        fps={30}
        durationInFrames={150}
        width={1920}
        height={1080}
      />
"""

HEAVY_SCENE_TSX = r'''import { ThreeCanvas } from "@remotion/three";
import { useLayoutEffect, useMemo, useRef } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import * as THREE from "three";

// GPU benchmark scene: 20,000 lit, shadow-casting instanced meshes at 1080p.
const COUNT = 20000;

const Field: React.FC = () => {
  const frame = useCurrentFrame();
  const ref = useRef<THREE.InstancedMesh>(null);
  const seeds = useMemo(
    () => Array.from({ length: COUNT }, (_, i) => {
      const r = 4 + ((i * 7919) % 1000) / 60;
      const a = (i * 2.399963) % (Math.PI * 2);
      const y = (((i * 104729) % 1000) / 1000 - 0.5) * 14;
      return { r, a, y, s: 0.12 + ((i * 31) % 100) / 400 };
    }),
    [],
  );
  useLayoutEffect(() => {
    const mesh = ref.current;
    if (!mesh) return;
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const color = new THREE.Color();
    seeds.forEach((p, i) => {
      const a = p.a + frame * 0.01 * (1 + (i % 5) * 0.2);
      q.setFromEuler(new THREE.Euler(frame * 0.03 + i, frame * 0.02, 0));
      m.compose(
        new THREE.Vector3(Math.cos(a) * p.r, p.y + Math.sin(frame * 0.05 + i) * 0.4, Math.sin(a) * p.r),
        q,
        new THREE.Vector3(p.s, p.s, p.s),
      );
      mesh.setMatrixAt(i, m);
      mesh.setColorAt(i, color.setHSL((i / COUNT + frame / 300) % 1, 0.7, 0.55));
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }, [frame, seeds]);

  return (
    <instancedMesh ref={ref} args={[undefined, undefined, COUNT]} castShadow receiveShadow>
      <icosahedronGeometry args={[1, 3]} />
      <meshStandardMaterial roughness={0.35} metalness={0.4} />
    </instancedMesh>
  );
};

export const HeavyScene: React.FC = () => {
  const { width, height } = useVideoConfig();
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ backgroundColor: "#0b1020" }}>
      <ThreeCanvas
        width={width}
        height={height}
        shadows
        dpr={1}
        camera={{ position: [0, 6, 30], fov: 50 }}
      >
        <ambientLight intensity={0.25} />
        <directionalLight
          castShadow
          position={[Math.cos(frame / 40) * 20, 25, Math.sin(frame / 40) * 20]}
          intensity={2.2}
          shadow-mapSize-width={2048}
          shadow-mapSize-height={2048}
        />
        <pointLight position={[0, 0, 0]} intensity={60} color="#ff7a45" />
        <Field />
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -8, 0]} receiveShadow>
          <planeGeometry args={[120, 120]} />
          <meshStandardMaterial color="#1a2238" />
        </mesh>
      </ThreeCanvas>
    </AbsoluteFill>
  );
};
'''


if __name__ == "__main__":
    main()
