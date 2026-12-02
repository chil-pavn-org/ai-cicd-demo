#!/usr/bin/env python3
"""Assemble a 9:16 Reel from stills (and optional video) with ffmpeg."""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np

FONT = "/usr/share/fonts/truetype/macos/Inter-Bold.ttf"
FPS = 30
W, H = 1080, 1920
GRADE = (
    "eq=contrast=1.06:saturation=1.18:gamma=0.98,"
    "colorbalance=rs=0.02:bs=-0.03,vignette=PI/6"
)


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-3000:])


def still_segment(
    src: Path,
    out: Path,
    dur: float,
    motion: str,
    sky_bias: float = 0.06,
) -> None:
    frames = int(round(dur * FPS))
    denom = max(frames - 1, 1)
    if motion == "pan_lr":
        # Horizontal pan across a wide crop; bias crop toward sky (top).
        vf = (
            f"scale=3840:-2:force_original_aspect_ratio=increase,"
            f"crop={W}:{H}:"
            f"x='(iw-{W})*(1-cos(PI*n/{denom}))/2':"
            f"y='(ih-{H})*{sky_bias}',"
            f"{GRADE},fps={FPS},format=yuv420p"
        )
    elif motion == "pan_rl":
        vf = (
            f"scale=3840:-2:force_original_aspect_ratio=increase,"
            f"crop={W}:{H}:"
            f"x='(iw-{W})*(1+cos(PI*n/{denom}))/2':"
            f"y='(ih-{H})*{sky_bias}',"
            f"{GRADE},fps={FPS},format=yuv420p"
        )
    elif motion == "push_in":
        z = f"1.0+0.12*on/{max(frames - 1, 1)}"
        vf = (
            f"scale=2160:3840:force_original_aspect_ratio=increase,"
            f"crop=2160:3840:(in_w-2160)/2:(in_h-3840)/2,"
            f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames + 1}:s={W}x{H}:fps={FPS},"
            f"{GRADE},fps={FPS},format=yuv420p"
        )
    else:
        raise ValueError(motion)

    run(
        [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(src),
            "-vf",
            vf,
            "-frames:v",
            str(frames),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "17",
            "-preset",
            "veryfast",
            "-an",
            str(out),
        ]
    )


def make_music_wav(path: Path, duration: float = 30.0, bpm: float = 88.0) -> None:
    sr = 48_000
    n = int(duration * sr)
    beat = 60.0 / bpm
    rng = np.random.default_rng(11)
    audio = np.zeros(n, dtype=np.float64)
    kick_env = np.zeros(n)

    def place(sig: np.ndarray, start: int, gain: float) -> None:
        a = start
        b = min(n, a + len(sig))
        if b > a:
            audio[a:b] += sig[: b - a] * gain

    for i in range(int(duration / beat) + 2):
        start = int(round(i * beat * sr))
        if start >= n:
            break
        if i % 4 in (0, 2):
            L = int(0.18 * sr)
            tt = np.arange(L) / sr
            body = np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 9)
            place(body, start, 0.55)
            kick_env[start : start + L] += np.exp(-tt * 8)

    chords = [
        [220.0, 261.63, 329.63],
        [196.0, 246.94, 293.66],
        [174.61, 220.0, 261.63],
        [196.0, 246.94, 329.63],
    ]
    bar = beat * 4
    pad = np.zeros(n)
    for bi in range(int(math.ceil(duration / bar)) + 1):
        chord = chords[bi % 4]
        a = int(round(bi * bar * sr))
        b = min(n, int(round((bi + 1) * bar * sr)))
        if a >= n:
            break
        tt = np.arange(b - a) / sr
        tone = sum(np.sin(2 * np.pi * f0 * tt) for f0 in chord)
        env = np.linspace(0, 1, min(int(0.2 * sr), len(tt)), endpoint=True)
        e = np.ones_like(tt)
        e[: len(env)] = env
        e[-len(env) :] *= np.linspace(1, 0, len(env))
        pad[a:b] += tone * e * 0.07

    duck = np.clip(1 - kick_env * 0.4, 0.55, 1)
    audio += pad * duck
    audio *= 0.85 / max(np.max(np.abs(audio)), 1e-6)
    fi, fo = int(0.4 * sr), int(0.8 * sr)
    audio[:fi] *= np.linspace(0, 1, fi)
    audio[-fo:] *= np.linspace(1, 0, fo)

    stereo = np.stack([audio, np.roll(audio, int(0.01 * sr)) * 0.95], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def mux_final(
    video: Path,
    wav: Path,
    captions: list[tuple[float, float, str]],
    out: Path,
    txt_dir: Path,
) -> None:
    txt_dir.mkdir(parents=True, exist_ok=True)
    filters = []
    for i, (a, b, text) in enumerate(captions):
        tf = txt_dir / f"{i}.txt"
        tf.write_text(text)
        filters.append(
            f"drawtext=fontfile='{FONT}':textfile='{tf}':fontsize=76:fontcolor=white:"
            f"line_spacing=10:box=1:boxcolor=black@0.42:boxborderw=22:"
            f"x=(w-text_w)/2:y=h*0.56:enable='between(t,{a:.3f},{b - 0.02:.3f})'"
        )
    filters.append("drawbox=x=0:y=0:w='iw*min(t/30,1)':h=6:color=white@0.85:t=fill")
    draw = txt_dir.parent / "draw.txt"
    draw.write_text(",".join(filters))
    run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video),
            "-i",
            str(wav),
            "-filter_script:v",
            str(draw),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-profile:v",
            "high",
            "-crf",
            "18",
            "-preset",
            "medium",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-t",
            "30",
            str(out),
        ]
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", type=Path, required=True, help="JSON: clips[], captions[]")
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=Path("/tmp/reel-build"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workspace-copy", type=Path, default=None)
    args = ap.parse_args()

    cfg = json.loads(args.config.read_text())
    clips = cfg["clips"]
    captions = [tuple(x) for x in cfg["captions"]]
    seg_dir = args.work / "seg"
    seg_dir.mkdir(parents=True, exist_ok=True)

    total = sum(c["dur"] for c in clips)
    if abs(total - 30.0) > 0.05:
        raise SystemExit(f"Clip durations must sum to 30s (got {total})")

    for i, c in enumerate(clips):
        src = args.src / c["file"]
        out = seg_dir / f"{i:02d}.mp4"
        still_segment(src, out, c["dur"], c.get("motion", "pan_lr"), c.get("sky_bias", 0.06))
        print("segment", i, c["file"], c["dur"])

    list_path = seg_dir / "list.txt"
    list_path.write_text("\n".join(f"file '{i:02d}.mp4'" for i in range(len(clips))))
    video = seg_dir / "video.mp4"
    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_path),
            "-c",
            "copy",
            str(video),
        ]
    )

    wav = seg_dir / "music.wav"
    make_music_wav(wav)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    mux_final(video, wav, captions, args.out, seg_dir / "txt")

    if args.workspace_copy:
        args.workspace_copy.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["cp", "-f", str(args.out), str(args.workspace_copy)], check=True)

    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())