#!/usr/bin/env python3
"""Daily loop for "The $4 Book" — posts the approved film once a day.

Design (mirrors the proven grand6-loop pattern):

  GitHub's scheduler skips cron slots under load, so the workflow knocks every
  30 minutes and THIS script decides. Knocks outside the posting window exit
  in seconds; a post is made only when both conditions hold:

    1. inside the US-prime window (default 00:50-02:40 UTC = ~8-9:40 PM Eastern),
    2. at least 23.5h since the last successful post (or no post yet).

  That pins the daily post to US evening prime time, survives skipped slots
  (a missed window just shifts the post to the next day's window), and never
  double-posts (workflow concurrency + the 23.5h gap + a 30-min guard on
  manual forced runs).

  Manual `workflow_dispatch` with force=true posts immediately (used for the
  first verification run) unless something was posted in the last 30 minutes.

State (state/state.json: last_post, count, variant) is committed back by the
workflow — it dedupes runs and keeps the repo active so GitHub never
auto-disables the schedule after 60 days of inactivity.

Captions: caption.txt holds variants separated by a line with only `---`;
each post rotates to the next variant (count % variants).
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
VIDEO = ROOT / "film" / "the-4-book.mp4"
CAPTIONS = ROOT / "caption.txt"
PUBLISH = ROOT / "pipeline" / "publish.py"

MIN_GAP = 23.5 * 3600          # hours between posts (scheduled cadence)
FORCE_MIN_GAP = 30 * 60        # manual forced runs may not double-post
PLATFORMS = "fb,ig,yt"


def log(msg: str) -> None:
    print(f"[loop] {msg}", flush=True)


def load_state() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"last_post": None, "count": 0, "variant": 0}


def in_window(now: dt.datetime) -> bool:
    """US-evening window in UTC, 'HH:MM-HH:MM' (spans a single night)."""
    spec = os.environ.get("POST_WINDOW_UTC", "00:50-02:40")
    a, _, b = spec.partition("-")
    h1, m1 = (int(x) for x in a.split(":"))
    h2, m2 = (int(x) for x in b.split(":"))
    mins = now.hour * 60 + now.minute
    return h1 * 60 + m1 <= mins < h2 * 60 + m2


def variants() -> list[str]:
    raw = CAPTIONS.read_text(encoding="utf-8")
    parts = [p.strip() for p in raw.split("\n---\n") if p.strip()]
    return parts or ["The $4 Book"]


def post(caption: str) -> bool:
    cmd = [sys.executable, str(PUBLISH),
           "--video", str(VIDEO),
           "--caption", caption,
           "--platforms", PLATFORMS]
    log("publishing: " + " ".join(cmd[1:3] + [f"--platforms {PLATFORMS}"]))
    r = subprocess.run(cmd, cwd=str(ROOT))
    return r.returncode == 0


def main() -> int:
    import os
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

    if VIDEO.stat().st_size < 1_000_000:
        log("film missing or truncated — aborting")
        return 1

    if force:
        if since is not None and since < FORCE_MIN_GAP:
            log(f"forced run, but a post happened {since / 60:.0f} min ago "
                f"- double-post guard, exiting")
            return 0
        log(f"forced run - posting now (last post {since / 3600 if since else None}h ago)")
    else:
        if not in_window(now):
            log(f"outside posting window (US prime) - knock no-op")
            return 0
        if since is not None and since < MIN_GAP:
            log(f"already posted {since / 3600:.1f}h ago (< {MIN_GAP / 3600}h) - no-op")
            return 0
        log("in window and due - posting")

    caps = variants()
    idx = int(st.get("count", 0)) % len(caps)
    caption = caps[idx]
    log(f"caption variant {idx + 1}/{len(caps)}")

    if not post(caption):
        log("publish FAILED - run shows red; state not advanced (next knock retries)")
        return 1

    st.update({
        "last_post": now.isoformat(timespec="seconds"),
        "count": int(st.get("count", 0)) + 1,
        "variant": idx,
    })
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(st, indent=2), encoding="utf-8")
    log(f"OK - post #{st['count']} recorded at {st['last_post']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
