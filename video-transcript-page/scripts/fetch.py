#!/usr/bin/env python3
"""Download a YouTube video's captions and video file into a work directory.

    python3 fetch.py VIDEO_URL_OR_ID WORKDIR [--no-video]

Writes WORKDIR/subs/subs.<lang>.json3 and WORKDIR/video/video.mp4, then
prints the title, duration and which caption track was fetched.
"""
import argparse, json, pathlib, re, subprocess, sys, time, urllib.parse, urllib.request


def video_id(value):
    m = re.search(r"(?:v=|youtu\.be/|/shorts/|/embed/)([\w-]{11})", value)
    if m:
        return m.group(1)
    if re.fullmatch(r"[\w-]{11}", value):
        return value
    sys.exit(f"Cannot find a video id in {value!r}")


def run(args):
    return subprocess.run(args, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("workdir")
    ap.add_argument("--no-video", action="store_true")
    a = ap.parse_args()
    vid = video_id(a.video)
    url = f"https://www.youtube.com/watch?v={vid}"
    work = pathlib.Path(a.workdir)
    (work / "subs").mkdir(parents=True, exist_ok=True)
    (work / "video").mkdir(parents=True, exist_ok=True)

    try:
        q = urllib.parse.urlencode({"url": url, "format": "json"})
        info = json.load(urllib.request.urlopen(f"https://www.youtube.com/oembed?{q}", timeout=20))
        print("title:", info["title"])
        print("channel:", info["author_name"])
    except Exception as ex:  # the title is a convenience, not a requirement
        print("title: (lookup failed:", ex, ")")
    print("video_id:", vid)

    # One language per request: asking for several at once has silently
    # produced nothing, and 'en' has returned HTTP 429 when 'en-orig' worked.
    got = None
    for lang in ("en-orig", "en"):
        for attempt in range(3):
            run(["uvx", "yt-dlp", "--skip-download", "--write-subs", "--write-auto-subs",
                 "--sub-langs", lang, "--sub-format", "json3",
                 "-o", str(work / "subs" / "subs"), url])
            found = list((work / "subs").glob(f"subs.{lang}.json3"))
            if found:
                got = found[0]
                break
            time.sleep(5 * (attempt + 1))
        if got:
            break
    print("captions:", got if got else "NONE FOUND (check `uvx yt-dlp --list-subs`)")

    if not a.no_video:
        out = work / "video" / "video.mp4"
        if not out.exists():
            r = run(["uvx", "yt-dlp", "-f", "bv*[height<=1080]+ba/b", "--merge-output-format", "mp4",
                     "--no-progress", "-o", str(work / "video" / "video.%(ext)s"), url])
            if not out.exists():
                sys.exit("Video download failed:\n" + r.stderr[-2000:])
        d = run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height",
                 "-of", "default=nw=1", str(out)]).stdout
        dur = float(re.search(r"duration=([\d.]+)", d).group(1))
        w, h = re.search(r"width=(\d+)", d).group(1), re.search(r"height=(\d+)", d).group(1)
        print(f"video: {out} ({w}x{h}, {int(dur // 60)}:{dur % 60:04.1f}, {dur:.1f}s)")


if __name__ == "__main__":
    main()
