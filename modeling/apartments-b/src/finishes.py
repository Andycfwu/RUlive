"""Procedural finishes and original typeset graphics. No reference image is sampled."""

import os
from pathlib import Path

import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

from site_b import WORK

FONTS = Path(os.getenv("RUL_FONTS", "/System/Library/Fonts/Supplemental"))
font = "DIN Condensed Bold.ttf"
impact = "Impact.ttf"
sans = "Arial Bold.ttf"
cream = "f8f5eb"
labels = {}


def col(hexcode):
    return tuple(((i / 255 + 0.055) / 1.055) ** 2.4 for i in bytes.fromhex(hexcode)) + (1.0,)


def material(name, hexcode, rough=0.6, metal=0.0, glow=0.0):
    mat = bpy.data.materials.new("RUL_B_" + name)
    mat.diffuse_color = col(hexcode)
    mat.use_nodes = True
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = mat.diffuse_color[:]
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if glow:
        p.inputs["Emission Color"].default_value = mat.diffuse_color[:]
        p.inputs["Emission Strength"].default_value = glow
    return mat


def paint(mat, im, role="base", mask=False):
    name = mat.name + "_" + role
    f = WORK / (name + (".jpg" if role == "base" and not mask else ".png"))
    im.save(f, quality=88 if "EntryStone" in name else 94, subsampling=0, optimize=True)
    pic = bpy.data.images.load(str(f), check_existing=False)
    pic.name = name
    if role != "base":
        pic.colorspace_settings.name = "Non-Color"
    pic.pack()
    tree = mat.node_tree
    p = tree.nodes["Principled BSDF"]
    node = tree.nodes.new("ShaderNodeTexImage")
    node.location = (-860, {"base": 250, "normal": -280, "rough": -20}[role])
    node.image = pic
    link = tree.links.new
    if role == "base":
        link(node.outputs["Color"], p.inputs["Base Color"])
        if mask:
            math = tree.nodes.new("ShaderNodeMath")
            math.operation = "GREATER_THAN"
            math.location = (-480, 0)
            math.inputs[1].default_value = 0.42
            link(node.outputs["Alpha"], math.inputs[0])
            link(math.outputs[0], p.inputs["Alpha"])
            link(node.outputs["Color"], p.inputs["Emission Color"])
            p.inputs["Emission Strength"].default_value = 0.13
    elif role == "normal":
        a = tree.nodes.new("ShaderNodeNormalMap")
        a.location = (-430, -320)
        link(node.outputs["Color"], a.inputs["Color"])
        link(a.outputs[0], p.inputs["Normal"])
    else:
        link(node.outputs["Color"], p.inputs["Roughness"])


def stone():
    # Quarter-offset units. Interpret the large salmon stone in B1 and K1.
    rng = np.random.default_rng(4178)
    n = 1024
    y, x = np.mgrid[:n, :n]
    row = y // 128
    xx = (x + 64 * (row % 2)) % n
    blocks = rng.normal(0, 5, (8, 4))[row, xx // 256]
    edge = np.minimum.reduce([xx % 256, 255 - xx % 256, y % 128, 127 - y % 128])
    grain = rng.normal(0, 1, (n, n))
    cloud = gaussian_filter(grain, (20, 6), mode="wrap") * 133
    micro = gaussian_filter(grain, 1, mode="wrap") * 16
    flecks = np.where(grain < -2.14, -21, 0)
    base = blocks + grain * 4 + micro + cloud + flecks
    rgb = base[..., None] + [198, 151, 130]
    rgb = np.where((edge < 1)[..., None], [155, 120, 104], rgb)
    ridge = gaussian_filter(
        np.clip(edge / 2.8, 0, 1) * 0.64 + grain * 0.026 + micro * 0.008, 0.63, mode="wrap"
    )
    dx = np.roll(ridge, 1, 1) - np.roll(ridge, -1, 1)
    dy = np.roll(ridge, -1, 0) - np.roll(ridge, 1, 0)
    normal = np.stack([dx, dy, np.ones_like(dy)], axis=-1)
    normal = normal / np.linalg.norm(normal, axis=-1, keepdims=True)
    mat = material("EntryStone", "c69782", 0.82)
    paint(mat, Image.fromarray(np.clip(rgb, 0, 255).astype("uint8")))
    paint(
        mat,
        Image.fromarray(np.rint(127.5 + 127.5 * normal).astype("uint8")).resize(
            (512, 512), Image.Resampling.LANCZOS
        ),
        "normal",
    )
    rough = np.clip(209 + blocks * 0.4 + grain * 4 + np.where(edge < 2, 16, 0), 0, 255)
    paint(mat, Image.fromarray(rough.astype("uint8")).resize((256, 256)), "rough")


def graphics():
    # One alpha-tested sheet. UVs are used on solid, separate films and the plaque.
    atlas = Image.new("RGBA", (2048, 1024))

    def rect(name, box):
        x, y, w, h = box
        labels[name] = (x / 2048, 1 - (y + h) / 1024, (x + w) / 2048, 1 - y / 1024)

    def line(name, txt, box, style=font, color="white", stroke=0, border="black", rotation=0):
        ft = ImageFont.truetype(str(FONTS / style), 220)
        left, top, right, bottom = ft.getbbox(txt, stroke_width=stroke)
        im = Image.new("RGBA", (right - left, bottom - top))
        ImageDraw.Draw(im).text(
            (-left, -top), txt, font=ft, fill=color, stroke_width=stroke, stroke_fill=border
        )
        x, y, w, h = box
        if rotation:
            im = im.rotate(rotation, expand=True, resample=Image.Resampling.BICUBIC)
        atlas.alpha_composite(im.resize((w, h), Image.Resampling.LANCZOS), (x, y))
        rect(name, box)

    line("word1", "RUTGERS", (12, 12, 582, 134), impact)
    line("word2", "CINEMA", (620, 12, 472, 134), impact)
    line("web", "rutgerscinema.com", (12, 166, 725, 68), sans)
    line("ten", "10", (954, 172, 111, 90), sans)
    line("coffee", "STARBUCKS COFFEE", (14, 295, 1994, 178), sans, "#005238", 5, "#e4e7db")
    line("mural1", "RUTGERS", (14, 498, 1024, 261), impact)
    line("mural2", "CINEMA", (1058, 498, 956, 261), impact)
    line("rug", "R", (775, 165, 103, 102), "Georgia Bold.ttf", "#d53545")
    D = ImageDraw.Draw(atlas)
    D.ellipse((1144, 16, 1384, 256), fill="#9ac135", outline="#b81753", width=11)
    line("number", "16", (1178, 51, 175, 172), sans, "#ffffff", 9, "#bb1651", 25)
    rect("disk", (1142, 14, 245, 245))
    line(
        "handles", "HANDLES", (16, 778, 1070, 163), "Arial Rounded Bold.ttf", "#fffcf2", 17, "#a31351"
    )
    D.rectangle((20, 950, 1078, 1010), fill="#92be34")
    line("small", "FROZEN YOGURT YOUR WAY", (65, 960, 970, 40), sans)
    rect("yogurt", (12, 772, 1078, 242))
    D.rectangle((1472, 10, 1720, 265), fill="#2b3347")
    D.rectangle((1472, 10, 1720, 52), fill="#ce263c")
    D.rectangle((1472, 52, 1720, 68), fill="#56b6dd")
    line("brand", "RUTGERS", (1488, 20, 108, 22), "Georgia Bold.ttf")
    line("address", "105", (1487, 86, 82, 32), sans)
    line("street", "Joyce Kilmer", (1487, 128, 212, 39), sans)
    line("avenue", "Avenue", (1487, 175, 125, 29), sans)
    line("id", "Building 4178", (1590, 236, 115, 17), sans)
    rect("plaque", (1472, 10, 249, 256))
    mat = material("WindowGraphics", cream, 0.44)
    paint(mat, atlas, mask=True)


def install():
    for name, hexcode, rough, metal, glow in [
        ("ShadowMetal", "25252b", 0.37, 0.37, 0),
        ("Bronze", "61453c", 0.37, 0.28, 0),
        ("Plinth", "b7ab9b", 0.77, 0, 0),
        ("Reveal", "343238", 0.7, 0, 0),
        ("SignRed", "e02a42", 0.36, 0.06, 0.26),
        ("SignWhite", "fffdf6", 0.36, 0.04, 0.26),
        ("Louver", "acb5bc", 0.38, 0.32, 0),
        ("Cove", "ffdbac", 0.44, 0, 1.3),
        ("DarkRed", "68191e", 0.61, 0, 0.11),
        ("Lining", "986a48", 0.64, 0, 0.09),
        ("ShopPearl", "b1b698", 0.68, 0, 0.14),
        ("Satin", "b9babc", 0.31, 0.51, 0),
    ]:
        material(name, hexcode, rough, metal, glow)
    stone()
    graphics()
