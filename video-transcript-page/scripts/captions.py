#!/usr/bin/env python3
"""Print captions as timestamped lines, from a YouTube .json3 file or an .srt.

    python3 captions.py FILE [--seconds 10]

.json3: words are grouped into lines of roughly --seconds each.
.srt:   one line per cue, plus the end time of the last cue (compare it with
        the video's duration to tell which take a caption file belongs to).
"""
import argparse, json, re


def stamp(seconds):
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--seconds", type=float, default=10)
    a = ap.parse_args()
    if a.file.endswith(".json3"):
        words = []
        for e in json.load(open(a.file))["events"]:
            for s in e.get("segs", []):
                if s["utf8"].strip():
                    words.append((e["tStartMs"] + s.get("tOffsetMs", 0), s["utf8"].strip()))
        line, start = [], None
        for t, w in words:
            if start is None:
                start = t
            line.append(w)
            if t - start > a.seconds * 1000:
                print(f"[{stamp(start / 1000)}] " + " ".join(line))
                line, start = [], None
        if line:
            print(f"[{stamp(start / 1000)}] " + " ".join(line))
        return
    blocks = re.split(r"\n\s*\n", open(a.file, encoding="utf-8-sig").read().strip())
    end = None
    for b in blocks:
        lines = b.strip().split("\n")
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+) --> (\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        h, mi, s, _, h2, m2, s2, ms2 = map(int, m.groups())
        end = h2 * 3600 + m2 * 60 + s2 + ms2 / 1000
        print(f"[{stamp(h * 3600 + mi * 60 + s)}] " + " ".join(lines[2:]))
    print(f"-- {len(blocks)} cues, last cue ends at {stamp(end)} ({end:.1f}s)")


if __name__ == "__main__":
    main()
