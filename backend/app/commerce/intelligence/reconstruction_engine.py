"""Async manager for the isolated Meta MHR + MediaPipe reconstruction worker."""

from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]
POC_PYTHON = REPO_ROOT / "experiments/digital-human-poc/.venv/bin/python"
WORKER_SCRIPT = Path(__file__).resolve().parent / "mhr_worker.py"
STORAGE_MODELS_DIR = REPO_ROOT / "backend/storage/tryon_models"


class ReconstructionError(RuntimeError):
    """Base error for live MHR + MediaPipe reconstruction."""


class ReconstructionUnavailableError(ReconstructionError):
    """Raised when the isolated MHR + MediaPipe worker or assets are unavailable."""


class ReconstructionValidationError(ReconstructionError):
    """Raised when submitted frames fail pose detection or quality checks."""


class ReconstructionTimeoutError(ReconstructionError):
    """Raised when MHR fitting exceeds the allowed timeout."""


class _MHRWorkerManager:
    def __init__(self) -> None:
        self._proc: asyncio.subprocess.Process | None = None
        self._start_lock = asyncio.Lock()
        self._infer_sem = asyncio.Semaphore(1)

    async def _ensure_started(self) -> asyncio.subprocess.Process:
        async with self._start_lock:
            if self._proc is not None and self._proc.returncode is None:
                return self._proc

            if not POC_PYTHON.exists():
                raise ReconstructionUnavailableError(
                    "Isolated MHR + MediaPipe Python runtime not found at experiments/digital-human-poc/.venv."
                )
            if not WORKER_SCRIPT.exists():
                raise ReconstructionUnavailableError("MHR worker script is missing.")

            import os

            env = os.environ.copy()
            env.setdefault("MPLCONFIGDIR", "/tmp/auren_mplconfig")
            Path(env["MPLCONFIGDIR"]).mkdir(parents=True, exist_ok=True)

            self._proc = await asyncio.create_subprocess_exec(
                str(POC_PYTHON),
                str(WORKER_SCRIPT),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
                limit=10 * 1024 * 1024,
            )

            assert self._proc.stdout is not None
            try:
                ready_line = await asyncio.wait_for(self._proc.stdout.readline(), timeout=45.0)
            except asyncio.TimeoutError as exc:
                await self.shutdown()
                raise ReconstructionUnavailableError(
                    "Timed out loading Meta MHR + MediaPipe models."
                ) from exc

            if not ready_line:
                err_txt = ""
                if self._proc.stderr is not None:
                    err_txt = (await self._proc.stderr.read()).decode("utf-8", errors="ignore")[-400:]
                await self.shutdown()
                raise ReconstructionUnavailableError(
                    f"MHR worker failed to start: {err_txt or 'unexpected EOF'}"
                )

            ready_data = json.loads(ready_line.decode("utf-8"))
            if not ready_data.get("ready"):
                await self.shutdown()
                raise ReconstructionUnavailableError("MHR worker did not signal readiness.")
            return self._proc

    async def reconstruct(
        self,
        *,
        customer_id: str,
        frames: list[dict[str, str]],
        height_cm: float,
        complexion_hex: str = "#c89673",
        timeout_s: float = 60.0,
    ) -> dict[str, Any]:
        if not frames:
            raise ReconstructionValidationError("At least one frame is required.")

        out_dir = STORAGE_MODELS_DIR / customer_id
        out_dir.mkdir(parents=True, exist_ok=True)
        out_glb = out_dir / "mhr_reconstructed.glb"

        async with self._infer_sem:
            proc = await self._ensure_started()
            assert proc.stdin is not None and proc.stdout is not None

            req_id = uuid.uuid4().hex
            payload = {
                "req_id": req_id,
                "frames": frames,
                "height_cm": height_cm,
                "complexion_hex": complexion_hex,
                "output_glb_path": str(out_glb),
            }
            proc.stdin.write((json.dumps(payload) + "\n").encode("utf-8"))
            await proc.stdin.drain()

            try:
                raw_line = await asyncio.wait_for(proc.stdout.readline(), timeout=timeout_s)
            except asyncio.TimeoutError as exc:
                await self.shutdown()
                raise ReconstructionTimeoutError(
                    f"MHR multi-view fitting timed out after {timeout_s:.0f}s."
                ) from exc

            if not raw_line:
                await self.shutdown()
                raise ReconstructionUnavailableError("MHR worker exited unexpectedly.")

            resp = json.loads(raw_line.decode("utf-8"))
            if not resp.get("ok"):
                raise ReconstructionValidationError(
                    str(resp.get("error") or "MHR reconstruction failed.")
                )
            return resp

    async def shutdown(self) -> None:
        if self._proc is not None:
            try:
                if self._proc.returncode is None:
                    self._proc.terminate()
                    await asyncio.wait_for(self._proc.wait(), timeout=3.0)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            finally:
                self._proc = None


_manager = _MHRWorkerManager()


async def reconstruct_from_multiview_frames(
    *,
    customer_id: str,
    frames: list[dict[str, str]],
    height_cm: float,
    complexion_hex: str = "#c89673",
    timeout_s: float = 60.0,
) -> dict[str, Any]:
    return await _manager.reconstruct(
        customer_id=customer_id,
        frames=frames,
        height_cm=height_cm,
        complexion_hex=complexion_hex,
        timeout_s=timeout_s,
    )


async def shutdown_reconstruction_worker() -> None:
    await _manager.shutdown()


def get_customer_reconstructed_glb_path(customer_id: str) -> Path | None:
    p = STORAGE_MODELS_DIR / customer_id / "mhr_reconstructed.glb"
    return p if p.exists() and p.is_file() else None
