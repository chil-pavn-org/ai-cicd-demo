# Cloud agent: Reel / short-form video editing

This runbook is for **Master-Env** cloud agents that edit vertical social video with **ffmpeg**, mainly from **Google Photos** share links.

**Skill (auto-loaded in cloud sessions):** `~/.cursor/skills-cursor/video-reel-edit/SKILL.md`

## Quick start

```bash
# 1) Fetch album
python3 scripts/reel/google_photos_album.py \
  --url 'https://photos.app.goo.gl/XXXX' \
  --out /tmp/reel-job/src

# 2) Build (edit CLIPS JSON inside script or pass a small config — see build_reel.py --help)
python3 scripts/reel/build_reel.py \
  --src /tmp/reel-job/src \
  --out /opt/cursor/artifacts/my-reel.mp4 \
  --workspace-copy exports/my-reel.mp4
```

## Delivering the MP4 to the user

The chat **Artifacts** panel previews video but often has **no Download** control. Always:

1. Write the final file to `/opt/cursor/artifacts/<name>.mp4` (preview in chat).
2. Copy the same file to **`exports/<name>.mp4`** in this repo (or another workspace repo).
3. Tell the user: open the agent → **Files** tab → right-click → **Download**.

Do **not** commit large `.mp4` files unless the user explicitly wants them in git.

## Google Photos

- Album must be **shared with link** (viewer access).
- Scraping uses Playwright + system Chrome (`--no-sandbox`).
- Downloads use `lh3.googleusercontent.com` URLs with `=w2400` (photo) or `=dv` (video).

## Reel conventions (Instagram)

| Element | Default |
|---------|---------|
| Size | 1080×1920, 30 fps |
| Duration | 30 s |
| Hook | Text + strongest visual in first 1–3 s |
| Captions | Burned-in; short lines; readable with sound off |
| Posting tip | Swap in-platform **trending audio** before publish |

## Scripts in this repo

| File | Purpose |
|------|---------|
| `scripts/reel/google_photos_album.py` | Scrape + download shared album |
| `scripts/reel/build_reel.py` | Segment render, concat, music, captions |

## Example creative brief (team)

**Theme:** “Where do you keep getting lost?” — scenic **sky** and horizon shots with **horizontal pans** across stills; poetic captions; dreamy grade; 30 s.

## Environment dependencies

Provided by the cloud image: `ffmpeg`, `google-chrome`, Playwright (Python). If Playwright browsers are missing, use `executable_path="/usr/local/bin/google-chrome"` on `chromium.launch`.