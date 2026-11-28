#!/usr/bin/env python3
"""Captions per the B2 native portrait contract — factory edition.

Cues come from the clause word-spans (the plan's VO timeline) instead of an
SRT: one cue per clause, merged forward when a clause is too short to read,
sentence-cased with the story's proper nouns preserved.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D


def sentence_case(text, keep):
    words = text.split()
    out = []
    cap_next = True
    for w in words:
        lw = w.lower().strip(".,!?;:")
        core = w.rstrip(".,!?;:")
        tail = w[len(core):]
        if lw in keep:
            out.append(core.capitalize() + tail)
        elif cap_next:
            out.append(core.capitalize() + tail)
        else:
            out.append(core.lower() + tail)
        cap_next = w.endswith((".", "!", "?"))
    return " ".join(out)


def build_cues(clauses, spans, spec):
    """clauses: 62 texts; spans: per-clause (t0, t1) VO-timeline seconds."""
    min_dur = D.CAPTION["min_dur"]
    keep = {"i", "facebook", "dad", "ex", "libris",
            "tuesday", "saturday", "sunday", "thursday", "monday", "friday", "wednesday"}
    for w in (spec["cover_title"], spec["relative"], spec["owner_short"],
              spec["city"], spec["rival"], spec["place"],
              spec["owner_short"].split()[0], spec["death_city"]):
        keep.add(w.lower())
    cues = []
    for text, (t0, t1) in zip(clauses, spans):
        if cues and (cues[-1][1] - cues[-1][0]) < min_dur:
            cues[-1][1] = max(cues[-1][1], t1)
            cues[-1][2] = (cues[-1][2] + " " + text).strip()
        else:
            cues.append([t0 - 0.04, t1 + 0.04, text])
    if len(cues) > 1 and (cues[-1][1] - cues[-1][0]) < min_dur:
        cues[-2][1] = cues[-1][1]
        cues[-2][2] = cues[-2][2] + " " + cues[-1][2]
        cues.pop()
    for c in cues:
        c[2] = sentence_case(c[2], keep)
    return cues


def _at(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h:d}:{m:02d}:{s:05.2f}"


def build_ass(cues, dst):
    c = D.CAPTION

    def ass_col(rgb):
        return f"&H00{rgb[2]:02X}{rgb[1]:02X}{rgb[0]:02X}"
    ink = c["ink"]; label = c["label"]
    lines = [
        "[Script Info]", "ScriptType: v4.00+", "WrapStyle: 0",
        "PlayResX: 1080", "PlayResY: 1920", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Cap,Noto Sans,{c['size_out']},{ass_col(ink)},{ass_col(ink)},"
        f"{ass_col(label)},{ass_col(label)},0,0,0,0,100,100,0,0,3,"
        f"{c['label_pad']},0,2,90,90,{1920 - (c['center_y'] + 44)},1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for (t0, t1, text) in cues:
        text = text.replace("{", "(").replace("}", ")")
        lines.append(f"Dialogue: 0,{_at(t0)},{_at(t1)},Cap,,0,0,0,,{text}")
    open(dst, "w", encoding="utf-8").write("\n".join(lines))
