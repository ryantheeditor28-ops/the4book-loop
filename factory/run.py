#!/usr/bin/env python3
"""One daily production cycle: story -> voice -> art -> plan -> render -> QC -> post.

Never runs on a local PC by design; the GitHub Actions workflow is the only
caller.  Pipeline:

  1. pick the story of the day (validated LLM premise, bank fallback)
  2. narration = the approved 62-clause skeleton with the story's slots
  3. edge-tts per sentence (word-level timestamps)
  4. draw the 28 approved scene compositions with the story's surfaces
     (cover colour + hand-lettered title, Paxiul venue branding, palette)
  5. build the 62-beat plan re-timed to the real VO; validate every gate
  6. render: zoompan beats -> concat -> watermark + cards + captions -> mix
  7. quality gate: stills + video detectors (CRITICAL/MAJOR = fail; the run
     retries with the next story, max 2 attempts)
  8. publish to Facebook + Instagram + YouTube via pipeline/publish.py
  9. state + story log committed back by the workflow

Usage:  python factory/run.py            # full cycle (workflow)
        python factory/run.py --smoke    # stills + plan + 6-beat preview only
"""
from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
import sys

FDIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(FDIR)
sys.path.insert(0, FDIR)

import design as D
import art_kit
import llm
import scenes
import narration
import voice
import plan
import captions
import qc
import story
import render

BUILD = os.path.join(ROOT, "build")
STILLS = os.path.join(BUILD, "stills")
STATE = os.path.join(ROOT, "state")

VOICE = "en-US-AndrewNeural"
RATE = "+8%"
ATTEMPTS = 2
SCENE_IDS = sorted(n for n in scenes.__dict__ if re.fullmatch(r"s\d{2}", n))


def load_state():
    try:
        return llm.load_json(os.path.join(STATE, "state.json"))
    except Exception:
        return {"used_stories": [], "count": 0}


def save_state(st):
    os.makedirs(STATE, exist_ok=True)
    llm.dump_json(os.path.join(STATE, "state.json"), st)


def cycle(attempt: int, state: dict) -> dict:
    spec, source = story.next_story(state.get("used_stories", []), attempt)
    print(f"[run] story: {spec['title']}  ({source})", flush=True)
    D.apply_palette(spec["palette"])
    scenes.set_spec(spec)

    clauses = narration.clauses(spec)
    groups = plan.sentence_groups(clauses)
    vdir = os.path.join(BUILD, "voice")
    segs = voice.synth_clauses([g[0] for g in groups], VOICE, RATE, vdir)

    art_kit.STILLS_DIR = STILLS
    art_kit.ANCHORS_PATH = os.path.join(BUILD, "anchors.json")
    if os.path.exists(art_kit.ANCHORS_PATH):
        os.remove(art_kit.ANCHORS_PATH)
    for name in SCENE_IDS:
        getattr(scenes, name)()
    anchors = llm.load_json(art_kit.ANCHORS_PATH)

    plan.build(spec, clauses, segs, anchors)
    plan.validate()
    if plan.DUR < 90:
        raise RuntimeError(f"plan duration {plan.DUR:.1f}s is implausible — "
                           f"ffprobe/ffmpeg likely missing (voice durations collapsed)")
    print(f"[run] plan OK: {len(plan.CUTS)} beats, {plan.DUR:.2f}s", flush=True)

    cue_list = captions.build_cues(clauses, plan.SPANS, spec)
    manifest = [(s["mp3"], t0) for s, t0 in zip(segs, plan.SENT_T0)]

    if "--smoke" in sys.argv:
        beats = list(range(6))
        for i in beats:
            render.render_beat(i, plan.CUTS[i])
        dst, _ = render.assemble(beats, manifest, cue_list, dst_name="preview.mp4")
        print(f"[run] SMOKE OK -> {dst}")
        return {"spec": spec, "film": dst, "source": source}

    for i, c in enumerate(plan.CUTS):
        render.render_beat(i, c)
        if i % 10 == 0:
            print(f"[run] beat {i}/{len(plan.CUTS)}", flush=True)
    dst, _ = render.assemble(list(range(len(plan.CUTS))), manifest, cue_list,
                             dst_name="film.mp4")
    print(f"[run] WROTE {dst}", flush=True)

    sys.argv = [sys.argv[0], "all"]
    qc.main()
    majors = [f for f in qc.FLAGS if f["severity"] in ("CRITICAL", "MAJOR")]
    warns = [f for f in qc.FLAGS if f["severity"] == "WARN"]
    print(f"[run] qc: {len(majors)} major, {len(warns)} warn", flush=True)
    if majors:
        raise RuntimeError(f"qc gate failed: {majors[:3]}")
    return {"spec": spec, "film": dst, "source": source}


def main():
    state = load_state()
    os.makedirs(BUILD, exist_ok=True)
    result, ok = None, False
    for attempt in range(ATTEMPTS):
        try:
            result = cycle(attempt, state)
            ok = True
            break
        except Exception as exc:  # noqa: BLE001 - next story, this day still ships
            import traceback
            traceback.print_exc()
            print(f"[run] attempt {attempt + 1} failed: {exc}", flush=True)
    if not ok:
        print("[run] all attempts failed - run shows red, next knock retries")
        return 1
    if "--smoke" in sys.argv:
        print("[run] smoke mode - publish skipped")
        return 0

    spec = result["spec"]
    cmd = [sys.executable, os.path.join(ROOT, "pipeline", "publish.py"),
           "--video", result["film"], "--caption", spec["caption"],
           "--platforms", "fb,ig,yt"]
    r = subprocess.run(cmd)
    if r.returncode != 0:
        print("[run] publish FAILED - film is safe on disk; fix and re-post")
        return 1

    state["used_stories"] = (state.get("used_stories", []) + [spec["id"]])[-60:]
    state["count"] = state.get("count", 0) + 1
    state["last_post"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    state["last_story"] = {k: spec[k] for k in ("id", "title", "city", "price",
                                                "owner_short", "relative", "place")}
    save_state(state)
    print(f"[run] OK - post #{state['count']} ({spec['title']}) recorded", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
