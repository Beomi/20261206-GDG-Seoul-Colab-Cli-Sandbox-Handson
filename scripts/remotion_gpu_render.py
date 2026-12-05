"""Remotion GPU vs CPU render benchmark for a Colab GPU session.

Run from your local terminal (or let your agent run it):

    colab new -s render-l4 --gpu L4
    colab exec -s render-l4 --timeout 0 -f scripts/remotion_gpu_render.py

What it does inside the Colab VM:
  1. Checks the GPU with nvidia-smi.
  2. Installs Node.js 22 if the VM's Node is missing or too old for Remotion.
  3. Installs the Linux libraries Chrome for Testing needs.
  4. Scaffolds the official Remotion three.js template (WebGL scene) in /content/sandbox.
  5. Renders the same composition twice and times it:
       - CPU: --gl=swangle (software WebGL)
       - GPU: --gl=angle-egl --chrome-mode=chrome-for-testing (hardware WebGL)
  6. Copies both MP4 files to the Drive house folder if Drive is mounted.

Environment overrides: REMOTION_FRAMES (default "0-299"), REMOTION_SKIP_CPU=1.
"""

import os
import re
import shutil
import subprocess
import time

SANDBOX = "/content/sandbox"
PROJECT = os.path.join(SANDBOX, "remotion-demo")
DRIVE_RENDERS = "/content/drive/MyDrive/colab-agent-house/renders"
COMPOSITION = "Scene"
FRAMES = os.environ.get("REMOTION_FRAMES", "0-299")
SKIP_CPU = os.environ.get("REMOTION_SKIP_CPU") == "1"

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


def node_major():
    if not shutil.which("node"):
        return 0
    out = subprocess.run(["node", "-v"], text=True, capture_output=True).stdout
    match = re.match(r"v(\d+)", out.strip())
    return int(match.group(1)) if match else 0


def render(label, extra_flags):
    out = os.path.join(SANDBOX, f"remotion-{label}.mp4")
    start = time.perf_counter()
    sh(f"npx remotion render {COMPOSITION} {out} --frames={FRAMES} {extra_flags}", cwd=PROJECT)
    elapsed = time.perf_counter() - start
    print(f"[{label}] {elapsed:.1f}s -> {out}", flush=True)
    return label, elapsed, out


def main():
    os.makedirs(SANDBOX, exist_ok=True)

    gpu = sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader", check=False)
    if gpu.returncode != 0:
        print("[WARN] No NVIDIA GPU found. Create the session with: colab new -s render-l4 --gpu L4")

    if node_major() < 22:
        sh("curl -fsSL https://deb.nodesource.com/setup_22.x | bash -")
        sh("apt-get install -y nodejs")
    sh("node -v")

    sh("apt-get install -y " + " ".join(CHROME_DEPS), check=False)

    if not os.path.exists(os.path.join(PROJECT, "package.json")):
        sh("npx -y create-video@latest --yes --three remotion-demo", cwd=SANDBOX)

    results = []
    if not SKIP_CPU:
        results.append(render("cpu-swangle", "--gl=swangle"))
    results.append(render(
        "gpu-angle-egl",
        "--gl=angle-egl --chrome-mode=chrome-for-testing --enable-multiprocess-on-linux",
    ))

    if os.path.ismount("/content/drive"):
        os.makedirs(DRIVE_RENDERS, exist_ok=True)
        for _, _, path in results:
            shutil.copy2(path, DRIVE_RENDERS)
        os.sync()
        print(f"Copied renders to {DRIVE_RENDERS}")

    print("\n=== Remotion render benchmark ===")
    print(f"composition={COMPOSITION} frames={FRAMES}")
    for label, elapsed, _ in results:
        print(f"{label:>14}: {elapsed:7.1f}s")
    if len(results) == 2 and results[1][1] > 0:
        print(f"{'speedup':>14}: {results[0][1] / results[1][1]:7.2f}x")


if __name__ == "__main__":
    main()
