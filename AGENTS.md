# ai-cicd-demo — Cloud agent notes

## Video / Reel editing

This repository hosts scripts and docs for **vertical short-form video** work on the shared **Master-Env** cloud agent.

When a user asks for Reels, travel montages, or ffmpeg edits:

1. Read **`docs/cloud-agent-video-editing.md`**.
2. Follow skill **`video-reel-edit`** (`~/.cursor/skills-cursor/video-reel-edit/SKILL.md`).
3. Put user-downloadable MP4s in **`exports/`** (Files tab → right-click Download). Do not commit large binaries unless asked.

### Scripts

| Path | Role |
|------|------|
| `scripts/reel/google_photos_album.py` | Download a public Google Photos share album |
| `scripts/reel/build_reel.py` | Build 30s 1080×1920 Reel from a JSON config |

### Outputs

- Preview: `/opt/cursor/artifacts/<name>.mp4`
- Download: `exports/<name>.mp4` in this repo workspace