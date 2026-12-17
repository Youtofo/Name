# Reel Studio

This repo is a workspace for editing reels with Claude Code. Open a Claude Code chat on it, drop clips in, and ask.

## Built in: `/cinematic-reel`
Lives in `.claude/skills/cinematic-reel/`, so every Claude Code chat on this repo can use it.
Uses ffmpeg only:
- 6 film grades: teal-orange, moody, golden, film, bleach, clean
- letterbox bars, slow push-ins, halation glow, optional grain
- speed ramps (with optical-flow smoothing)
- motivated transitions: cut, dip to black, flash, dissolve, whip, zoom, blur
- serif hook titles and tracked-caps kickers
- captions inside the Reels safe zone
- a music bed that ducks under the voice
- a 720p copy for checking on your phone

Try:
```
/cinematic-reel make these 8 travel clips into a 15s golden-hour reel, title "Lisbon"
/cinematic-reel moody night edit, letterbox bars, speed ramp on the car passing
```

## Install more reel skills (run in your terminal)
Read a skill's SKILL.md before you install it: a skill is instructions Claude follows.

| Skill | What it does | Install |
|---|---|---|
| **video-edit** (tenfoldmarc) | Talking-head clips become a finished reel. It picks the best take of each line, cuts dead air and punches in from 4K. Words can sit behind your head, and there are 3 looks (bold, cool girl, cool dude). It also adds UI inserts and checks the safe zone. | `git clone https://github.com/tenfoldmarc/video-edit-skill ~/.claude/skills/video-edit` |
| **claude-editing-skills** (artemnovitckii, MIT) | 11 styles: `/trial-reels` (3 A/B versions), `/scene-switch`, `/orbit-reel`, `/split-screen`, `/explainer`, `/storytelling`, `/ranking-list`, `/behind-the-person`, `/picture-stack`, `/shape-shift`, `/visual-notes` | `git clone https://github.com/artemnovitckii/claude-editing-skills && bash claude-editing-skills/install.sh` |
| **claude-shorts** (agricidaniel) | Cuts a long video into vertical shorts with animated Remotion captions | `npx skills add https://github.com/agricidaniel/claude-shorts --skill shorts` |
| **remotion-captions** (official Remotion) | Animated word-by-word captions in Remotion | `npx skills add https://github.com/remotion-dev/skills --skill remotion-captions` |

Then reopen Claude Code and type `/video-edit`, `/trial-reels` and so on.

## Which skill when
- B-roll, travel, lifestyle, product, mood pieces: **/cinematic-reel**
- Talking to camera, with premium kinetic text: **/video-edit**, then `/cinematic-reel` for a film grade or bars
- Testing which style performs: **/trial-reels**
- Long podcast or video into shorts: **claude-shorts**

## Tips for shooting cinematic footage
Light from the side or behind. Move the camera slowly, or keep it still. Shoot 4K for punch-ins and 60/120fps for
slow motion. Hold every shot 5 seconds. Shoot wide, medium and detail of every scene.
