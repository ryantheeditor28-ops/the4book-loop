# the4book-loop — daily story factory for PaxiulClips

Every day, fully in GitHub Actions, one **original** stickman film is produced
and posted to **Facebook + Instagram + YouTube (@paxiulclips)**:

```
story premise (LLM, validated; hand-written bank as fallback)
  -> narration: the approved 62-clause skeleton with the story's slots
  -> voice: edge-tts per sentence, word-level timestamps
  -> art: the approved 28-scene composition system, drawn per story
     (cover colour + hand-lettered title, Paxiul venue branding, palette)
  -> plan: 62 anchor-aimed beats re-timed to the real voice-over
  -> render: zoompan beats -> concat -> @paxiulclips watermark + cards
     + captions -> mix (VO + room tone + music bed)
  -> quality gate (stills + every frame; CRITICAL/MAJOR = the day retries
     with the next story)
  -> publish via pipeline/publish.py
```

## Schedule

- The `daily` workflow knocks every 30 min (`19,49 * * * *`); `loop.py`
  produces only when it is inside the US-prime window (`POST_WINDOW_UTC`,
  default `00:50-02:40` = ~8:00–9:40 PM Eastern) **and** ≥ 23.5 h since the
  last post. Skipped cron slots shift a day's post to the next window; they
  can never double-post.
- `state/state.json` is committed back every run: post count, used story ids
  (no repeats until the bank cycles), and repo activity so GitHub never
  auto-disables the schedule.

## Ownership marks on every film

1. `@paxiulclips` watermark burned on every frame (small, white, 50%,
   just below the middle — under cards and captions).
2. In-world branding: when the story leaves a venue/thing unnamed, its sign
   reads **PAXIUL BOOKS / PAXIUL CAFE / …**; when the story names it, the
   story's name is used instead (never "Paxiul").

## Operating it

| Action | How |
|---|---|
| Produce + post now | Actions → daily → Run workflow → `force: true` |
| Change post window | Repo **Variables** → `POST_WINDOW_UTC` (UTC `HH:MM-HH:MM`) |
| Pause | Actions → daily → ⋯ → Disable workflow |
| Add guaranteed stories | Append to `factory/story.py` `BANK` (fields validated) |
| Swap credentials | Repo secrets (same 1:1 names as pixel-factory) |

`film/the-4-book.mp4` is the approved flagship master (watermarked, branded).
Films produced by the factory are attached to daily releases (`film-YYYYMMDD`).
