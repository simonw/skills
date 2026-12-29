#!/usr/bin/env python3
"""Build a transcript page (index.html + frames/) from a spec file.

    python3 build_page.py SPEC OUTDIR --video VIDEO.mp4

The spec is a header, a line of ===, then blocks separated by blank lines:

    title: The Datasette JSON API
    video: bCYrY5N1Rzo
    meta: Transcript of <a href="{video_url}">a five minute video</a>, day 8 of ...
    ===
    A paragraph. Inline HTML such as <code>.json</code> and <a href="...">links</a> is kept as written.

    @1:15 <code>--record</code> writes a migration instead of creating the table
    alt: The create-table command run with --record on the end. The output says ...

    Another paragraph.

- A block starting with @TIME is a frame: TIME is seconds or m:ss, the rest of
  the line is the caption (HTML allowed), and the next line must be "alt: ...".
  The alt text is plain text and is escaped here.
- A block starting with a block-level tag (<h2>, <pre>, <ul>, <table>...) is passed
  through as raw HTML. A paragraph may start with an inline tag such as <a> or <code>.
- Any other block becomes a <p>.
- meta is optional; {video_url} in it is replaced with the YouTube URL.

Frames are extracted from --video at 1600px wide. Without --video the frames
must already be in OUTDIR/frames. The page is self-contained apart from frames/.
"""
import argparse, html, pathlib, re, subprocess, sys

CSS = (pathlib.Path(__file__).resolve().parent.parent / "assets" / "page.css").read_text()
FRAME_WIDTH = 1600


def seconds(value):
    parts = [int(p) for p in value.split(":")]
    total = 0
    for part in parts:
        total = total * 60 + part
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("outdir")
    ap.add_argument("--video")
    a = ap.parse_args()
    text = pathlib.Path(a.spec).read_text()
    if "\n===" not in text:
        sys.exit("Spec needs a header, then a line of ===, then the body")
    header_text, body_text = re.split(r"\n===+[ \t]*\n", text, maxsplit=1)
    header = {}
    for line in header_text.strip().splitlines():
        key, _, value = line.partition(":")
        header[key.strip().lower()] = value.strip()
    for key in ("title", "video"):
        if not header.get(key):
            sys.exit(f"Spec header is missing {key}:")
    vid = header["video"]
    video_url = f"https://www.youtube.com/watch?v={vid}"

    out = pathlib.Path(a.outdir)
    frames_dir = out / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    width, height = FRAME_WIDTH, 900
    if a.video:
        probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=width,height", "-of", "csv=p=0", a.video],
                               capture_output=True, text=True).stdout.strip().split(",")
        height = round(FRAME_WIDTH * int(probe[1]) / int(probe[0]) / 2) * 2

    parts = [f"<h1>{header['title']}</h1>"]
    if header.get("meta"):
        parts.append(f'<p class="meta">{header["meta"].replace("{video_url}", video_url)}</p>')
    used, paragraphs, problems = [], 0, []
    for block in re.split(r"\n\s*\n", body_text.strip()):
        block = block.strip()
        if not block:
            continue
        if block.startswith("@"):
            lines = block.splitlines()
            m = re.match(r"@([\d:]+)\s*(.*)", lines[0])
            if not m or len(lines) < 2 or not lines[1].startswith("alt:"):
                problems.append(f"Frame block needs '@TIME caption' then 'alt: ...': {lines[0][:60]}")
                continue
            t = seconds(m.group(1))
            caption = m.group(2).strip()
            alt = " ".join([lines[1][4:].strip()] + [l.strip() for l in lines[2:]])
            if not alt:
                problems.append(f"Frame at {m.group(1)} has empty alt text")
            name = f"frame-{t:03d}.jpg"
            if a.video:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", a.video, "-frames:v", "1",
                                "-vf", f"scale={FRAME_WIDTH}:-2", "-q:v", "3", str(frames_dir / name)], check=True)
            if not (frames_dir / name).exists():
                problems.append(f"Missing {frames_dir / name}")
            if t in used:
                problems.append(f"Frame at {t}s is used more than once")
            used.append(t)
            parts.append(
                f'<figure>\n<img src="frames/{name}" width="{width}" height="{height}" alt="{html.escape(alt)}">\n'
                f'<figcaption><a href="{video_url}&amp;t={t}s">{t // 60}:{t % 60:02d}</a> {caption}</figcaption>\n</figure>')
        elif re.match(r"<(h[1-6]|pre|ul|ol|table|blockquote|div|details|hr|p)\b", block):
            parts.append(block)
        else:
            paragraphs += 1
            parts.append("<p>" + " ".join(l.strip() for l in block.splitlines()) + "</p>")

    if used != sorted(used):
        problems.append("Frames are not in time order")
    for stale in frames_dir.glob("frame-*.jpg"):
        if int(stale.stem.split("-")[1]) not in used:
            stale.unlink()  # a frame dropped from the spec should not linger in the output

    title_text = html.escape(re.sub(r"<[^>]+>", "", header["title"]))
    page = ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{title_text}</title>\n<style>\n{CSS}</style>\n</head>\n<body>\n<main>\n"
            + "\n\n".join(parts) + "\n</main>\n</body>\n</html>\n")
    (out / "index.html").write_text(page)
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"{out / 'index.html'}: {paragraphs} paragraphs, {len(used)} frames, {size / 1e6:.1f} MB")
    if problems:
        print("PROBLEMS:")
        for problem in problems:
            print(" -", problem)
        sys.exit(1)


if __name__ == "__main__":
    main()
