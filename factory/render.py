#!/usr/bin/env python3
"""Factory renderer — the approved assembly pipeline, dynamic plan edition.

Per beat: still -> zoompan (archetype zoom, anchor-aimed eased pan) -> concat
-> global overlays (watermark first, then title cards) -> captions (ivory
labels) -> the audio mix (per-sentence VO + room tone + music bed)
-> build/film.mp4.  Every frame carries the @paxiulclips watermark.
"""
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
OUT = os.path.join(ROOT, "build")
STILLS = os.path.join(ROOT, "build", "stills")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import design as D
import plan as cuts
import captions

FPS = 30


def _esc_path(p):
    return p.replace("\\", "/").replace(":", "\\:")


def _esc_text(s):
    return (s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019")
             .replace(",", "\\,").replace("%", "\\%"))


def _frac(target, size, z):
    if z <= 1.0001:
        return 0.5
    f = (target / size - 1.0 / (2.0 * z)) / (1.0 - 1.0 / z)
    return max(0.0, min(1.0, f))


def beat_filter(i, c):
    """zoompan graph: eased archetype zoom, anchor-aimed eased pan."""
    t0, t1, sid, move, z0, z1, a0, a1, flags = c
    n = int(round((t1 - t0) * FPS))
    p = f"(on/{n})"
    ease = f"(3*{p}*{p}-2*{p}*{p}*{p})"
    z = f"{z0:.4f}+{z1 - z0:.4f}*{ease}"
    p0, p1 = cuts.target(i, 0), cuts.target(i, 1)
    fx0, fx1 = _frac(p0[0], D.W, z0), _frac(p1[0], D.W, z1)
    fy0, fy1 = _frac(p0[1], D.H, z0), _frac(p1[1], D.H, z1)
    x = f"(iw-iw/zoom)*({fx0:.6f}+{fx1 - fx0:.6f}*{ease})"
    y = f"(ih-ih/zoom)*({fy0:.6f}+{fy1 - fy0:.6f}*{ease})"
    g = (f"[0:v]scale={D.W}:{D.H}:force_original_aspect_ratio=increase,"
         f"crop={D.W}:{D.H},setsar=1,"
         f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={D.OW}x{D.OH}:fps={FPS}[v0]")
    return g + ";[v0]null[v]", n


def render_beat(i, c):
    t0, t1, sid, move, z0, z1, a0, a1, flags = c
    still = os.path.join(STILLS, sid + ".png")
    clip = os.path.join(BUILD, f"beat{i:02d}.mp4")
    n = int(round((t1 - t0) * FPS))
    g, _ = beat_filter(i, c)
    gpath = os.path.join(BUILD, f"gbeat{i:02d}.txt")
    with open(gpath, "w") as f:
        f.write(g)
    graph = open(gpath).read()
    extra = ""
    if flags.get("dip"):
        extra += ",fade=t=in:st=0:d=%.2f:color=black" % D.DIP
    if flags.get("end_fade"):
        d = flags["end_fade"]
        extra += ",fade=t=out:st=%.3f:d=%.2f:color=black" % (t1 - t0 - d, d)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-i", still, "-filter_complex", graph, "-map", "[v]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-frames:v", str(n), clip]
    if extra:
        tmp = clip + ".tmp.mp4"
        subprocess.run(cmd, check=True)
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-i", clip, "-vf", extra.lstrip(","), "-c:v", "libx264",
                        "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-r", str(FPS), tmp], check=True)
        shutil.move(tmp, clip)
    else:
        subprocess.run(cmd, check=True)
    return clip


def card_graph(cur="0:v"):
    """Global drawtext chain for the cards, from design.CARDS tokens."""
    g, idx = [], 0
    fade = D.CARDS["fade"]
    for (main, sub, c0, c1) in cuts.CARDS:
        a = (f"if(lt(t,{c0}),0,if(lt(t,{c0 + fade}),(t-{c0})/{fade},"
             f"if(lt(t,{c1 - fade}),1,if(lt(t,{c1}),({c1}-t)/{fade},0))))")
        size = D.CARDS["title_size_big"] if len(main) <= 14 else D.CARDS["title_size_small"]
        g.append(
            f"[{cur}]drawtext=fontfile='{_esc_path(D.CARDS['font_title'])}':"
            f"text='{_esc_text(main)}':fontsize={size}:"
            f"fontcolor=white:borderw=10:bordercolor=black:"
            f"x=(w-text_w)/2:y={D.CARDS['title_y']}:alpha='{a}':"
            f"enable='between(t,{c0},{c1})'[kc{idx}]")
        cur, idx = f"kc{idx}", idx + 1
        if sub:
            g.append(
                f"[{cur}]drawtext=fontfile='{_esc_path(D.CARDS['font_sub'])}':"
                f"text='{_esc_text(sub)}':fontsize={D.CARDS['sub_size']}:"
                f"fontcolor=white:box=1:boxcolor=black@{D.CARDS['sub_box_alpha']}:"
                f"boxborderw=20:x=(w-text_w)/2:y={D.CARDS['sub_y']}:alpha='{a}':"
                f"enable='between(t,{c0},{c1})'[kc{idx}]")
            cur, idx = f"kc{idx}", idx + 1
    return ";".join(g), cur


def watermark_graph():
    """Ownership mark (@paxiulclips): the first global overlay, so cards and
    captions always render above it.  design.WATERMARK tokens."""
    w = D.WATERMARK
    g = (f"[0:v]drawtext=fontfile='{_esc_path(w['font'])}':"
         f"text='{_esc_text(w['text'])}':fontsize={w['size_out']}:"
         f"fontcolor=white@{w['alpha']}:x=(w-text_w)/2:y={w['y']}[wm0]")
    return g, "wm0"


def build_audio_mix(manifest):
    """The approved mix, factory edition: per-sentence VO at its timeline
    position, room tone under everything, music bed at low level.
    manifest: [(mp3_path, start_sec)] + plan.DUR."""
    end = cuts.DUR
    inputs, filt, mix = [], [], []
    for k, (mp3, t0) in enumerate(manifest):
        inputs += ["-i", mp3]
        filt.append(f"[{k}:a]aresample=48000,adelay={int(t0 * 1000)}:all=1,volume=1.0[s{k}]")
        mix.append(f"[s{k}]")
    i = len(manifest)
    inputs += ["-i", os.path.join(ROOT, "assets", "music", "room-tone.wav")]
    fade_out_start = max(0.0, end - 1.2)
    filt.append(f"[{i}:a]aresample=48000,aloop=loop=-1:size=200000000,volume=0.05,"
                f"afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start:.3f}:d=1.2,"
                f"atrim=0:{end:.3f}[amb]")
    mix.append("[amb]")
    i += 1
    inputs += ["-i", os.path.join(ROOT, "assets", "music", "bgm-ambler.mp3")]
    filt.append(f"[{i}:a]aresample=48000,aloop=loop=-1:size=200000000,volume=0.06,"
                f"atrim=0:{end:.3f}[mus]")
    mix.append("[mus]")
    filt.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=longest,"
                f"apad,atrim=0:{end:.3f},alimiter=limit=0.97[aout]")
    wav = os.path.join(BUILD, "mix.wav")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + inputs + [
        "-filter_complex", ";".join(filt), "-map", "[aout]",
        "-c:a", "pcm_s16le", "-ar", "48000", wav]
    subprocess.run(cmd, check=True)
    return wav


def assemble(beats, audio_manifest, cue_list, dst_name="film.mp4"):
    lst = os.path.join(BUILD, "concat3.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for i in beats:
            f.write("file '" + os.path.join(BUILD, f"beat{i:02d}.mp4").replace("\\", "/") + "'\n")
    nosound = os.path.join(BUILD, "video-only.mp4")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-r", str(FPS), nosound], check=True)
    gwm, wm_last = watermark_graph()
    gcards, last = card_graph(wm_last)
    gcards = gwm + ";" + gcards
    captions.build_ass(cue_list, os.path.join(BUILD, "film.ass"))
    capped = os.path.join(BUILD, "capped.mp4")
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", nosound, "-filter_complex",
                    gcards + f";[{last}]ass=film.ass[v]",
                    "-map", "[v]", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    capped], check=True, cwd=BUILD)
    wav = build_audio_mix(audio_manifest)
    os.makedirs(OUT, exist_ok=True)
    dst = os.path.join(OUT, dst_name)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", capped, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", dst], check=True)
    return dst, cue_list


