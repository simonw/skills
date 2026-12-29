#!/usr/bin/env python3
"""Make contact sheets from a video so the whole thing can be seen in a few images.

    python3 contact_sheets.py VIDEO OUTDIR [--step 5] [--cols 3] [--rows 5]

One frame every --step seconds, tiled left to right, top to bottom, and
separated by red lines. The frames carry no labels (many ffmpeg builds have
no drawtext filter), so this prints the time range of every sheet: the frame
at row r, column c (both from 0) of a sheet is at start + (r*cols + c)*step.
"""
import argparse, pathlib, subprocess


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("outdir")
    ap.add_argument("--step", type=int, default=5)
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--rows", type=int, default=5)
    a = ap.parse_args()
    out = pathlib.Path(a.outdir)
    small = out / "small"
    small.mkdir(parents=True, exist_ok=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "csv=p=0", a.video], capture_output=True, text=True).stdout)
    times = list(range(0, int(dur), a.step))
    for i, t in enumerate(times):
        # -ss before -i seeks by keyframe, which is fast and close enough here
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", a.video, "-frames:v", "1",
                        "-vf", "scale=640:-1", str(small / f"f{i:04d}.jpg")], check=True)
    for old in out.glob("sheet*.jpg"):
        old.unlink()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-pattern_type", "glob", "-i", str(small / "f*.jpg"),
                    "-vf", f"tile={a.cols}x{a.rows}:padding=6:color=red", str(out / "sheet%d.jpg")], check=True)
    per = a.cols * a.rows
    fmt = lambda s: f"{s // 60}:{s % 60:02d}"
    for n, start in enumerate(range(0, len(times), per), 1):
        chunk = times[start:start + per]
        print(f"{out / f'sheet{n}.jpg'}: {fmt(chunk[0])} to {fmt(chunk[-1])} "
              f"({chunk[0]}s to {chunk[-1]}s), every {a.step}s, {a.cols} per row")


if __name__ == "__main__":
    main()
