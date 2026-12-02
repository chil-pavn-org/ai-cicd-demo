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
| Duration | **15 s** for mood/vibe (higher completion); **20–30 s** for story arcs |
| Cuts | **1.1–2.0 s** for gripping travel; avoid 2.5 s+ on every still |
| Hook | Strongest frame in **&lt;1.5 s** + payoff text by **~3 s** (Meta measures 3s view rate) |
| Captions | Fewer lines on fast cuts; big hook type; end with follow/save CTA |
| Audio | **Export a silent MP4** and add **trending audio inside Instagram** (algorithm boost) |

### Trending / high-use travel audio (pick in Reels → Audio)

Use the **SILENT** export, then search these in IG (counts are public Reels usage, late 2025–2026 charts):

| Track | Artist | Vibe | Fit for sky / “getting lost” |
|-------|--------|------|------------------------------|
| **Outro** | M83 | Epic cinematic | Horizon pans, sunset openers |
| **Walking On a Dream** | Empire of the Sun | Upbeat, iconic | Fast landscape montages |
| **The Night We Met** | Lord Huron | Nostalgic, emotional | Mist, mountains, reflective |
| **Sweet Heat Lightning** | Gregory Alan Isakov | Warm, earthy | Golden hour + hills |
| **Experience** | Ludovico Einaudi | Slow piano swell | **Only** if you want slow/cinematic (avoid if it feels sleepy) |
| **Wait a Minute!** | WILLOW | Punchy, viral | Short 15s cut-heavy edits |
| **Dracula** / **The Less I Know the Better** | Tame Impala | Cool, groove | Urban/sunset contrast shots |
| **In This Shirt** | The Irrepressibles | Emotional build | “Where do you disappear” narrative |
| **November Rain** | Guns N' Roses | Big cinematic | Dramatic cloud / peak reveals |

**Posting workflow:** Create reel → Upload **`…-SILENT.mp4`** → Audio → search track → align first beat to first cut (trim in editor).

### What performs (short-form research, 2025–2026)

- **Completion rate** matters more than length; 15 s often beats 30 s for pure vibe reels.
- **Visual change every ~2–4 s** on Reels (faster reads as TikTok-native; slower feels monotone).
- **Rewatches:** open on the best frame (sunset / peak), end with a question CTA.
- **Saves:** “list” energy — locations, mood, or “save for your trip” line on the last frame.

## Scripts in this repo

| File | Purpose |
|------|---------|
| `scripts/reel/google_photos_album.py` | Scrape + download shared album |
| `scripts/reel/build_reel.py` | Segment render, concat, music, captions |

## Example creative brief (team)

**Theme:** “Where do you keep getting lost?” — scenic **sky** and horizon shots with **horizontal pans** across stills; poetic captions; dreamy grade; 30 s.

## Environment dependencies

Provided by the cloud image: `ffmpeg`, `google-chrome`, Playwright (Python). If Playwright browsers are missing, use `executable_path="/usr/local/bin/google-chrome"` on `chromium.launch`.