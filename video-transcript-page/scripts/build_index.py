#!/usr/bin/env python3
"""Write DIR/index.html listing every transcript page in DIR's subfolders.

    python3 build_index.py DIR --title "Datasette Advent 2026: video transcripts" [--intro "HTML ..."]

Each subfolder with an index.html built by build_page.py becomes one entry:
its <h1> is the link text and the YouTube thumbnail comes from the video id in
the page. Folders sort naturally (day2 before day10), and a folder named like
day10 or part-3 is labelled "Day 10" / "Part 3". The index is regenerated from
scratch every time, so there is nothing to edit by hand.
"""
import argparse, html, pathlib, re

CSS = (pathlib.Path(__file__).resolve().parent.parent / "assets" / "page.css").read_text()


def natural(path):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", path.name)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--title", required=True)
    ap.add_argument("--intro", default="")
    a = ap.parse_args()
    root = pathlib.Path(a.dir)
    items = []
    for sub in sorted((d for d in root.iterdir() if (d / "index.html").is_file()), key=natural):
        page = (sub / "index.html").read_text()
        h1 = re.search(r"<h1>(.*?)</h1>", page, re.S)
        vid = re.search(r"youtube\.com/watch\?v=([\w-]{11})", page)
        if not h1:
            continue
        m = re.fullmatch(r"([a-z]+)[-_ ]?(\d+)", sub.name, re.I)
        label = f'<span class="label">{m.group(1).capitalize()} {int(m.group(2))}</span>' if m else ""
        img = (f'<img src="https://i.ytimg.com/vi/{vid.group(1)}/mqdefault.jpg" alt="" width="320" height="180">'
               if vid else "")
        items.append(f'<li>{img}<div>{label}<a href="{sub.name}/">{h1.group(1).strip()}</a></div></li>')
    intro = f'<p class="meta">{a.intro}</p>\n' if a.intro else ""
    (root / "index.html").write_text(
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{html.escape(a.title)}</title>\n<style>\n{CSS}</style>\n</head>\n<body>\n<main>\n"
        f"<h1>{html.escape(a.title)}</h1>\n{intro}<ol class=\"videos\">\n" + "\n".join(items)
        + "\n</ol>\n</main>\n</body>\n</html>\n")
    print(f"{root / 'index.html'}: {len(items)} pages")


if __name__ == "__main__":
    main()
