---
name: colab-agent-house
description: Use the `colab` CLI (`google-colab-cli`) to read/write files, analyze data, and run Python or shell tasks safely inside an isolated Google Colab VM (`/content/sandbox`) and scoped Google Drive workspace (`/content/drive/MyDrive/colab-agent-house`) instead of touching the user's local machine.
---

# Skill: Colab Agent House Operator

Use this skill whenever the user asks you to inspect files, write reports, process datasets, run Python experiments, or execute arbitrary workspace commands inside their safe Google Colab environment (`agent-house`).

## Core Mental Model

- **Remote isolated VM**: Each Colab session (`-s agent-house`) is a persistent Jupyter kernel running on an isolated Linux VM in Google Colab. Variables, imports, and state persist across `colab exec` calls.
- **Two designated workspaces inside the VM**:
  - **Ephemeral scratch**: `/content/sandbox` (disposable; reset when the VM stops).
  - **Persistent Drive house**: `/content/drive/MyDrive/colab-agent-house` (backed by Google Drive Trash & Version History).
- When the task calls for local source or documentation edits, keep them inside the project directory. Save explicitly requested downloads there too. With the project’s `PreToolUse` hook enabled, follow its denial reason and move temporary files to `/content/sandbox`. Run Python, data processing, tests and package installs on the remote `agent-house` session.

## Non-Negotiable House Rules

1. **Human bootstraps, Agent operates**:
   - **Never** run interactive commands that wait on a human TTY or browser flow: `colab drivemount`, `colab auth`, `colab repl` (without piped stdin), or bare `colab ssh` (without `-- CMD`).
   - Always check `colab sessions` or run a quick read-only `colab exec` check first. If no session exists or `/content/drive` is not mounted, **stop and ask the user** to run:
     - `colab new -s agent-house`
     - `colab drivemount -s agent-house`
     - (fallback) `colab exec -s agent-house --timeout 45 -f scripts/mount_drive_retry.py`
2. **Scoped Drive access ONLY**:
   - Only read, list, write, or delete inside `/content/sandbox` and `/content/drive/MyDrive/colab-agent-house`.
   - **Never** inspect, list, modify, or delete `/content/drive/MyDrive` root or any sibling personal folders outside `/content/drive/MyDrive/colab-agent-house`.
   - **Never** run destructive root-level commands (`rm -rf /`, `rm -rf /content/drive`, etc.).
3. **Flush Drive writes**:
   - After writing or deleting important files under `/content/drive/MyDrive/colab-agent-house`, call `os.sync()` in Python so Google Drive (`drivefs`) flushes changes promptly.
4. **Reliable execution, liveness & exit codes**:
   - Prefer `colab exec -s agent-house -f <local_script.py>` or a quoted heredoc (`colab exec -s agent-house --timeout 60 <<'PY'`).
   - **Long-running offload**: Colab maintains VM liveness via **active kernel execution** (not background OS processes alone). For long jobs, pass `--timeout 0` (disables idle-output timeout) and keep work running inside the kernel rather than detaching via `nohup ... &` and leaving the kernel `IDLE`. Periodically save checkpoints to `/content/drive/MyDrive/colab-agent-house` with `os.sync()` (on Colab Pro/Pro+, active background execution can run up to 24h, though checkpoints protect against early preemption).
   - Remember IPython `!cmd` shell escapes do **not** propagate non-zero exit codes reliably; use Python `subprocess.run(..., check=True)` or `colab ssh -s agent-house -- <cmd>` (if SSH keys are configured) when exit codes matter.
5. **Auditability & cleanup**:
   - Export session history when finishing significant tasks (`colab log -s agent-house -o execution_log.md` if requested).
   - Remind the user to run `colab stop -s agent-house` when they are completely done so idle compute resources are released.

## Quick Command Reference

```bash
# Check active sessions and status
colab sessions
colab status -s agent-house

# Run Python via stdin (always pass -s agent-house)
colab exec -s agent-house --timeout 45 <<'PY'
import os
print("Mounted:", os.path.ismount("/content/drive"))
print("House files:", sorted(os.listdir("/content/drive/MyDrive/colab-agent-house")))
PY

# Run a local Python script on the remote VM (auto-transmitted; no upload needed)
colab exec -s agent-house -f analyze.py

# Install packages inside the VM
colab install -s agent-house pandas matplotlib

# Transfer specific artifacts only when explicitly requested
colab upload -s agent-house local_input.csv /content/sandbox/local_input.csv
colab download -s agent-house /content/drive/MyDrive/colab-agent-house/report.md ./report.md

# Attach browser UI to inspect the live session or export logs
colab url -s agent-house
colab log -s agent-house -o session_audit.md
```

## Recovery Cheat Sheet

- **401 / 403 authentication error**: Ask the user to run `colab whoami` (or `colab logout` then re-auth), or switch to `--auth=adc` if configured. Do **not** run `colab auth` to fix CLI auth—`colab auth` is only for VM-side GCP SDKs.
- **404 / session pruned**: The free Colab VM expired or was stopped. Ask the user to run `colab new -s agent-house` and `colab drivemount -s agent-house`.
- **Wedged / frozen Python kernel**: Run `colab restart-kernel -s agent-house` (preserves VM files while resetting Python memory).
