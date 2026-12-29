---
name: video-transcript-page
description: Turn a YouTube video into a readable HTML page - a lightly edited transcript with well-chosen frames from the video placed where they are talked about, each with alt text and a timestamp link back into the video. Use whenever Simon asks to "do the transcript thing", "make a page" for a video, pull the transcript or subtitles from YouTube and turn them into something readable, build a transcript/companion/annotated page for a screencast, demo, talk or advent video, or add a new video to an existing set of transcript pages - even if he only gives a video ID or says "the latest video".
---

# Video transcript page

Turn a YouTube video into a page somebody can read instead of watching: the speaker's own words, lightly edited into paragraphs, with a handful of frames from the video placed at the point where they are being talked about.

The result is one folder: `index.html` plus `frames/`. It is self-contained static HTML, so it can be opened from disk, served with any static server, or pasted into a blog post.

## Where things go

Keep two folders apart, because the work folder holds a few hundred megabytes that nobody should serve or sync by accident:

- **Work folder** (`<series>/transcripts-work/<slug>/`): `subs/`, `video/`, `sheets/`, `spec.txt`.
- **Published folder** (`<series>/transcripts/<slug>/`): just `index.html` and `frames/`, about 1 MB per video.

For the Datasette Advent series these are `~/Dropbox/Presentations/2026/advent/transcripts-work/dayN/` and `~/Dropbox/Presentations/2026/advent/transcripts/dayN/`. For a one-off video with no home yet, use the scratchpad and tell the user where it is.

Treat the user's own source folders (such as `advent/dayN/`) as read-only.

## Workflow

### 1. Fetch the captions and the video

```bash
python3 ~/.claude/skills/video-transcript-page/scripts/fetch.py VIDEO_URL_OR_ID WORK
```

This prints the title, the video id and the duration, and leaves `WORK/subs/subs.en-orig.json3` and `WORK/video/video.mp4` (1080p at most). It runs `yt-dlp` through `uvx`.

- YouTube's "English (Original)" auto captions (`en-orig`) are the best track when there are no uploaded subtitles. The script asks for one language at a time because asking for several has silently returned nothing, and `en` has hit HTTP 429 when `en-orig` worked.
- Don't add `--remote-components` to `yt-dlp`: it downloads and runs remote code, the permission system blocks it, and downloads work without it (expect some JS-challenge warnings).

### 2. Find the best wording

YouTube's auto captions mishear names, commands and identifiers. Before using them, look for a caption file the speaker has already corrected, because that is the authoritative wording and YouTube's captions are then only useful for timing.

For Simon's videos, look in the folder the video was recorded from (advent videos: `~/Dropbox/Presentations/2026/advent/dayN/`) for `* - edited.srt`. There are often several takes (`-2`, `-v2`). Pick the one whose last cue ends at the video's duration:

```bash
python3 ~/.claude/skills/video-transcript-page/scripts/captions.py "FILE.srt"      # one line per cue + end time
python3 ~/.claude/skills/video-transcript-page/scripts/captions.py WORK/subs/subs.en-orig.json3   # ~10s lines
```

The same folder often holds the files used on screen (`migrations.py`, `.db` files, a README demo script). They are ground truth for identifiers.

If there is no corrected file, work from the YouTube captions and fix names and commands from what is on screen in the frames. Keep a list of every place you had to guess.

### 3. Look at the whole video

```bash
python3 ~/.claude/skills/video-transcript-page/scripts/contact_sheets.py WORK/video/video.mp4 WORK/sheets
```

This writes `sheet1.jpg`, `sheet2.jpg`... each holding 15 frames, one every 5 seconds, reading left to right and top to bottom, and prints the time range of each sheet. Read every sheet. The frames are unlabelled, so work out a frame's time from its position: on a sheet starting at `S` seconds, row `r`, column `c` (both from 0) is at `S + (r*3 + c)*5`.

### 4. Choose the frames

Aim for one frame for every 20 to 30 seconds of video: about 12 for five minutes, and rarely more than 15 to 18 even for a long one. A frame earns its place when the reader would otherwise have to imagine something: a command and its output, a new screen, a result, an error.

- Pick the moment a thing is *finished*: the command fully typed with its output showing, the page loaded, the answer complete. A half-typed command or a spinner tells the reader nothing.
- Line each frame up with the captions: it belongs directly after the paragraph that describes it.
- Skip frames that only show the speaker, a blank terminal, or the same screen as the previous frame.
- Prefer one frame that shows two things (a chart with the table starting below it) over two frames.
- Open any frame you are unsure about at full size before describing it. Thumbnails on a contact sheet are easy to misread, and alt text that describes the wrong thing is worse than none.
- If the narration describes something that no sampled frame shows (the screen was cleared, the moment fell between samples), try times a second or two either side. If it still isn't there, leave that paragraph without a frame and say so in the report.
- Look for anything that shouldn't be published again: API tokens, keys, private data. A frame from a public video is already public, but mention it rather than deciding silently.

### 5. Write the spec

Write `WORK/spec.txt`. The format is a small header, a line of `===`, then blocks separated by blank lines:

```text
title: sqlite-utils migrations, for repeatably applying schema changes to a SQLite database
video: cHWTj4e5B2Q
meta: Transcript of <a href="{video_url}">a five minute video</a>, day 10 of <a href="https://datasette.io/advent#2026-day-10">Datasette Advent 2026</a>. Lightly edited, with frames from the video. See also <a href="https://simonwillison.net/2026/Dec/10/sqlite-utils-migrations/">the accompanying blog post</a>.
===
I'm going to demonstrate how <a href="https://sqlite-utils.datasette.io/">sqlite-utils</a>, my combined CLI tool and Python library for manipulating SQLite databases, handles database migrations.

@0:05 The <a href="https://sqlite-utils.datasette.io/en/stable/migrations.html">Database migrations</a> documentation
alt: The Database migrations page of the sqlite-utils documentation. It says sqlite-utils includes a migration system for applying repeatable changes to SQLite database files.

First, I'll show how sqlite-utils can be used to create databases. I can say <code>sqlite-utils create-table dogs.db</code>...
```

- A block starting with `@TIME` is a frame. `TIME` is seconds or `m:ss`; the rest of that line is the caption; the next line is `alt:`.
- A block starting with a block-level tag (`<h2>`, `<pre>`, `<ul>`, `<table>`) is raw HTML. A paragraph may start with an inline tag such as `<a>` or `<code>`.
- Anything else is a paragraph. Inline HTML is kept as written, so escape a literal `<` or `&` yourself (`&lt;`, `&amp;`).

**The meta line** says what this is and where it came from: the length in words ("a five minute video"), the series and episode if there is one, "Lightly edited, with frames from the video", and a link to the accompanying blog post if one exists. Get the length right from the duration rather than rounding to a favourite number.

**Editing the transcript.** "Very lightly edited" means the reader gets the speaker's own sentences, in order, in their voice:

- Join caption cues into paragraphs of two to five sentences, breaking where the topic or the screen changes.
- Keep the wording. Don't summarise, tidy the grammar, or make it sound written.
- Do remove "um", stutters, and false starts that were abandoned ("it tracks pipe— daily PyPI downloads" becomes "it tracks daily PyPI downloads").
- Put commands, flags, file names, table names and other identifiers in `<code>`, in their real form as shown on screen (`--record`, `-R`, `_sqlite_migrations`, `package = 'datasette'`).
- When the speaker reads out something typed on screen (a prompt, a command) and the two differ, use what is on screen.
- Link the first mention of each project, tool or document to its home page, and check the links resolve.
- Leave a sentence that doesn't quite parse as it was spoken, and list it in the report. The speaker can decide; you shouldn't guess what they meant.

**Captions** are short labels, not sentences: "Recording a third migration with `-R`". The timestamp link is added for you.

**Alt text** describes what is on the screen for somebody who can't see it: which page or tool it is, the command that was run, the important text and numbers. Two or three sentences. Don't describe the speaker's webcam thumbnail, and don't repeat the caption.

### 6. Build

```bash
python3 ~/.claude/skills/video-transcript-page/scripts/build_page.py WORK/spec.txt PUBLISHED --video WORK/video/video.mp4
```

This extracts each frame at 1600px wide into `PUBLISHED/frames/frame-NNN.jpg` (NNN is seconds), writes `PUBLISHED/index.html`, removes frames that are no longer in the spec, and exits with an error if a frame block is malformed, out of time order, or used twice. To change anything, edit the spec and run it again.

If the page belongs to a set, regenerate the set's index (it is rebuilt from the pages, so there is nothing to hand-edit and no gaps to forget):

```bash
python3 ~/.claude/skills/video-transcript-page/scripts/build_index.py ~/Dropbox/Presentations/2026/advent/transcripts \
  --title "Datasette Advent 2026: video transcripts" \
  --intro "Each page is a lightly edited transcript of that day's video from <a href=\"https://datasette.io/advent#2026\">Datasette Advent 2026</a>, with frames from the video."
```

### 7. Check it and show it

Open the page in a browser and confirm that every image loaded and the top of the page reads well. In the page:

```js
({figures: document.querySelectorAll('figure').length,
  broken: [...document.images].filter(i => !i.complete || !i.naturalWidth).length})
```

To let the user read it on another device, serve the published folder on all interfaces and give the Tailscale address (`tailscale ip -4`):

```bash
python3 -m http.server 9020 --bind 0.0.0.0 --directory PUBLISHED_PARENT
```

Check the URL answers before handing it over, and remember the server stops when the session does.

## Reporting back

Lead with the URL or path. Then, briefly:

- which caption file the wording came from, and how you knew it matched the published video;
- how many frames;
- every edit beyond joining cues (dropped false starts, on-screen text preferred over what was said);
- every guess, with its timestamp, so it can be checked against the video;
- anything the narration describes that has no frame;
- anything on screen that looked sensitive.

## Reference: the advent series

| Day | Video ID | Day | Video ID |
|---|---|---|---|
| 1 | `_M0VqicJWqA` | 6 | `nOL3aDkAjZg` |
| 2 | `gRBVV3mzfgA` | 7 | `Sseapp4W3yk` |
| 3 | `i3dfR7xm3iI` | 8 | `bCYrY5N1Rzo` |
| 4 | `NbAp4H3FQms` | 9 | `_cUd4W6HMXI` |
| 5 | `K3cf-0cBg9A` | 10 | `cHWTj4e5B2Q` |

Later days: the video id and blog post URL are in `advent.yaml` in the datasette.io repository, and in the Atom feed at `https://simonwillison.net/atom/everything/`. Pages for days 1 to 10 were built before this skill existed, from per-day `make.py` files in `transcripts-work/dayN/build/`; rebuilding one of those means writing a `spec.txt` for it first.

Cleaning up a raw `.srt` (fixing mishearings, re-timing cues) is a different job: that is the `subtitle-cleanup` skill.
