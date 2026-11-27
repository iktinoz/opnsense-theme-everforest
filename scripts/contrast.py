#!/usr/bin/env python3
"""Check WCAG 2 contrast of the main text and background pairs.

The script compiles a small probe file with the same variables as the theme
(scss/_everforest.scss), so the colors are exactly the ones Sass computes.
It exits with status 1 if a pair marked as required is below its minimum.

Minimums: 4.5:1 for normal text, 3:1 for large or bold text such as
button labels (WCAG 2.2, criteria 1.4.3 and 1.4.11).
"""

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402  (scripts/build.py)

# (description, foreground variable, background variable, minimum ratio)
PAIRS = [
    ("body text on page", "$text-color", "$body-bg", 4.5),
    ("body text on content box", "$text-color", "map-get($colors, content-background)", 4.5),
    ("body text on striped table row", "$text-color", "map-get($colors, table-bg-accent)", 4.5),
    ("link on content box", "$link-color", "map-get($colors, content-background)", 4.5),
    ("menu text on navbar", "map-get($colors, navbar-default-color)", "map-get($colors, navbar-default-bg)", 4.5),
    ("primary button label", "$btn-primary-color", "$brand-primary", 3.0),
    ("success button label", "$btn-success-color", "$brand-success", 3.0),
    ("info button label", "$btn-info-color", "$brand-info", 3.0),
    ("warning button label", "$btn-warning-color", "$brand-warning", 3.0),
    ("danger button label", "$btn-danger-color", "$brand-danger", 3.0),
    ("success alert text", "$state-success-text", "$state-success-bg", 4.5),
    ("info alert text", "$state-info-text", "$state-info-bg", 4.5),
    ("warning alert text", "$state-warning-text", "$state-warning-bg", 4.5),
    ("danger alert text", "if($ef-dark, ef(fg), $state-danger-text)", "$state-danger-bg", 4.5),
    ("muted text on content box", "$gray-light", "map-get($colors, content-background)", 3.0),
    ("active tab text", "$nav-tabs-active-link-hover-color", "map-get($colors, content-background)", 4.5),
    ("danger help text on content box", "$state-danger-text", "map-get($colors, content-background)", 4.5),
    ("input text on input", "$input-color", "$input-bg", 4.5),
    ("kbd text", "$kbd-color", "$kbd-bg", 4.5),
    ("chip text", "map-get($colors, chip-text)", "map-get($colors, chip-background)", 4.5),
    ("code text", "$code-color", "$code-bg", 4.5),
]


def luminance(hex_color):
    def channel(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in build.hex_to_rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def probe(palette, mode):
    lines = [build.generated_colors(palette, mode).replace('@import "everforest";', "")]
    lines.append('@import "everforest";')
    lines.append(".probe {")
    for i, (_, fg, bg, _) in enumerate(PAIRS):
        lines.append(f"  --fg{i}: #{{ie-hex-str({fg})}};")
        lines.append(f"  --bg{i}: #{{ie-hex-str({bg})}};")
    lines.append("}")
    proc = subprocess.run(
        [build.sass_binary(), "--stdin", "--no-source-map", "--quiet", f"--load-path={build.SCSS}"],
        input="\n".join(lines), capture_output=True, text=True)
    if proc.returncode:
        sys.exit(f"sass failed:\n{proc.stderr}")
    out = proc.stdout
    # ie-hex-str gives #AARRGGBB; drop the alpha byte.
    return {k: "#" + v[-6:].lower() for k, v in re.findall(r"--(\w+): #([0-9A-Fa-f]{8})", out)}


def main():
    palette_all = json.loads((build.SCSS / "palette.json").read_text())
    failed = 0
    for name, cfg in build.VARIANTS.items():
        values = probe(palette_all[cfg["mode"]][build.CONTRAST], cfg["mode"])
        print(f"everforest-{name}")
        for i, (desc, _, _, minimum) in enumerate(PAIRS):
            fg, bg = values[f"fg{i}"], values[f"bg{i}"]
            r = ratio(fg, bg)
            ok = r >= minimum
            failed += not ok
            print(f"  {'ok  ' if ok else 'FAIL'} {r:5.2f}:1 (min {minimum}) {desc:32} {fg} on {bg}")
    if failed:
        print(f"{failed} pair(s) below the minimum.")
        sys.exit(1)


if __name__ == "__main__":
    main()
