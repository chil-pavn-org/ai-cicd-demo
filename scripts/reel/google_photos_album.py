#!/usr/bin/env python3
"""Download all photos/videos from a public Google Photos share album."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

CHROME = "/usr/local/bin/google-chrome"
UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def collect_items(share_url: str, scrolls: int = 15) -> list[dict]:
    items: dict[str, str] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=CHROME,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        page = browser.new_page(viewport={"width": 1400, "height": 1200}, user_agent=UA)
        page.goto(share_url, wait_until="networkidle", timeout=90_000)
        page.wait_for_timeout(2000)
        for _ in range(scrolls):
            found = page.evaluate(
                """() => {
                  const out = [];
                  document.querySelectorAll('[aria-label]').forEach(el => {
                    const aria = el.getAttribute('aria-label') || '';
                    if (!/^(Video|Photo) -/.test(aria)) return;
                    let src = '';
                    el.querySelectorAll('[style]').forEach(s => {
                      const st = s.getAttribute('style') || '';
                      const m = st.match(/url\\((?:&quot;|\"|')?(https:\\/\\/lh3\\.googleusercontent\\.com[^)\"']+)/);
                      if (m) src = m[1].replace(/&quot;$/,'');
                    });
                    if (src) out.push({aria, src});
                  });
                  return out;
                }"""
            )
            for it in found:
                base = it["src"].split("=")[0]
                items[base] = it["aria"]
            page.mouse.wheel(0, 1500)
            page.wait_for_timeout(600)
        browser.close()
    return [{"base": k, "aria": v} for k, v in items.items()]


def download_item(base: str, aria: str, dest: Path) -> None:
    is_video = aria.startswith("Video")
    url = base + ("=dv" if is_video else "=w2400")
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "curl",
        "-fsSL",
        "-L",
        "--retry",
        "2",
        "-A",
        UA,
        "-o",
        str(dest),
        url,
    ]
    subprocess.run(cmd, check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", required=True, help="photos.app.goo.gl or photos.google.com/share/… link")
    ap.add_argument("--out", type=Path, required=True, help="Output directory for numbered files")
    ap.add_argument("--manifest", type=Path, default=None, help="Write items.json here")
    ap.add_argument("--scrolls", type=int, default=15)
    args = ap.parse_args()

    manifest_path = args.manifest or (args.out / "items.json")
    items = collect_items(args.url, scrolls=args.scrolls)
    if not items:
        print("No media found; check link permissions.", file=sys.stderr)
        return 1

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(items, indent=2))

    for i, it in enumerate(items):
        is_video = it["aria"].startswith("Video")
        ext = "mp4" if is_video else "jpg"
        dest = args.out / f"{i:02d}.{ext}"
        print(f"[{i:02d}] {it['aria'][:60]}")
        download_item(it["base"], it["aria"], dest)

    print(f"Downloaded {len(items)} item(s) → {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())