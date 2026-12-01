"""Talks to the sheetkernel binary: writes a JSON job, runs it, parses the result."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from .fold import SheetLayout

REPO = Path(__file__).resolve().parent.parent
KERNEL = Path(os.environ.get("QFOLD_KERNEL", REPO / "kernel" / "build" / "sheetkernel"))


_lap = [None]


def lap(what: str) -> None:
    """QFOLD_TIME=1: one line to stderr for each stage of a build, with the
    seconds it took. The first place to look when a build feels slow."""
    if not os.environ.get("QFOLD_TIME"):
        return
    now = time.perf_counter()
    if _lap[0] is not None:
        print(f"[time] {now - _lap[0]:7.2f} s  {what}", file=sys.stderr, flush=True)
    _lap[0] = now


def _jsonable(x):
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    raise TypeError(f"not JSON serialisable: {type(x)}")


def cache_dir() -> Path | None:
    """Where the kernel keeps what it has worked out (shapes it built or read,
    measurements, overlaps, distances), so a build after a small change only
    does what the change touched. QFOLD_CACHE names the folder; "off" turns it
    off. Nothing in it is needed: deleting it costs one slow build."""
    where = os.environ.get("QFOLD_CACHE", "")
    if where.lower() in ("off", "0", "no"):
        return None
    return Path(where) if where else Path.home() / ".cache" / "qfold"


def flat_body(lay: SheetLayout, name: str | None = None) -> dict:
    """The flat pattern of a sheet metal body as a kernel body prototype."""
    return {"name": name or f"{lay.body.name}#flat", "plates": lay.plates_flat, "sectors": []}


def run(job: dict, workdir: Path, tag: str = "kernel") -> dict:
    workdir.mkdir(parents=True, exist_ok=True)
    job = dict(job)
    job.setdefault("bodies", [])
    if "cache" not in job and cache_dir() is not None:
        job["cache"] = str(cache_dir())
    result = workdir / f"{tag}_result.json"
    job["result"] = str(result)
    job_path = workdir / f"{tag}_job.json"
    # allow_nan=False: NaN/Infinity aren't JSON and would only fail later.
    job_path.write_text(json.dumps(job, default=_jsonable, allow_nan=False))
    if not KERNEL.exists():
        raise FileNotFoundError(f"sheetkernel not built: {KERNEL} (run scripts/bootstrap.sh)")
    if result.exists():
        result.unlink()
    proc = subprocess.run([str(KERNEL), str(job_path)], capture_output=True, text=True)
    res = None
    if result.exists():
        try:
            res = json.loads(result.read_text())
        except json.JSONDecodeError as e:
            raise RuntimeError(f"sheetkernel wrote an unreadable result ({e}); job: {job_path}")
    if res is None or proc.returncode != 0 or not res.get("ok"):
        why = (res or {}).get("error") or proc.stderr.strip() or proc.stdout.strip()[-2000:]
        raise RuntimeError(f"sheetkernel failed (exit {proc.returncode}): {why}; job: {job_path}")
    return res


def inspect_step(path: Path, workdir: Path | None = None) -> list[dict]:
    """The product tree of a STEP file: names, local transforms, paths."""
    path = Path(path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"no STEP file at {path}")
    # Reading a board's STEP takes seconds and its tree only changes when the
    # file does: kept under the file's path, size and time.
    kept = None
    if cache_dir() is not None:
        st = path.stat()
        name = hashlib.sha1(f"tree 1|{path}|{st.st_size}|{st.st_mtime_ns}".encode()).hexdigest()
        kept = cache_dir() / "tree" / f"{name}.json"
        if kept.exists():
            try:
                return json.loads(kept.read_text())
            except json.JSONDecodeError:
                pass
    job = {"outputs": {"inspect_step": [str(path)]}}
    if workdir is not None:
        tree = run(job, Path(workdir), tag="inspect")["inspect_step"][str(path)]
    else:
        with tempfile.TemporaryDirectory() as tmp:
            tree = run(job, Path(tmp), tag="inspect")["inspect_step"][str(path)]
    if kept is not None:
        try:
            kept.parent.mkdir(parents=True, exist_ok=True)
            tmp_file = kept.with_suffix(f".{os.getpid()}.tmp")
            tmp_file.write_text(json.dumps(tree))
            tmp_file.replace(kept)
        except OSError:
            pass
    return tree
