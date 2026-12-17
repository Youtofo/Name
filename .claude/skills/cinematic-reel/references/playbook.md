# Cinematic reel playbook

## What makes a reel feel "cinematic"
1. **Intent in every shot**: one subject, clean background, light from the side or behind (never flat front light).
2. **Motion**: the camera moves slowly and steadily (walk, gimbal, slider, slow push-in) or is locked off. Shaky
   handheld reads as vlog, not film.
3. **One consistent grade** across all shots. Consistency matters more than which grade.
4. **Rhythm**: cuts land on the music; pace changes (fast run of 0.5s cuts, then one 3s held hero shot).
5. **Restraint**: few words on screen, small elegant type, one or two transitions, sound under picture.

## Story structure (15s default)
| Time | Beat | Shots |
|---|---|---|
| 0-1.5s | Hook: the most striking frame first, title fades in | hero detail or wide with movement |
| 1.5-6s | Establish: where are we | wide -> medium |
| 6-11s | Build: details, hands, textures, faster cuts toward the drop | 4-6 detail shots, 0.5-1s each |
| 11-14s | Payoff: the speed-ramped hero shot on the drop | 1 shot, ramp |
| 14-15s | Out: hold, fade to black, or a cut that loops back to frame 1 | loop-friendly |

Loop trick: end on a frame that matches the first frame (same framing or motion direction) so replays feel seamless.

## Shot rules
- Wide -> medium -> close-up within a scene. Never two shots of the same size and angle back to back (punch in
  1.3-1.8x from 4K footage to vary it).
- Cut on action: cut while something is moving, continue the motion direction in the next shot (match cut).
- Shot lengths 0.8-2.5s; hold the hero shot longer.
- Reframe 16:9 footage to 9:16 by choosing the crop centre on the subject, not always the middle
  (`crop=1080:1920:x=<subject_x - 540>` after scaling to height 1920).

## Grades (cine.py presets) and when to use them
| Grade | Use for | Avoid for |
|---|---|---|
| teal-orange | city, cars, action, people outdoors | already orange/indoor tungsten footage (skin goes red) |
| moody | night, rain, neon, introspective | bright daylight beaches |
| golden | travel, sunsets, family, nostalgia | blue-hour night shots |
| film | analog, fashion, slow lifestyle | high-energy sport |
| bleach | gym, sport, gritty street | food, skin close-ups |
| clean | product, food, footage that is already good | - |
Extra: `--halation` (glow around highlights) suits golden and film; a `.cube` LUT can be applied with
`ffmpeg -i in.mp4 -vf lut3d=file=look.cube out.mp4` before or instead of a preset.

## Transitions that look intentional
| Transition | cine.py name | Motivation |
|---|---|---|
| Hard cut | cut | default: 80% of cuts |
| Dip to black | fadeblack | time jump, chapter change, ending |
| Flash | fadewhite | camera flash, energy spike on a beat drop |
| Cross dissolve | dissolve / fade | dreamy, memory, slow golden sequences |
| Whip / slide | smoothleft, smoothright, slideleft | when the camera itself whips in that direction |
| Zoom | zoomin | push-in shot into the next scene |
| Blur | hblur | fast motion between two moving shots |
Keep them short: 0.2-0.4s. Pick at most two kinds per reel.

## Speed ramps
- Normal -> 30-50% -> normal around the peak moment (jump, splash, hair flip, car passing, turn to camera).
- Shoot 60/120fps when possible: real slow motion beats interpolated frames.
- Ramp on the music's drop or a hit. Add a whoosh/riser into the ramp, low in the mix.

## Type
- Hook titles: 2-5 words, serif (`--serif`), sentence case, 80-100px, centred. Or tracked small caps
  (`--track --size 36-44`) as a kicker above it. Cream `#F7F4EE`, soft shadow, fade in/out 0.6s.
- Captions: only for dialogue. `minimal` style (small, clean) for cinematic; `bold` for loud talking-head reels.
- No em dashes, no emoji in titles, no orange text.

## Sound
- Music bed at 0.25-0.4 volume under any voice (`--duck`), fade out over the last 1.5s.
- Ambience (wind, city, waves) from the original clips adds realism: keep it at low volume instead of muting.
- Peaks: -1 to -3 dB max. Phones play loud; avoid clipping.

## Instagram export
1080x1920, 30fps (24fps if every clip is 24fps), H.264 high, yuv420p, AAC 48kHz, faststart. Under 90s.
Safe zone: nothing important in the top 220px, below y 1470, or the right 100px from y 1155 down.

## Ideas for cinematic reel formats
- **Day in 15 shots**: morning to night, one consistent grade, cuts on the beat.
- **Before/after grade**: raw clip, a wipe (`wipeleft`) into the graded version.
- **Mood piece**: moody grade, letterbox bars, one line of text, slow push-ins only.
- **Product hero**: clean grade, macro details, speed ramp on the reveal, dip to black, logo/title.
- **Travel chapter**: tracked-caps kicker "CHAPTER ONE" + serif place name, golden grade.
