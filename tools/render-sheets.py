#!/usr/bin/env python3
"""The README's two pictures, drawn by yoru.py itself.

    python3 tools/render-sheets.py           # writes yoru.png and yoru-themes.png

yoru.png is the poses, large. yoru-themes.png is both characters with a bubble
up, at the size they ship at, on four themes: theirs are fixed colours, and the
bubble, the eye's glint and the laptop's logo are the theme's.
"""
import importlib.util
import os
import sys
import types

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sp = importlib.util.spec_from_file_location("y", os.path.join(root, "yoru.py"))
m = importlib.util.module_from_spec(sp)
sp.loader.exec_module(m)
m._load_gtk()
import cairo  # noqa: E402


def wear(theme):
    m.THEME_COLORS = "/usr/share/omarchy/themes/%s/colors.toml" % theme
    path, os.environ["PATH"] = os.environ["PATH"], ""
    ok = m.apply_theme()
    os.environ["PATH"] = path
    if not ok:
        sys.exit("no theme called %r" % theme)


def pet(who, x, y, scale=2):
    o = types.SimpleNamespace(scale=scale, corner="br", margin=0, interval=300, roam=1e9,
                              cooldown=90, idle=300, sprite=who)
    p = m.Pet(o, m.KNOWLEDGE)
    p.x, p.y, p.dir = x, y, 1
    return p


def show(cr, p, **state):
    for k, v in state.items():
        setattr(p, k, v)
    cr.set_antialias(cairo.ANTIALIAS_NONE)
    m.draw_sprite(cr, p, p.y)


def label(cr, x, y, text, size=12):
    ink = (1, 1, 1) if m._lum(m.OUTLINE) < 0.5 else (0, 0, 0)
    cr.set_antialias(cairo.ANTIALIAS_DEFAULT)
    cr.set_source_rgba(*ink, 0.55)
    cr.select_font_face("monospace")
    cr.set_font_size(size)
    cr.move_to(x, y)
    cr.show_text(text)


def poses():
    wear("tokyo-night")
    W, H, z = 1120, 760, 4
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    cr = cairo.Context(surf)
    cr.set_source_rgb(*m.OUTLINE)
    cr.paint()
    rows = (
        (("yoru", "standing", {}), ("yoru", "walking", dict(mode="out", speed=36.0, dist=9 * z)),
         ("yoru", "trotting", dict(mode="out", speed=m.TROT_SPEED, dist=18 * z)),
         ("yoru", "grazing", dict(pose="graze5")), ("yoru", "roaring", dict(pose="roar3"))),
        (("yoru", "lying down", dict(pose="settle", settle_at=2)), ("yoru", "resting", dict(pose="rest")),
         ("dane", "working", {}), ("dane", "closing it to speak", dict(view="lid4")),
         ("dane", "speaking", dict(view="speak"))),
        (("dane", "coffee", dict(pose="coffee7")), ("dane", "thinking", dict(pose="beard5")),
         ("dane", "head down", dict(pose="rest"))))
    for r, row in enumerate(rows):
        for c, (who, name, state) in enumerate(row):
            p = pet(who, 8 + c * 222, 16 + r * 246, z)
            p.y += 47 * z - p.h
            show(cr, p, **state)
            label(cr, 8 + c * 222 + 8, 16 + r * 246 + 47 * z + 20, name)
    surf.write_to_png(os.path.join(root, "yoru.png"))


def themes():
    W, H = 560, 210
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W * 2, H * 4)
    cr = cairo.Context(surf)
    tip = {m.tip_id(t): t for t in m.KNOWLEDGE}
    says = ("windows:Super + K", "config:/usr/share/omarchy")
    for i, name in enumerate(("tokyo-night", "gruvbox", "catppuccin-latte", "rose-pine")):
        wear(name)
        for j, who in enumerate(("yoru", "dane")):
            cr.save()
            cr.translate(j * W, i * H)
            cr.rectangle(0, 0, W, H)
            cr.clip()
            cr.set_source_rgb(*m.OUTLINE)
            cr.paint()
            if not j:
                label(cr, 20, 26, name)
            p = pet(who, 340, 0)
            p.y = H - p.h - 8
            p.dir = -1
            p.view = "speak"
            show(cr, p)
            t = tip[says[j]]
            p.head, p.text = m.heading(t), t[3]
            cr.set_antialias(cairo.ANTIALIAS_DEFAULT)
            m.draw_bubble(cr, p, p.y, W)
            cr.restore()
    surf.write_to_png(os.path.join(root, "yoru-themes.png"))


poses()
themes()
