# the4book-loop — daily cloud poster for "The $4 Book"

Posts the approved film (`film/the-4-book.mp4`, 2:36, 1080×1920) to
**Facebook Reels + Instagram Reels + YouTube** once a day from GitHub Actions.
Nothing runs on a local PC — the runner does everything.

## How the schedule works

- The workflow knocks every 30 min (`19,49 * * * *`). Each knock is a no-op
  unless `loop.py` says it is due:
  - inside the US-prime window (`POST_WINDOW_UTC`, default `00:50-02:40`
    = ~8:00–9:40 PM Eastern in winter), and
  - ≥ 23.5 h since the last successful post (30-min guard on forced runs).
- Skipped cron slots can't lose a day: a missed window shifts the post to the
  next window, and the 23.5 h gap prevents double-posting.
- `state/state.json` is committed back after every run — it dedupes and keeps
  repo activity alive so GitHub never auto-disables the schedule (60-day rule).

## Operating it

| Action | How |
|---|---|
| Post now (verify) | Actions → daily-post → Run workflow → `force: true` |
| Change post window | Repo **Variables** → `POST_WINDOW_UTC` = `HH:MM-HH:MM` (UTC) |
| Change the caption | Edit `caption.txt` (variants separated by `---`, rotated daily) |
| Swap the film | Replace `film/the-4-book.mp4`, commit |
| Pause posting | Actions → daily-post → ⋯ → Disable workflow |

Secrets: same 1:1 names as pixel-factory (`FB_PAGE_ID`, `FB_PAGE_ACCESS_TOKEN`,
`IG_ACCESS_TOKEN`, `IG_USER_ID`, `IG_PUBLIC_URL_BASE`, `IG_UPLOAD_ENDPOINT`,
`IG_UPLOAD_ACCESS_KEY`, `IG_UPLOAD_SECRET_KEY`, `IG_UPLOAD_REGION`,
`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`). A platform with
missing secrets is skipped with a note; a real API failure turns the run red
and the next knock retries.

`pipeline/publish.py` is lifted verbatim from the proven pixel-factory poster
(FB 3-phase reel upload, IG container→publish via the public R2 URL, YouTube
resumable upload).
