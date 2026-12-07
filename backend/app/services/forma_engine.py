"""
Forma engine adapter (https://github.com/wrong-nebula/forma, GPL-3.0).

Forma is used as an *external tool* (CLI via npx / global npm install), never
vendored. It evaluates the Forma-Pipe DSL and writes STL / STEP / PNG itself,
so no separate preview renderer is needed.
"""
from __future__ import annotations

import asyncio
import os
import shlex
import subprocess
import time
from functools import lru_cache

from app.config import settings
from app.services.executor import ExecutionResult
from app.utils.file_manager import (
    job_forma_script_path,
    job_log_path,
    job_preview_path,
    job_step_path,
    job_stl_path,
)

_FALLBACK_SPEC = (
    "Forma-Pipe: name = prim | op | op ... e.g. "
    "`plate = box(40,30,5) | cut(cyl(4,10), at=[(10,10,0),(-10,-10,0)])`. "
    "Prims: box cyl cone sphere torus pipe revolve extrude2d loft. "
    "Ops: add cut intersect mirror array bevel shell move rot scale."
)

_SYSTEM_TEMPLATE = """\
You are a 3D modeling assistant that writes Forma-Pipe scripts (a compact
declarative language) for the Forma geometry engine.

Rules:
- Reply with a SHORT explanation and exactly ONE fenced code block tagged `forma`
  (```forma ... ```). Do NOT use ```python.
- Start the script with `units("mm")` and give real-world dimensions in mm.
- Never use load(...), file paths, or imports. The last statement is exported.
- Build watertight solids (strict mode rejects non-manifold results).
- Z is up.

Language reference (from `forma spec`):

{spec}
"""


def _forma_argv(*args: str) -> list[str]:
    return [*shlex.split(settings.forma_command), *args]


_SECRET_HINTS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "DATABASE_URL")


def _env() -> dict[str, str]:
    # Node/npx needs PATH, HOME and any proxy / npm settings to resolve the
    # package; Forma-Pipe cannot execute code, but keep API secrets out anyway.
    env = {k: v for k, v in os.environ.items() if not any(h in k.upper() for h in _SECRET_HINTS)}
    env.setdefault("PATH", "/usr/local/bin:/usr/bin:/bin")
    env.setdefault("HOME", "/tmp")
    env["TMPDIR"] = "/tmp"
    return env


@lru_cache(maxsize=1)
def forma_system_prompt() -> str:
    """Build the Forma system prompt from `forma spec` (cached; blocking)."""
    try:
        out = subprocess.run(
            _forma_argv("spec"),
            capture_output=True, text=True, timeout=120, env=_env(),
        )
        spec = out.stdout.strip() if out.returncode == 0 and out.stdout.strip() else _FALLBACK_SPEC
    except (OSError, subprocess.TimeoutExpired):
        spec = _FALLBACK_SPEC
    return _SYSTEM_TEMPLATE.format(spec=spec)


def forma_available() -> bool:
    try:
        r = subprocess.run(_forma_argv("version"), capture_output=True, timeout=60, env=_env())
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _run_eval(script_path: str, out: str, render: str | None) -> subprocess.CompletedProcess[str]:
    argv = _forma_argv("eval", "--strict", "--unit", "mm", "--out", out)
    if render:
        argv += ["--render", render]
    argv.append(script_path)
    return subprocess.run(
        argv,
        capture_output=True,
        text=True,
        timeout=settings.forma_timeout_seconds,
        env=_env(),
    )


async def execute_forma_script(job_id: str) -> ExecutionResult:
    """Evaluate job's script.forma → output.stl (+ preview PNG, + STEP best-effort)."""
    script = str(job_forma_script_path(job_id))
    stl, png, step = str(job_stl_path(job_id)), str(job_preview_path(job_id)), str(job_step_path(job_id))
    loop = asyncio.get_event_loop()
    t0 = time.monotonic()

    try:
        proc = await loop.run_in_executor(None, _run_eval, script, stl, png)
        stdout, stderr, rc = proc.stdout or "", proc.stderr or "", proc.returncode
        if rc == 0:
            # STEP is a bonus; failure here does not fail the job.
            try:
                await loop.run_in_executor(None, _run_eval, script, step, None)
            except (OSError, subprocess.TimeoutExpired):
                pass
    except subprocess.TimeoutExpired:
        return ExecutionResult(False, "", f"Forma timed out after {settings.forma_timeout_seconds}s",
                               int((time.monotonic() - t0) * 1000), False, False)
    except OSError as exc:
        return ExecutionResult(False, "", f"Cannot run Forma ({settings.forma_command}): {exc}",
                               int((time.monotonic() - t0) * 1000), False, False)

    if stderr:
        job_log_path(job_id).write_text(stderr, encoding="utf-8")

    def _ok(path: str) -> bool:
        return os.path.exists(path) and os.path.getsize(path) > 0

    stl_ok = _ok(stl)
    return ExecutionResult(
        success=rc == 0 and stl_ok,
        stdout=stdout,
        stderr=stderr or ("" if rc == 0 else stdout),
        execution_time_ms=int((time.monotonic() - t0) * 1000),
        stl_exists=stl_ok,
        step_exists=_ok(step),
    )
