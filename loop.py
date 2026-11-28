#!/usr/bin/env python3
"""Daily loop for the PaxiulClips story factory.

GitHub's scheduler skips cron slots under load, so the workflow knocks every
30 minutes and THIS script decides.  Knocks outside the posting window exit
in seconds; a full production cycle (new story -> voice -> art -> render ->
QC -> post) runs only when both hold:

  1. inside the US-prime window (default 00:50-02:40 UTC = ~8-9:40 PM Eastern),
  2. at least 23.5h since the last successful post (or no post yet).

Manual `workflow_dispatch` with force=true posts immediately (used for
verification) unless something was posted in the last 30 minutes.

State (state/state.json) is written by factory/run.py and committed back by
the workflow — it dedupes runs, tracks used stories, and keeps the repo
active so GitHub never auto-disables the schedule.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "state" / "state.json"

MIN_GAP = 23.5 * 3600          # hours between posts (scheduled cadence)
FORCE_MIN_GAP = 30 * 60        # manual forced runs may not double-post


def log(msg: str) -> None:
    print(f"[loop] {msg}", flush=True)


def load_state() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"last_post": None, "count": 0, "used_stories": ["dune4"]}


def in_window(now: dt.datetime) -> bool:
    """US-evening window in UTC, 'HH:MM-HH:MM'."""
    spec = os.environ.get("POST_WINDOW_UTC", "00:50-02:40")
    a, _, b = spec.partition("-")
    h1, m1 = (int(x) for x in a.split(":"))
    h2, m2 = (int(x) for x in b.split(":"))
    mins = now.hour * 60 + now.minute
    return h1 * 60 + m1 <= mins < h2 * 60 + m2


def main() -> int:
    force = (os.environ.get("FORCE", "").strip().lower() in ("1", "true", "yes"))
    now = dt.datetime.now(dt.timezone.utc)
    st = load_state()

    last = st.get("last_post")
    since = None
    if last:
        try:
            since = (now - dt.datetime.fromisoformat(last)).total_seconds()
        except Exception:
            since = None

    if force:
        if since is not None and since < FORCE_MIN_GAP:
            log(f"forced run, but a post happened {since / 60:.0f} min ago "
                f"- double-post guard, exiting")
            return 0
        log(f"forced run - producing + posting now")
    else:
        if not in_window(now):
            log(f"outside posting window (US prime) - knock no-op")
            return 0
        if since is not None and since < MIN_GAP:
            log(f"already posted {since / 3600:.1f}h ago (< {MIN_GAP / 3600}h) - no-op")
            return 0
        log("in window and due - producing today's story")

    r = subprocess.run([sys.executable, str(ROOT / "factory" / "run.py")], cwd=str(ROOT))
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
