"""Render this project on a Colab GPU session, working inside Google Drive.

    colab exec -s render-l4 --timeout 0 -f tools/render_on_colab.py

Layout (programs outside Drive, source + results inside Drive):

    /content/drive/MyDrive/colab-agent-house/logo-reveal/   <- work folder (cwd)
    ├── src/  public/  tools/  package.json                  # source you edit
    └── renders/<run-id>.mp4                                 # results
    /content/package.json, /content/node_modules/            <- npm packages (VM)

Node finds /content/node_modules because /content is a parent folder of the
work folder. Environment overrides: LOGO_PROJECT, LOGO_STILLS="30,60,93,..."
(render preview JPEGs instead of the video).
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone

PROJECT = os.environ.get("LOGO_PROJECT", "/content/drive/MyDrive/colab-agent-house/logo-reveal")
DEPS_DIR = "/content"
BIN = f"{DEPS_DIR}/node_modules/.bin/remotion"
STILLS = [int(x) for x in os.environ.get("LOGO_STILLS", "").split(",") if x.strip()]
GPU = "--gl=angle-egl --chrome-mode=chrome-for-testing --enable-multiprocess-on-linux"
EGL_JSON = "/usr/share/glvnd/egl_vendor.d/10_nvidia.json"
EGL_LIB = "/usr/lib64-nvidia/libEGL_nvidia.so.0"
CHROME_DEPS = ("libnss3 libdbus-1-3 libatk1.0-0t64 libatk-bridge2.0-0t64 libgbm1 libasound2t64 libxrandr2 "
               "libxkbcommon0 libxfixes3 libxcomposite1 libxdamage1 libpango-1.0-0 libcairo2 libcups2t64")


def sh(cmd, cwd=None):
    print(f"$ {cmd}", flush=True)
    r = subprocess.run(cmd, shell=True, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(r.stdout[-2500:], flush=True)
    if r.returncode:
        sys.exit(f"Command failed ({r.returncode}): {cmd}")


def merge_deps():
    """Add this project's dependencies to /content/package.json (shared by all projects)."""
    mine = json.load(open(os.path.join(PROJECT, "package.json")))
    path = os.path.join(DEPS_DIR, "package.json")
    shared = json.load(open(path)) if os.path.exists(path) else {"name": "colab-shared-deps", "private": True}
    before = json.dumps(shared, sort_keys=True)
    for key in ("dependencies", "devDependencies"):
        shared.setdefault(key, {}).update(mine.get(key, {}))
    if json.dumps(shared, sort_keys=True) != before or not os.path.exists(BIN):
        json.dump(shared, open(path, "w"), indent=2)
        sh("npm install --no-audit --no-fund", cwd=DEPS_DIR)
    print(f"[deps] {DEPS_DIR}/node_modules ready (outside Drive)", flush=True)


def ensure_chrome():
    """Download Chrome for Testing into /content (outside Drive) and return its path.

    Remotion downloads the browser into <work folder>/node_modules/.remotion by
    default, which would put a 200 MB browser inside Drive (and it crashes there).
    """
    pattern = f"{DEPS_DIR}/node_modules/.remotion/chrome-for-testing/*/linux64/chrome-linux64/chrome"
    if not glob.glob(pattern):
        # `remotion browser ensure` ignores --chrome-mode, so call the Node API from /content.
        sh("""node -e "require('@remotion/renderer').ensureBrowser({chromeMode: 'chrome-for-testing'})" """, cwd=DEPS_DIR)
    return sorted(glob.glob(pattern))[-1]


def main():
    if not os.path.ismount("/content/drive"):
        sys.exit("Drive is not mounted. Run: colab drivemount -s render-l4")
    if os.path.exists(EGL_LIB) and not os.path.exists(EGL_JSON):
        json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": EGL_LIB}}, open(EGL_JSON, "w"))
        print("[gpu] Registered NVIDIA EGL driver", flush=True)
    if subprocess.run("node -v | grep -q '^v2[2-9]'", shell=True).returncode:
        sh("curl -fsSL https://deb.nodesource.com/setup_22.x | bash - && apt-get install -y -qq nodejs")
    if subprocess.run("dpkg -s libatk1.0-0t64 >/dev/null 2>&1", shell=True).returncode:
        sh(f"apt-get update -qq && apt-get install -y -qq {CHROME_DEPS}")
    merge_deps()
    stray = os.path.join(PROJECT, "node_modules")
    if os.path.isdir(stray):  # left over from a run without --browser-executable
        shutil.rmtree(stray)
    chrome = ensure_chrome()

    sh("python3 tools/make_sound.py", cwd=PROJECT)  # writes public/sound.wav into Drive

    common = f"--bundle-cache=false --browser-executable={chrome} {GPU}"
    if STILLS:
        out_dir = os.path.join(PROJECT, "previews")
        os.makedirs(out_dir, exist_ok=True)
        for f in STILLS:
            sh(f"{BIN} still LogoReveal {out_dir}/frame-{f:03d}.jpg --frame={f} --image-format=jpeg --scale=0.5 {common}", cwd=PROJECT)
        return

    out_dir = os.path.join(PROJECT, "renders")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, datetime.now(timezone.utc).strftime("logo-reveal-%Y%m%d-%H%M%S.mp4"))
    start = time.perf_counter()
    sh(f"{BIN} render LogoReveal {out} --crf=14 {common}", cwd=PROJECT)
    print(f"[drive] {out} ({os.path.getsize(out) / 1e6:.1f} MB, {time.perf_counter() - start:.1f}s)", flush=True)
    junk = [p for p in ("node_modules", ".cache") if os.path.exists(os.path.join(PROJECT, p))]
    print("[check] program files inside Drive work folder:", junk or "none", flush=True)


if __name__ == "__main__":
    main()
