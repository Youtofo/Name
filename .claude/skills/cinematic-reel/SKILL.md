---
name: cinematic-reel
description: "Turns raw phone or camera footage (b-roll, travel, lifestyle, product, city, gym, talking head) into a cinematic 9:16 Instagram reel / YouTube Short / TikTok: shot selection, film-style color grades (teal-orange, moody, golden, film, bleach), letterbox bars, slow push-ins, speed ramps, motivated transitions, minimal serif titles, clean captions and a music bed cut on the beat, all with plain ffmpeg. Trigger with /cinematic-reel or phrases like 'make this cinematic', 'cinematic reel', 'film look', 'color grade my clips', 'travel reel', 'moody edit', 'speed ramp'."
---

# /cinematic-reel

Raw clips in, cinematic reel out, using only ffmpeg and `scripts/cine.py` (no editor, no Node, runs anywhere).
For talking-head reels with kinetic words behind the head, use `/video-edit` instead (or after this skill for the
grade). Read `references/playbook.md` before the first cut: it holds the story structure, shot rules and the
grade/transition choices that make footage feel like film instead of a slideshow.

`SK` = this skill's folder. `CINE` = `python3 "SK/scripts/cine.py"` (on Windows `python` or `py -3`).
Every cine.py command writes a new file and refuses to overwrite its input. Never modify or delete the user's files.

## Step 0: Check tools (every run, a second)
`ffmpeg -version` and `ffprobe -version`. Missing: give the fix and stop (Mac `brew install ffmpeg`,
Windows `winget install --id Gyan.FFmpeg -e` then restart Claude Code, Linux `sudo apt install ffmpeg`).
Captions from speech need faster-whisper: `pip install faster-whisper` (only when there is dialogue).

## Step 1: Brief (ask once, in one message, offer defaults)
- **Vibe** -> grade: teal-orange (blockbuster, default), moody (night, rain, city), golden (travel, warm,
  nostalgic), film (faded analog), bleach (gritty sport/action), clean (already looks good). `CINE grades` lists them.
- **Length**: 7-15s for a loop, 20-30s for a story. Default 15s.
- **Music**: a file the user owns or licensed (or they add a trending sound inside Instagram at upload: then
  deliver with natural audio only). Never download copyrighted music.
- **Text**: a hook title (2-5 words), captions only if someone speaks.
Do not block on answers: if the user just says "make it cinematic", use the defaults and say which you picked.

## Step 2: Ingest
- Create `<project>/` (default `~/reel-edits/<slug>/`) with `src/` untouched, `work/`, `renders/`.
- `CINE probe <clip>` for each clip (size, fps, duration, audio). 60fps / 120fps clips are the slow-motion candidates.
- Contact sheet per clip so you can SEE the footage before choosing:
  `ffmpeg -i clip.mp4 -vf "fps=1/1,scale=270:-1,tile=6x1" -frames:v 1 work/<clip>_sheet.jpg`, then read the image.
- Dialogue? transcribe with faster-whisper (word timestamps) and write `work/subs.srt`.

## Step 3: Shot list -> `<project>/shots.json`
Pick moments, not clips (playbook: hook in the first 1.5s, wide -> medium -> detail, movement continues across a
cut, 0.8-2.5s per shot, one hero shot gets the speed ramp). Format:
`[{"id": "hook", "src": "src/IMG_2041.mov", "in": 3.2, "out": 5.0, "ramp": {"at": 0.6, "dur": 0.8, "speed": 0.4}, "trans": "fadeblack"}]`
Show it to the user as a short table and keep going.

## Step 4: Build each shot
```bash
ffmpeg -ss <in> -to <out> -i <src> -c:v libx264 -crf 16 -preset fast -an work/<id>_raw.mp4   # cut (re-encode = frame-accurate)
CINE look work/<id>_raw.mp4 work/<id>_look.mp4 --grade <g> --push 1.05 [--halation] [--bars 140]
CINE ramp work/<id>_look.mp4 work/<id>.mp4 --at 0.6 --dur 0.8 --speed 0.4 [--smooth]       # hero shots only
```
- Same grade on every shot (consistency is the look). Bars: all shots or none; add them at the END on the joined
  video instead if transitions move the frame (`CINE look joined.mp4 out.mp4 --grade none --bars 140`).
- `--push 1.04-1.08` on static shots only; moving camera shots get no push.
- `--smooth` (optical flow) only when slowing 24/30fps footage; real 60/120fps slow-mo does not need it.
- Grain: off by default (`--grain 3-5` only for the film grade, never on faces close up).

## Step 5: Join, title, captions, music
```bash
CINE join work/joined.mp4 work/hook.mp4 work/s2.mp4 ... --trans cut,cut,fadeblack,zoomin --tdur 0.3
CINE title work/joined.mp4 work/titled.mp4 --text "Tokyo, 2am" --serif --size 90 --at 0.3 --dur 2.2
CINE title work/titled.mp4 work/titled2.mp4 --text "chapter one" --track --pos top --size 40   # optional kicker
CINE captions work/titled2.mp4 work/capt.mp4 work/subs.srt --style minimal                     # only with dialogue
CINE music work/capt.mp4 renders/<slug>-v1.mp4 music.mp3 --vol 0.35 --duck                     # --duck under voice
CINE phone renders/<slug>-v1.mp4 renders/<slug>-v1-phone.mp4
```
Transitions: mostly `cut`. One or two motivated ones (playbook table). Never a different transition on every cut.
Beat sync: find beats in the music (`ffmpeg -i music.mp3 -af "silencedetect=n=-30dB:d=0.05" -f null -`, or ask the
user for BPM: beat = 60/BPM s) and trim shot lengths so cuts land on beats; the drop gets the hero shot.

## Step 6: QA (prove it from the render)
- Frames at every cut and at the title: `ffmpeg -ss <t> -i render.mp4 -frames:v 1 -vf scale=360:-1 work/qa_<t>.png`,
  tile them, LOOK at them: no black flash, no stretched footage, skin not orange/red, text readable.
- Safe zone (1080x1920): nothing important in the top 220px or below y 1470, 35px sides, right 100px from y 1155
  down. cine.py's titles and captions already sit inside it.
- Audio: `ffmpeg -i render.mp4 -af volumedetect -f null -` -> max_volume around -1 to -3 dB, voice above music.
- Deliver the full render + phone copy, the grade and transitions used, and what the user should decide next.

## Notes loop
Notes like "warmer", "less contrast", "cut the second shot shorter", "ramp on the jump" -> change only that, rebuild
from the affected step, keep every version as `renders/<slug>-vN.mp4`.

## Defaults learned from real edits (also from /video-edit)
- Grade to create the look; do not replace backgrounds with AI rooms. Keep skin natural, never crush blacks.
- No black-and-white, no orange captions, no corner @watermarks, no date stamps.
- Subtle beats loud: music under voice, SFX (whoosh, hit) at most -12 dB below the voice.
- Credit other creators on screen whenever their footage appears.
