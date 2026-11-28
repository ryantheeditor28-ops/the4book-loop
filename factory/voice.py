#!/usr/bin/env python3
"""Free TTS with word-level timestamps (edge-tts), one segment per clause.

Ported from the proven pixel-factory tts.py: each clause is synthesized
separately so the beat grid can be derived from the actual audio, and the
caption cues land word-anchored.  Retries ride out the free endpoint's
occasional refusals on datacenter IPs.
"""
from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

import edge_tts

import llm
from llm import dump_json


def _mp3_duration(path: Path) -> float:
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True, text=True, check=True).stdout.strip()
        return float(out)
    except Exception:
        return 0.0


async def _synth_segment(text: str, voice: str, rate: str, mp3: Path, words_path: Path,
                         pitch: str = "-2Hz") -> None:
    words: list[dict] = []
    # boundary="WordBoundary" is REQUIRED: edge-tts 7.x defaults to
    # SentenceBoundary, which yields no per-word events at all.
    last_err: Exception | None = None
    for attempt in range(4):
        try:
            words = []
            comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch,
                                        boundary="WordBoundary")
            with open(mp3, "wb") as f:
                async for chunk in comm.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        txt = (chunk.get("text") or "").strip()
                        if txt:
                            words.append({
                                "t0": round(chunk["offset"] / 1e7, 3),
                                "t1": round((chunk["offset"] + chunk["duration"]) / 1e7, 3),
                                "text": txt,
                            })
            if mp3.exists() and mp3.stat().st_size > 1000:
                break
            raise RuntimeError(f"empty audio from edge-tts (attempt {attempt + 1})")
        except Exception as e:  # noqa: BLE001 - retry any transport-level failure
            last_err = e
            mp3.unlink(missing_ok=True)
            await asyncio.sleep(2.0 * (attempt + 1))
    else:
        raise RuntimeError(f"TTS failed after 4 attempts: {last_err}")
    if not words:  # paranoid fallback: one phrase covering the real duration
        dur = _mp3_duration(mp3) or 2.0
        words = [{"t0": 0.0, "t1": round(dur, 3), "text": text[:48]}]
    dump_json(words_path, words)


def synth_clauses(clauses: list[str], voice: str, rate: str, voice_dir) -> list[dict]:
    """Returns per-clause [{mp3, dur, words}] in clause order."""
    voice_dir = Path(voice_dir)
    voice_dir.mkdir(parents=True, exist_ok=True)
    segs = []

    async def run():
        jobs = []
        for i, text in enumerate(clauses, start=1):
            mp3 = voice_dir / f"clause-{i:02d}.mp3"
            words_path = voice_dir / f"clause-{i:02d}.words.json"
            jobs.append(_synth_segment(text, voice, rate, mp3, words_path))
            segs.append({"mp3": mp3, "words_path": words_path, "text": text})
        await asyncio.gather(*jobs)

    asyncio.run(run())
    for s in segs:
        assert s["mp3"].exists() and s["mp3"].stat().st_size > 1000, f"TTS failed for {s['mp3']}"
        s["dur"] = _mp3_duration(s["mp3"])
        s["words"] = llm.load_json(s["words_path"])
        # speech anchors: the files carry leading/trailing silence; pacing is
        # anchored to where words actually start and end, never file length
        s["speech_start"] = s["words"][0]["t0"]
        s["speech_end"] = s["words"][-1]["t1"]
    print(f"[voice] {len(segs)} clauses synthesized with {voice} ({rate})", flush=True)
    return segs
