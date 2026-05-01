#!/usr/bin/env python3
"""generate_emotion_svgs.py  —  MochiBot emotion SVG pack (v3)

12-frame entry animations (neutral → emotion) for:
  blink, wink, happy, sad, surprised, sleepy, squint, angry

ALL shapes use the same 9-command arc path:
  M → A → L → A → L → A → L → A → Z
so every intermediate frame is a natural interpolation with no jumps.

Neutral (full circle) is frame 01 for every sequence.
Target emotion shape is frame 12.
"""

import math, os

SVG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "assets", "expressions", "face", "svg")
FILL    = "#CBF9FE"
GLOW_CM = "0 0 0 0 0  0 0 0 0 0.816667  0 0 0 0 1  0 0 0 0.5 0"
EYE_Y   = 56
EYE_W   = 135
L_X, R_X = 60, 446

# ─── easing ──────────────────────────────────────────────────────────────────

def ease(t):          return t * t * (3 - 2 * t)
def lerp(a, b, t):    return a + (b - a) * t

# ─── filter + SVG wrapper ────────────────────────────────────────────────────

def _filt(fid, x, y, w, h):
    return (
        f'<filter id="{fid}" x="{x}" y="{y}" width="{w}" height="{h}" '
        'filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
        '<feFlood flood-opacity="0" result="BackgroundImageFix"/>'
        '<feColorMatrix in="SourceAlpha" type="matrix" '
        'values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 127 0" result="hardAlpha"/>'
        '<feMorphology radius="10" operator="dilate" in="SourceAlpha" result="eff"/>'
        '<feOffset dy="4"/><feGaussianBlur stdDeviation="25"/>'
        '<feComposite in2="hardAlpha" operator="out"/>'
        f'<feColorMatrix type="matrix" values="{GLOW_CM}"/>'
        '<feBlend mode="normal" in2="BackgroundImageFix" result="eff"/>'
        '<feBlend mode="normal" in="SourceGraphic" in2="eff" result="shape"/>'
        '</filter>'
    )

def eye_svg(shape_h, left_d, right_d, canvas_w=641, extra_top=0):
    h   = EYE_Y + shape_h + 64
    pad = 60
    fl  = _filt("fl", 0,          -extra_top, L_X + EYE_W + pad, h + extra_top)
    fr  = _filt("fr", R_X - pad,  -extra_top, EYE_W + pad * 2,   h + extra_top)
    return (f'<svg width="{canvas_w}" height="{h}" viewBox="0 0 {canvas_w} {h}" '
            f'fill="none" xmlns="http://www.w3.org/2000/svg">\n'
            f'<g filter="url(#fl)">\n{left_d}\n</g>\n'
            f'<g filter="url(#fr)">\n{right_d}\n</g>\n'
            f'<defs>\n{fl}\n{fr}\n</defs>\n</svg>')

def save(name, svg):
    with open(os.path.join(SVG_DIR, name), "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"  {name}")

# ─── CORE: unified 9-command path ────────────────────────────────────────────
#
# Every eye shape — neutral circle, happy D-shape, sad droopy, angry squint,
# surprised wide-open — is described by 5 parameters:
#
#   ex, ey   : left-top anchor (can shift for surprised)
#   h        : total height
#   ry_tl    : top-left arc vertical radius   (outer corner for angry)
#   ry_tr    : top-right arc vertical radius  (inner corner for angry, same as tl normally)
#   ry_bot   : bottom arc vertical radius (both corners identical)
#
# Path structure (CW, always 9 commands: M A L A L A L A Z):
#
#   M  ex,          ey+ry_tl                    ← left midpoint
#   A  rx ry_tl  →  cx,    ey                  ← top-left arc
#   L              cx,    ey                   ← zero-length (top centre)
#   A  rx ry_tr  →  ex+w,  ey+ry_tr            ← top-right arc
#   L              ex+w,  ey+h-ry_bot          ← right vertical side
#   A  rx ry_bot →  cx,    ey+h                ← bottom-right arc
#   L              cx,    ey+h                 ← zero-length (bottom centre)
#   A  rx ry_bot →  ex,    ey+h-ry_bot         ← bottom-left arc
#   Z
#
# When ry=0 the SVG arc spec degenerates to a straight line → flat edge.
# ─────────────────────────────────────────────────────────────────────────────

def _path(ex, ey, h, ry_tl, ry_tr, ry_bot, w=135):
    rx  = w / 2
    cx  = ex + rx
    x1  = ex + w
    yb  = ey + h
    f   = lambda v: f"{v:.2f}"
    d   = (f"M {f(ex)} {f(ey+ry_tl)} "
           f"A {f(rx)} {f(ry_tl)} 0 0 1 {f(cx)} {f(ey)} "
           f"L {f(cx)} {f(ey)} "
           f"A {f(rx)} {f(ry_tr)} 0 0 1 {f(x1)} {f(ey+ry_tr)} "
           f"L {f(x1)} {f(yb-ry_bot)} "
           f"A {f(rx)} {f(ry_bot)} 0 0 1 {f(cx)} {f(yb)} "
           f"L {f(cx)} {f(yb)} "
           f"A {f(rx)} {f(ry_bot)} 0 0 1 {f(ex)} {f(yb-ry_bot)} "
           f"Z")
    return f'<path d="{d}" fill="{FILL}"/>'

# Neutral circle parameters
NEUTRAL = dict(h=135, ry_tl=67.5, ry_tr=67.5, ry_bot=67.5, ex_off=0, ey_off=0)

# ─── interpolated frame builder ───────────────────────────────────────────────

def build_frame(t, start, end):
    """Interpolate all 6 params with ease-in-out."""
    e  = ease(t)
    h      = lerp(start["h"],      end["h"],      e)
    ry_tl  = lerp(start["ry_tl"],  end["ry_tl"],  e)
    ry_tr  = lerp(start["ry_tr"],  end["ry_tr"],  e)
    ry_bot = lerp(start["ry_bot"], end["ry_bot"], e)
    ex_off = lerp(start["ex_off"], end["ex_off"], e)
    ey_off = lerp(start["ey_off"], end["ey_off"], e)

    lx = L_X + ex_off;  rx = R_X + ex_off;  ey = EYE_Y + ey_off

    # For angry left eye, inner=right corner (ry_tr) drops more → asymmetric
    # For angry right eye, inner=left corner (ry_tl) drops more → swap tl/tr
    lp = _path(lx, ey, h, ry_tl, ry_tr, ry_bot)
    rp = _path(rx, ey, h, ry_tr, ry_tl, ry_bot)   # mirrored

    shape_h   = h + max(0, -ey_off)
    extra_top = max(0, int(-ey_off))
    return eye_svg(shape_h, lp, rp, extra_top=extra_top)

def gen_sequence(name, target, N=12):
    for i in range(N):
        t = i / (N - 1)
        save(f"{name}_{i+1:02d}.svg", build_frame(t, NEUTRAL, target))
    # static target eye
    save(f"eye_{name}.svg", build_frame(1.0, NEUTRAL, target))

# ─── BLINK: symmetric close / re-open (bell curve) ───────────────────────────

def gen_blink(N=12):
    print("\n── Blink ──")
    for i in range(N):
        t     = i / (N - 1)
        close = math.sin(math.pi * t)          # 0 → 1 → 0
        h     = max(2.0, 135.0 * (1 - close))
        ry    = min(h / 2, 67.5)
        lp    = _path(L_X, EYE_Y, h, ry, ry, ry)
        rp    = _path(R_X, EYE_Y, h, ry, ry, ry)
        save(f"blink_{i+1:02d}.svg", eye_svg(max(h, 2), lp, rp))

# ─── WINK: left eye closes, right stays open ─────────────────────────────────

def gen_wink(N=12):
    print("\n── Wink ──")
    for i in range(N):
        t     = i / (N - 1)
        close = math.sin(math.pi * t)
        hl    = max(2.0, 135.0 * (1 - close))
        ryl   = min(hl / 2, 67.5)
        lp    = _path(L_X, EYE_Y, hl, ryl, ryl, ryl)
        rp    = _path(R_X, EYE_Y, 135, 67.5, 67.5, 67.5)
        save(f"wink_{i+1:02d}.svg", eye_svg(135, lp, rp))

# ─── EMOTION TARGETS ─────────────────────────────────────────────────────────
#
# happy:     D-shape — flat top (ry_tl=ry_tr=0), full bottom arc (ry_bot=67.5)
# sad:       droopy  — full top arc (ry=67.5), narrow bottom (ry_bot=12)
# surprised: wide-open circles, slightly bigger and shifted up
# sleepy:    thin slit, all radii = h/2
# squint:    medium rounded rect (half-squint)
# angry:     asymmetric — small outer top (ry_tl=12), large inner top (ry_tr=42→tilt)
# ─────────────────────────────────────────────────────────────────────────────

TARGETS = {
    "happy":     dict(h=67.5, ry_tl=0.0,  ry_tr=0.0,  ry_bot=67.5, ex_off=0,   ey_off=0),
    "sad":       dict(h=95.0, ry_tl=67.5, ry_tr=67.5, ry_bot=12.0, ex_off=0,   ey_off=0),
    "surprised": dict(h=155,  ry_tl=77.5, ry_tr=77.5, ry_bot=77.5, ex_off=-10, ey_off=-8),
    "sleepy":    dict(h=10.0, ry_tl=5.0,  ry_tr=5.0,  ry_bot=5.0,  ex_off=0,   ey_off=0),
    "squint":    dict(h=49.0, ry_tl=24.5, ry_tr=24.5, ry_bot=24.5, ex_off=0,   ey_off=0),
    # angry: ry_tl = outer (left side of left eye) stays small
    #        ry_tr = inner (right side of left eye) much larger → forces downward tilt
    #        mirror is applied automatically (ry_tl↔ry_tr swap for right eye)
    "angry":     dict(h=55.0, ry_tl=12.0, ry_tr=44.0, ry_bot=16.0, ex_off=0,   ey_off=0),
}

if __name__ == "__main__":
    print(f"Output → {SVG_DIR}")
    gen_blink()
    gen_wink()
    for name, target in TARGETS.items():
        print(f"\n── {name} ──")
        gen_sequence(name, target)
    print("\nDone.")
