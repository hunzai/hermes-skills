"""Run a Replicate prediction at most once — never pay twice for the same render.

`replicate.run()` creates a paid prediction and then blocks on one long read.
When that read times out, the prediction keeps running (and is billed) on
Replicate, but the caller loses its id — so a retry creates and pays for a
second one. This module closes that gap:

1. Before creating, look in `<base>/_pending.json` for an entry with the same
   key (output stem + model) and the same input fingerprint. If one exists,
   resume that prediction instead of creating a new one.
2. Create with `replicate.predictions.create(...)` and write its id to the
   ledger IMMEDIATELY, before waiting.
3. Wait with short polling requests (`reload()`), not one long blocking read.
4. On success return the output; the caller calls `done()` only after the file
   is saved, so a failed download is resumed (re-downloaded) on the next run.
   A failed/canceled prediction is dropped so the next run may create anew.

If the wait outlasts `max_wait_s`, the entry is KEPT and a `StillRunning` error
says so — re-running the same command resumes that prediction (no new charge).
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import replicate

LEDGER_NAME = "_pending.json"
POLL_S = 3.0
MAX_WAIT_S = float(os.getenv("REPLICATE_MAX_WAIT_S", "1800"))
_RUNNING = {"starting", "processing"}


class StillRunning(RuntimeError):
    """The prediction is still running on Replicate; re-run to resume it."""


def fingerprint(payload: dict, base_dir: Path, media_keys: tuple[str, ...] = ()) -> str:
    """Stable hash of the request: the payload JSON plus size/mtime of local media
    files it points at, so an edited prompt or a re-rendered still is a new job."""
    h = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode())
    for key in media_keys:
        vals = payload.get(key)
        for v in (vals if isinstance(vals, list) else [vals]):
            if isinstance(v, str) and not v.startswith(("http://", "https://")):
                p = (base_dir / v).resolve()
                if p.exists():
                    st = p.stat()
                    h.update(f"{p}:{st.st_size}:{int(st.st_mtime)}".encode())
    return h.hexdigest()[:16]


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def _save(path: Path, data: dict) -> None:
    if not data:
        path.unlink(missing_ok=True)
        return
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _wait(pred, max_wait_s: float):
    deadline = time.time() + max_wait_s
    while pred.status in _RUNNING:
        if time.time() > deadline:
            raise StillRunning(
                f"prediction {pred.id} still {pred.status} after {int(max_wait_s)}s — "
                f"it is NOT lost: re-run the same command to resume it (no new charge)")
        time.sleep(POLL_S)
        try:
            pred.reload()
        except Exception:  # noqa: BLE001 — a dropped poll is not a failed job
            time.sleep(POLL_S)
    return pred


def run_once(model: str, request: dict, ledger_dir: Path, key: str, fp: str,
             max_wait_s: float = MAX_WAIT_S):
    """Return (output, prediction_id, resumed). Never creates a second prediction
    for the same key+fingerprint while one is running or awaiting download."""
    path = ledger_dir / LEDGER_NAME
    ledger = _load(path)
    entry = ledger.get(key)
    resumed = False
    pred = None
    if entry and entry.get("fingerprint") == fp:
        pred = replicate.predictions.get(entry["id"])
        if pred.status in _RUNNING or pred.status == "succeeded":
            resumed = True
        else:  # failed / canceled: nothing to recover, allow a fresh run
            ledger.pop(key, None)
            _save(path, ledger)
            pred = None
    if pred is None:
        pred = replicate.predictions.create(model=model, input=request)
        ledger[key] = {"id": pred.id, "model": model, "fingerprint": fp,
                       "created": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        _save(path, ledger)
    pred = _wait(pred, max_wait_s)
    if pred.status != "succeeded":
        ledger.pop(key, None)
        _save(path, ledger)
        raise RuntimeError(f"prediction {pred.id} {pred.status}: {pred.error}")
    return pred.output, pred.id, resumed


def done(ledger_dir: Path, key: str) -> None:
    """Drop the entry once the output file is safely on disk."""
    path = ledger_dir / LEDGER_NAME
    ledger = _load(path)
    if ledger.pop(key, None) is not None:
        _save(path, ledger)


def pending_for(ledger_dir: Path, key: str) -> dict | None:
    return _load(ledger_dir / LEDGER_NAME).get(key)
