#!/usr/bin/env python3
"""cine.py: ffmpeg-only building blocks for cinematic 9:16 reels.

Every command reads originals and writes a NEW file; nothing is modified in place.
Run `python3 cine.py <command> -h` for the options of each command.

  probe     <in>                              size, fps, duration, audio
  look      <in> <out> [--grade G] [--bars N] [--push Z] [--grain G] [--fps F]
                                              reframe to 1080x1920 + grade + push-in + bars
  ramp      <in> <out> --at T --dur D [--speed S]
                                              speed ramp: normal -> slow (S) -> normal
  join      <out> <clip> [<clip> ...] [--trans T] [--tdur D]
                                              xfade transitions between clips (video only)
  title     <in> <out> --text "..." [--at T] [--dur D] [--pos top|center|lower] [--size N] [--serif]
                                              fade-in/out cinematic title card text
  captions  <in> <out> <subs.srt> [--style minimal|bold]
                                              burn styled captions inside the Reels safe zone
  music     <in> <out> <music> [--vol V] [--duck] [--fadeout S]
                                              lay a music bed (ducks under voice with --duck)
  phone     <in> <out>                        720p small copy for reviewing on a phone
  grades                                      list the grade presets
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

W, H = 1080, 1920

# Grade presets. Each is an ffmpeg filter chain applied to 1080x1920 footage.
# Tuned to keep skin natural: warm mids/highs, cool shadows, gently lifted blacks, never crushed.
GRADES = {
    "teal-orange": (
        "Blockbuster: cool teal shadows, warm skin, punchy but not crushed",
        "eq=contrast=1.08:saturation=1.05:gamma=0.98,"
        "colorbalance=rs=-0.08:gs=0.0:bs=0.10:rm=0.05:gm=0.0:bm=-0.05:rh=0.06:gh=0.02:bh=-0.06,"
        "curves=master='0/0.03 0.25/0.22 0.75/0.79 1/0.97'",
    ),
    "moody": (
        "Dark, desaturated, cool. Night drives, rain, city at dusk",
        "eq=contrast=1.12:saturation=0.78:brightness=-0.03:gamma=0.95,"
        "colorbalance=rs=-0.05:bs=0.08:rm=-0.02:bm=0.04:rh=0.02:bh=-0.02,"
        "curves=master='0/0.04 0.3/0.24 0.7/0.70 1/0.94'",
    ),
    "golden": (
        "Golden hour: warm, soft, glowing highlights. Travel, lifestyle, nostalgia",
        "eq=contrast=1.04:saturation=1.08:brightness=0.01,"
        "colortemperature=temperature=5200:mix=0.55,"
        "colorbalance=rs=0.03:bs=-0.04:rh=0.05:gh=0.02:bh=-0.07,"
        "curves=master='0/0.05 0.5/0.52 1/0.96'",
    ),
    "film": (
        "Faded film stock: lifted blacks, soft contrast, slightly green-cyan shadows",
        "eq=contrast=0.95:saturation=0.88,"
        "colorbalance=rs=-0.04:gs=0.03:bs=0.04:rh=0.04:bh=-0.03,"
        "curves=master='0/0.08 0.5/0.50 1/0.93'",
    ),
    "bleach": (
        "Bleach bypass: silvery, low saturation, high contrast. Action, sport, grit",
        "eq=contrast=1.22:saturation=0.55:gamma=0.97,"
        "curves=master='0/0.02 0.25/0.18 0.75/0.82 1/0.98'",
    ),
    "clean": (
        "Natural and crisp: a light polish when the footage already looks good",
        "eq=contrast=1.04:saturation=1.03,unsharp=5:5:0.4",
    ),
}

TRANSITIONS = ["fade", "fadeblack", "fadewhite", "dissolve", "smoothleft", "smoothright",
               "smoothup", "smoothdown", "slideleft", "slideup", "circleopen", "circleclose",
               "radial", "zoomin", "hblur", "wipeleft", "pixelize", "squeezev", "cut"]


def run(cmd):
    print("+", " ".join(cmd), file=sys.stderr)
    r = subprocess.run(cmd)
    if r.returncode:
        sys.exit(f"ffmpeg failed ({r.returncode})")


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format",
                          "-show_streams", path], capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    fr = v.get("avg_frame_rate", "30/1") if v else "0/1"
    n, d = (int(x) for x in fr.split("/"))
    rot = 0
    for sd in (v or {}).get("side_data_list", []):
        rot = int(sd.get("rotation", 0) or 0)
    return {"w": v and v["width"], "h": v and v["height"], "fps": round(n / d, 3) if d else 0,
            "dur": float(j["format"].get("duration", 0)), "audio": a is not None, "rotation": rot}


def enc(fps=30):
    return ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-r", str(fps), "-movflags", "+faststart"]


def aenc():
    return ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]


def reframe():
    # Fill 1080x1920 from any aspect: scale to cover, centre crop.
    return (f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={W}:{H},setsar=1")


def cmd_look(a):
    info = probe(a.inp)
    dur = max(info["dur"], 0.1)
    f = [reframe()]
    if a.push > 1.0:
        # Slow, smooth push-in: crop a shrinking centre window over time, scale back up.
        z = a.push - 1.0
        k = f"(1+{z:.4f}*t/{dur:.3f})"
        f.append(f"scale=w='trunc({W}*{k}/2)*2':h='trunc({H}*{k}/2)*2':eval=frame:flags=bicubic,"
                 f"crop={W}:{H}")
    if a.grade != "none":
        f.append(GRADES[a.grade][1])
    if a.halation:
        f.append("split[a][b];[b]gblur=sigma=18,curves=master='0/0 0.7/0 1/0.6',"
                 "colorchannelmixer=rr=1:gg=0.35:bb=0.2[h];[a][h]blend=all_mode=screen:all_opacity=0.35")
    f.append("vignette=angle=PI/5:mode=forward")
    if a.grain > 0:
        f.append(f"noise=c0s={int(a.grain)}:c0f=t+u")
    if a.bars > 0:
        b = a.bars
        f.append(f"drawbox=x=0:y=0:w={W}:h={b}:color=black:t=fill,"
                 f"drawbox=x=0:y={H - b}:w={W}:h={b}:color=black:t=fill")
    f.append("format=yuv420p")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.inp, "-vf", ",".join(f)]
    cmd += enc(a.fps) + (aenc() if info["audio"] else ["-an"]) + [a.out]
    run(cmd)


def cmd_ramp(a):
    info = probe(a.inp)
    t0, t1 = a.at, min(a.at + a.dur, info["dur"])
    s = a.speed
    interp = (f",minterpolate=fps={a.fps}:mi_mode=mci:mc_mode=aobmc:vsbmc=1" if a.smooth else "")
    fc = (f"[0:v]split=3[v0][v1][v2];"
          f"[v0]trim=0:{t0},setpts=PTS-STARTPTS,fps={a.fps}[p0];"
          f"[v1]trim={t0}:{t1},setpts=(PTS-STARTPTS)/{s}{interp},fps={a.fps}[p1];"
          f"[v2]trim={t1},setpts=PTS-STARTPTS,fps={a.fps}[p2];"
          f"[p0][p1][p2]concat=n=3:v=1:a=0,format=yuv420p[v]")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.inp,
         "-filter_complex", fc, "-map", "[v]", "-an"] + enc(a.fps) + [a.out])


def cmd_join(a):
    clips = a.clips
    if len(clips) < 2:
        sys.exit("join needs at least 2 clips")
    durs = [probe(c)["dur"] for c in clips]
    trans = a.trans.split(",")
    inputs = []
    for c in clips:
        inputs += ["-i", c]
    norm = [f"[{i}:v]{reframe()},fps={a.fps},format=yuv420p,settb=AVTB[n{i}]" for i in range(len(clips))]
    chain, last, length = [], "n0", durs[0]  # length = duration of the joined video so far
    for i in range(1, len(clips)):
        t = trans[(i - 1) % len(trans)]
        out = f"x{i}"
        if t == "cut":
            chain.append(f"[{last}][n{i}]concat=n=2:v=1:a=0[{out}]")
            length += durs[i]
        else:
            td = min(a.tdur, durs[i - 1] / 2, durs[i] / 2)
            chain.append(f"[{last}][n{i}]xfade=transition={t}:duration={td:.3f}:offset={length - td:.3f}[{out}]")
            length += durs[i] - td
        last = out
    fc = ";".join(norm + chain)
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + inputs +
        ["-filter_complex", fc, "-map", f"[{last}]", "-an"] + enc(a.fps) + [a.out])


def font(serif):
    cands = (["/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/System/Library/Fonts/Supplemental/Georgia.ttf",
              "C:/Windows/Fonts/georgia.ttf"] if serif else
             ["/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"])
    return next((c for c in cands if os.path.exists(c)), None)


def esc(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%")


def cmd_title(a):
    info = probe(a.inp)
    fnt = a.font or font(a.serif)
    if not fnt:
        sys.exit("no font found: pass --font /path/to/font.ttf")
    text = esc(" ".join(a.text.upper()) if a.track else a.text)
    y = {"top": "360", "center": "(h-text_h)/2", "lower": "1250"}[a.pos]
    fi, fo = 0.6, 0.6
    t0, t1 = a.at, a.at + a.dur
    alpha = (f"if(lt(t,{t0}),0,if(lt(t,{t0 + fi}),(t-{t0})/{fi},"
             f"if(lt(t,{t1 - fo}),1,if(lt(t,{t1}),({t1}-t)/{fo},0))))")
    dt = (f"drawtext=fontfile='{fnt}':text='{text}':fontsize={a.size}:fontcolor=#F7F4EE:"
          f"x=(w-text_w)/2:y={y}:alpha='{alpha}':shadowcolor=black@0.45:shadowx=0:shadowy=6")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.inp, "-vf", dt]
        + enc(round(info["fps"]) or 30) + (["-c:a", "copy"] if info["audio"] else ["-an"]) + [a.out])


def srt_to_ass(srt, ass, style):
    import re
    blocks = re.split(r"\n\s*\n", open(srt, encoding="utf-8").read().strip())
    if style == "bold":
        st = "Style: D,Inter,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,5,2,2,80,140,520,1"
    else:  # minimal cinematic: small, clean, soft shadow, sits in the lower third above the IG UI
        st = "Style: D,Inter,54,&H00F7F4EE,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,1.5,0,1,0,3,2,90,140,520,1"
    lines = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "",
             "[V4+ Styles]",
             "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
             "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
             "MarginL, MarginR, MarginV, Encoding", st, "", "[Events]",
             "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]

    def ts(x):
        h, m, rest = x.strip().replace(",", ".").split(":")
        s = float(rest)
        return f"{int(h)}:{int(m):02d}:{s:05.2f}"
    for b in blocks:
        parts = b.strip().splitlines()
        if len(parts) < 2:
            continue
        i = 1 if "-->" in parts[1] else 0
        s, e = parts[i].split("-->")
        txt = "\\N".join(p.strip() for p in parts[i + 1:]).replace("\u2014", ",")
        if style == "bold":
            txt = txt.upper()
        lines.append(f"Dialogue: 0,{ts(s)},{ts(e)},D,,0,0,0,,{{\\fad(120,120)}}{txt}")
    open(ass, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def cmd_captions(a):
    info = probe(a.inp)
    with tempfile.TemporaryDirectory() as td:
        ass = os.path.join(td, "subs.ass")
        srt_to_ass(a.subs, ass, a.style)
        shutil.copy(a.inp, os.path.join(td, "in" + os.path.splitext(a.inp)[1]))
        out = os.path.abspath(a.out)
        cwd = os.getcwd()
        os.chdir(td)  # keep the filter path free of drive letters / colons
        try:
            run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", "in" + os.path.splitext(a.inp)[1],
                 "-vf", "ass=subs.ass"] + enc(round(info["fps"]) or 30)
                + (["-c:a", "copy"] if info["audio"] else ["-an"]) + [out])
        finally:
            os.chdir(cwd)


def cmd_music(a):
    info = probe(a.inp)
    d = info["dur"]
    fo = min(a.fadeout, d / 2)
    mus = (f"[1:a]atrim=0:{d:.3f},asetpts=PTS-STARTPTS,volume={a.vol},"
           f"afade=t=in:d=0.4,afade=t=out:st={d - fo:.3f}:d={fo}")
    if info["audio"] and a.duck:
        fc = (f"{mus}[m];[0:a]asplit=2[v][sc];"
              f"[m][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md];"
              f"[v][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]")
    elif info["audio"]:
        fc = f"{mus}[m];[0:a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]"
    else:
        fc = f"{mus},alimiter=limit=0.89[a]"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.inp, "-stream_loop", "-1", "-i", a.music,
         "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy"] + aenc()
        + ["-shortest", "-movflags", "+faststart", a.out])


def cmd_phone(a):
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.inp, "-vf", "scale=720:-2",
         "-c:v", "libx264", "-crf", "27", "-preset", "medium", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", a.out])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)

    s = sp.add_parser("probe"); s.add_argument("inp")
    sp.add_parser("grades")

    s = sp.add_parser("look"); s.add_argument("inp"); s.add_argument("out")
    s.add_argument("--grade", default="teal-orange", choices=list(GRADES) + ["none"])
    s.add_argument("--bars", type=int, default=0, help="letterbox bar height in px (e.g. 140)")
    s.add_argument("--push", type=float, default=1.0, help="end zoom of a slow push-in, e.g. 1.06")
    s.add_argument("--grain", type=float, default=0, help="film grain strength 0-12 (0 = off)")
    s.add_argument("--halation", action="store_true", help="warm glow around highlights")
    s.add_argument("--fps", type=int, default=30)

    s = sp.add_parser("ramp"); s.add_argument("inp"); s.add_argument("out")
    s.add_argument("--at", type=float, required=True); s.add_argument("--dur", type=float, required=True)
    s.add_argument("--speed", type=float, default=0.4, help="0.4 = 40%% speed in the ramp")
    s.add_argument("--smooth", action="store_true", help="optical-flow frames (slow, best for 30fps sources)")
    s.add_argument("--fps", type=int, default=30)

    s = sp.add_parser("join"); s.add_argument("out"); s.add_argument("clips", nargs="+")
    s.add_argument("--trans", default="fade", help="one or comma list: " + ",".join(TRANSITIONS))
    s.add_argument("--tdur", type=float, default=0.35); s.add_argument("--fps", type=int, default=30)

    s = sp.add_parser("title"); s.add_argument("inp"); s.add_argument("out")
    s.add_argument("--text", required=True); s.add_argument("--at", type=float, default=0.3)
    s.add_argument("--dur", type=float, default=2.5)
    s.add_argument("--pos", default="center", choices=["top", "center", "lower"])
    s.add_argument("--size", type=int, default=64); s.add_argument("--serif", action="store_true")
    s.add_argument("--track", action="store_true", help="spaced capitals, e.g. C H A P T E R  O N E")
    s.add_argument("--font")

    s = sp.add_parser("captions"); s.add_argument("inp"); s.add_argument("out"); s.add_argument("subs")
    s.add_argument("--style", default="minimal", choices=["minimal", "bold"])

    s = sp.add_parser("music"); s.add_argument("inp"); s.add_argument("out"); s.add_argument("music")
    s.add_argument("--vol", type=float, default=0.35); s.add_argument("--duck", action="store_true")
    s.add_argument("--fadeout", type=float, default=1.5)

    s = sp.add_parser("phone"); s.add_argument("inp"); s.add_argument("out")

    a = p.parse_args()
    out = getattr(a, "out", None)
    srcs = [getattr(a, "inp", None)] + list(getattr(a, "clips", None) or [])
    if out and any(s and os.path.abspath(s) == os.path.abspath(out) for s in srcs):
        sys.exit("refusing to overwrite an input file: choose a new output name")
    if a.cmd == "probe":
        print(json.dumps(probe(a.inp), indent=2))
    elif a.cmd == "grades":
        for k, (desc, _) in GRADES.items():
            print(f"{k:12s} {desc}")
    else:
        {"look": cmd_look, "ramp": cmd_ramp, "join": cmd_join, "title": cmd_title,
         "captions": cmd_captions, "music": cmd_music, "phone": cmd_phone}[a.cmd](a)


if __name__ == "__main__":
    main()
