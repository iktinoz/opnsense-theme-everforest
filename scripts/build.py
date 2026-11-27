#!/usr/bin/env python3
"""Build the Everforest OPNsense themes from the vendored core theme sources.

Steps for each variant (dark, light):

1. Copy the vendored core sources (scss/vendor/opnsense-core/<base>/) to a
   temporary staging folder.
2. Replace every hard-coded color literal in the staged SCSS and CSS files
   with an Everforest palette color (see Mapper and GRAY_BANDS).
3. Write a generated config/colors.scss that loads scss/_everforest.scss,
   and append scss/_everforest-extras.scss to main.scss.
4. Compile every top-level SCSS file with Dart Sass into
   src/opnsense/www/themes/everforest-<variant>/build/css/.
5. Copy the recolored logos and images.

The auto variant gets copies of the dark files plus a theme.js that switches
between everforest-dark and everforest-light.

See GRAY_BANDS for how gray literals are mapped.

Usage: scripts/build.py [--images] [--report]
  --images  also regenerate favicon.png and caret.png (needs rsvg-convert)
  --report  print the color mapping for every replaced literal
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCSS = ROOT / "scss"
VENDOR = SCSS / "vendor" / "opnsense-core"
THEMES = ROOT / "src" / "opnsense" / "www" / "themes"

CONTRAST = "medium"
VARIANTS = {
    "dark": {"base": "dark", "mode": "dark"},
    "light": {"base": "light", "mode": "light"},
}

# Gray literals are mapped by role and lightness. The role comes from the CSS
# property or SCSS variable name in front of the literal (see role_of()).
# Each band is (minimum source lightness L*, palette key), checked top down.
# A role that is missing here uses the "other" mapping: the full gray scale,
# stretched linearly over the source lightness.
GRAY_BANDS = {
    "dark": {
        "bg": [(80, "bg4"), (45, "bg3"), (30, "bg2"), (18, "bg1"), (10, "bg0"), (0, "bg_dim")],
        "line": [(70, "bg5"), (40, "bg4"), (0, "bg3")],
        # Very dark text in the core dark theme is text on colored buttons,
        # labels and badges. It becomes bg_dim, the dark-mode "on accent" color.
        "text": [(80, "fg"), (65, "grey2"), (50, "grey1"), (35, "grey0"), (0, "bg_dim")],
        "shadow": [(0, "bg_dim")],
    },
    "light": {
        # Dark backgrounds in the core light theme are tooltips and kbd
        # elements with white text. They become fg, with bg0 text.
        "bg": [(97, "bg0"), (93, "bg1"), (88, "bg2"), (82, "bg3"), (70, "bg4"), (40, "bg5"),
               (0, "fg")],
        "line": [(86, "bg3"), (75, "bg4"), (55, "bg5"), (0, "grey0")],
        # White text in the core light theme is text on colored buttons,
        # labels and badges. It becomes bg0.
        "text": [(90, "bg0"), (75, "grey0"), (62, "grey1"), (45, "grey2"), (0, "fg")],
    },
}
NEUTRALS = ["bg_dim", "bg0", "bg1", "bg2", "bg3", "bg4", "bg5",
            "grey0", "grey1", "grey2", "fg"]
ACCENTS = ["red", "orange", "yellow", "green", "aqua", "blue", "purple"]
TINTS = {"red": "bg_red", "orange": "bg_red", "yellow": "bg_yellow",
         "green": "bg_green", "aqua": "bg_green", "blue": "bg_blue",
         "purple": "bg_purple"}

# A literal with less chroma (CIE LCh) than this counts as gray.
CHROMA_GRAY = 12.0

# Literals that the automatic mapping gets wrong, per mode and role.
# Key: source color as 6-digit lower-case hex, optionally "<hex>@<role>".
# Value: palette key.
OVERRIDES = {m: v for m, v in json.loads((SCSS / "color-overrides.json").read_text()).items()
             if not m.startswith("_")}

NAMED = {"white": "#ffffff", "black": "#000000", "red": "#ff0000",
         "green": "#008000", "gray": "#808080", "grey": "#808080",
         "blue": "#0000ff", "yellow": "#ffff00", "lightcoral": "#f08080",
         "lightgrey": "#d3d3d3", "lightgray": "#d3d3d3", "lightblue": "#add8e6",
         "darkgray": "#a9a9a9", "darkgrey": "#a9a9a9"}


# --- color math -------------------------------------------------------------

def hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02x%02x%02x" % rgb


def rgb_to_lab(rgb):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def lch(rgb):
    l, a, b = rgb_to_lab(rgb)
    return l, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def hue_distance(h1, h2):
    d = abs(h1 - h2) % 360
    return min(d, 360 - d)


class Mapper:
    """Maps color literals of the core themes onto one Everforest palette."""

    def __init__(self, palette, mode):
        self.palette = palette
        self.mode = mode
        self.overrides = {k.lower(): v for k, v in OVERRIDES.get(mode, {}).items()}
        ladder = sorted(NEUTRALS, key=lambda k: lch(hex_to_rgb(palette[k]))[0])
        self.ladder = [(lch(hex_to_rgb(palette[k]))[0], k) for k in ladder]
        self.accent_hues = {k: lch(hex_to_rgb(palette[k]))[2] for k in ACCENTS}
        self.used = {}

    def key_for(self, src_hex, role):
        for k in (f"{src_hex}@{role}", src_hex):
            if k in self.overrides:
                return self.overrides[k]
        l, c, h = lch(hex_to_rgb(src_hex))
        if c < CHROMA_GRAY:
            bands = GRAY_BANDS[self.mode].get(role)
            if bands:
                return next(key for min_l, key in bands if l >= min_l)
            lo, hi = self.ladder[0][0], self.ladder[-1][0]
            target = lo + (hi - lo) * l / 100.0
            return min(self.ladder, key=lambda e: abs(e[0] - target))[1]
        accent = min(ACCENTS, key=lambda k: hue_distance(h, self.accent_hues[k]))
        # Very dark backgrounds in dark mode and very pale backgrounds in light
        # mode get the matching tint instead of the accent itself.
        if role in ("bg", "other") and (
                (self.mode == "dark" and l < 35) or (self.mode == "light" and l > 75)):
            return TINTS[accent]
        return accent

    def map(self, src_hex, role, where):
        src_hex = rgb_to_hex(hex_to_rgb(src_hex))
        key = self.key_for(src_hex, role)
        if key not in self.palette:
            sys.exit(f"color-overrides.json: unknown palette key {key!r} for {src_hex}")
        self.used.setdefault((src_hex, role), (key, where))
        return self.palette[key]


# --- literal replacement ----------------------------------------------------

COLOR_RE = re.compile(
    r"#(?P<hex>[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-zA-Z_-])"
    r"|rgba?\(\s*(?P<r>\d{1,3})\s*,\s*(?P<g>\d{1,3})\s*,\s*(?P<b>\d{1,3})\s*"
    r"(?:,\s*(?P<a>[\d.]+%?)\s*)?\)"
    r"|(?<=[\s:,(])(?P<name>" + "|".join(sorted(NAMED, key=len, reverse=True)) + r")(?=\s*[;,)!}\n])")


def declaration(text, pos):
    """Return the property or variable name of the declaration around pos.

    Return None if pos lies in a selector or a comment. A selector is
    followed by '{' before any ';' or '}'.
    """
    line_start = text.rfind("\n", 0, pos) + 1
    if text[line_start:pos].lstrip().startswith(("//", "*", "/*")):
        return None
    nxt = re.search(r"[;{}]", text[pos:])
    if nxt and nxt.group(0) == "{":
        return None
    start = max(text.rfind(c, 0, pos) for c in "{;}") + 1
    # A multi-line SCSS map entry: use only the current line.
    head = text[max(start, line_start):pos]
    if ":" not in head:
        head = text[start:pos]
    if ":" not in head:
        return None
    return head.split(":", 1)[0].strip().lower()


def role_of(prop):
    """Classify a property or SCSS variable name as bg, line, text, shadow or other."""
    if "shadow" in prop:
        return "shadow"
    if re.search(r"border|outline|stroke|divider|column-rule", prop):
        return "line"
    if re.search(r"background|-bg\b|-bg-|^\$.*bg$", prop):
        return "bg"
    if re.search(r"color|^fill$|^caret", prop):
        return "text"
    return "other"


def recolor(text, mapper, where):
    def sub(m):
        prop = declaration(m.string, m.start())
        if prop is None:
            return m.group(0)
        role = role_of(prop)
        if m.group("hex"):
            raw = m.group("hex")
            if len(raw) == 8:
                return mapper.map("#" + raw[:6], role, where) + raw[6:]
            return mapper.map("#" + raw, role, where)
        if m.group("name"):
            return mapper.map(NAMED[m.group("name")], role, where)
        rgb = tuple(int(m.group(k)) for k in "rgb")
        new = hex_to_rgb(mapper.map(rgb_to_hex(rgb), role, where))
        if m.group("a") is None:
            return rgb_to_hex(new)
        return "rgba(%d, %d, %d, %s)" % (*new, m.group("a"))

    return COLOR_RE.sub(sub, text)


# --- build steps ------------------------------------------------------------

def sass_binary():
    local = ROOT / "node_modules" / ".bin" / "sass"
    return os.environ.get("SASS") or (str(local) if local.exists() else "sass")


def generated_colors(palette, mode):
    lines = ["// Generated by scripts/build.py. Do not edit.",
             f"$ef-mode: {mode};", "$ef: ("]
    lines += [f"  {k}: {v}," for k, v in palette.items()]
    lines += [");", '@import "everforest";', ""]
    return "\n".join(lines)


def build_variant(name, cfg, palette_all, report):
    mode = cfg["mode"]
    palette = palette_all[mode][CONTRAST]
    mapper = Mapper(palette, mode)
    src = VENDOR / cfg["base"]
    out = THEMES / f"everforest-{name}" / "build"
    if out.exists():
        shutil.rmtree(out)
    (out / "css").mkdir(parents=True)
    (out / "images").mkdir()

    with tempfile.TemporaryDirectory(prefix="everforest-") as tmp:
        stage = Path(tmp) / "stylesheets"
        shutil.copytree(src / "stylesheets", stage)
        for f in sorted(stage.rglob("*.scss")):
            rel = f.relative_to(stage)
            f.write_text(recolor(f.read_text(), mapper, f"scss/{rel}"))
        main = stage / "main.scss"
        text = main.read_text().replace("/ui/themes/opnsense/build/images/", "../images/")
        main.write_text(text + '\n@import "everforest-extras";\n')
        (stage / "config" / "colors.scss").write_text(generated_colors(palette, mode))

        entries = sorted(p for p in stage.glob("*.scss") if not p.name.startswith("_"))
        for entry in entries:
            target = out / "css" / (entry.stem + ".css")
            cmd = [sass_binary(), "--no-source-map", "--style=expanded", "--quiet",
                   f"--load-path={SCSS}", str(entry), str(target)]
            subprocess.run(cmd, check=True)

    for f in sorted((src / "css").glob("*.css")):
        (out / "css" / f.name).write_text(recolor(f.read_text(), mapper, f"css/{f.name}"))

    build_images(src / "images", out / "images", palette)

    if report:
        print(f"\n## everforest-{name}: {len(mapper.used)} source colors")
        for (src_hex, role), (key, where) in sorted(mapper.used.items(), key=lambda i: (i[0][1], i[1][0], i[0][0])):
            print(f"  {role:6} {src_hex} -> {key:10} {palette[key]}  ({where})")


def logo_colors(palette):
    # Core logos: orange rgb(228,74,32) for the mark, dark or light gray for the text.
    return {
        "rgb(228,74,32)": "rgb(%d,%d,%d)" % hex_to_rgb(palette["green"]),
        "rgb(236,236,236)": "rgb(%d,%d,%d)" % hex_to_rgb(palette["fg"]),
        "rgb(64,63,65)": "rgb(%d,%d,%d)" % hex_to_rgb(palette["fg"]),
    }


def build_images(src, out, palette):
    for svg in ("default-logo.svg", "icon-logo.svg"):
        text = (src / svg).read_text()
        if "rgb(228,74,32)" not in text:
            sys.exit(f"{src / svg}: logo color rgb(228,74,32) not found; update logo_colors()")
        for old, new in logo_colors(palette).items():
            text = text.replace(old, new)
        (out / svg).write_text(text)
    for png in ("favicon.png", "caret.png"):
        shutil.copy(SCSS / "images" / png, out / png)


def build_png_images(palette_all):
    """Regenerate favicon.png and caret.png into scss/images/ (needs rsvg-convert)."""
    dark = palette_all["dark"][CONTRAST]
    images = SCSS / "images"
    images.mkdir(exist_ok=True)
    icon = (VENDOR / "dark" / "images" / "icon-logo.svg").read_text()
    for old, new in logo_colors(dark).items():
        icon = icon.replace(old, new)
    caret = ('<svg xmlns="http://www.w3.org/2000/svg" width="25" height="17" viewBox="0 0 25 17">'
             '<path d="M8 7h8l-4 4z" fill="%s"/></svg>' % dark["grey1"])
    with tempfile.TemporaryDirectory() as tmp:
        for name, svg, size in (("favicon.png", icon, ["-w", "50", "-h", "50"]),
                                ("caret.png", caret, [])):
            p = Path(tmp) / (name + ".svg")
            p.write_text(svg)
            subprocess.run(["rsvg-convert", *size, "-o", str(images / name), str(p)], check=True)


def write_license(theme_dir):
    """Write the combined license file that the package ships in each theme folder."""
    parts = [
        ("theme-everforest", ROOT / "LICENSE"),
        ("Third-party notices", ROOT / "THIRD_PARTY_NOTICES.md"),
        ("OPNsense core", VENDOR / "LICENSE.opnsense-core"),
        ("Apache License 2.0 (NVD3)", ROOT / "licenses" / "Apache-2.0.txt"),
    ]
    text = "\n\n".join(f"===== {title} =====\n\n{path.read_text().strip()}" for title, path in parts)
    (theme_dir / "LICENSE").write_text(text + "\n")


def build_auto():
    dark = THEMES / "everforest-dark" / "build"
    out = THEMES / "everforest-auto" / "build"
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(dark / "css", out / "css")
    shutil.copytree(dark / "images", out / "images")
    (out / "js").mkdir()
    js = (VENDOR / "auto" / "theme.js").read_text()
    js = js.replace("'opnsense-dark'", "'everforest-dark'").replace("'opnsense'", "'everforest-light'")
    if "everforest-dark" not in js or "everforest-light" not in js:
        sys.exit("theme.js: theme names not found, check scss/vendor/opnsense-core/auto/theme.js")
    (out / "js" / "theme.js").write_text(js)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--images", action="store_true")
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()

    palette_all = json.loads((SCSS / "palette.json").read_text())
    if args.images:
        build_png_images(palette_all)
    version = subprocess.run([sass_binary(), "--version"], capture_output=True, text=True).stdout.strip()
    pinned = json.loads((ROOT / "package.json").read_text())["devDependencies"]["sass"]
    if version.split()[0] != pinned:
        print(f"warning: sass {version} differs from pinned {pinned}; run 'npm ci'", file=sys.stderr)
    for name, cfg in VARIANTS.items():
        build_variant(name, cfg, palette_all, args.report)
    build_auto()
    for name in (*VARIANTS, "auto"):
        write_license(THEMES / f"everforest-{name}")


if __name__ == "__main__":
    main()
