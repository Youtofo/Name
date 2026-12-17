# Reel Studio

This repo is the user's reel-editing workspace. Requests about editing clips, reels, shorts, color grading or
cinematic edits go through the `cinematic-reel` skill (`.claude/skills/cinematic-reel/`), or `/video-edit` /
`/trial-reels` and the others in REEL-STUDIO.md when the user has installed them and the request fits better.

- Projects go in `reel-edits/<slug>/` (git-ignored): `src/` (originals, never modified), `work/`, `renders/`.
- Default output: 1080x1920, 30fps, H.264, AAC, inside the Instagram Reels safe zone, plus a 720p phone copy.
- Never delete or overwrite the user's clips. Never download copyrighted music.
