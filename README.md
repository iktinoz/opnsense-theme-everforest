# Everforest theme for OPNsense

This plugin adds the [Everforest](https://github.com/sainnhe/everforest) color
scheme to the OPNsense web interface. It ships three themes:

| Theme | What it shows |
|---|---|
| `everforest-dark` | Everforest dark, medium contrast |
| `everforest-light` | Everforest light, medium contrast |
| `everforest-auto` | Dark or light, following the browser's light/dark setting (`prefers-color-scheme`). It switches without a reload when the setting changes. |

The accent color is Everforest green.

| Dark | Light |
|---|---|
| ![Dark theme](docs/screenshots/preview-dark.png) | ![Light theme](docs/screenshots/preview-light.png) |

The screenshots show `preview/index.html`, a static copy of the OPNsense page
layout (see [Development](#development)).

## Requirements

- OPNsense 26.7 or later. The themes are built from the 26.7.10 core theme
  sources. Older versions are not tested.
- Root access to the OPNsense shell (SSH, or the console menu option 8).

## Install

Every method ends the same way: open **System > Settings > General**, set
**Theme** to `everforest-dark`, `everforest-light` or `everforest-auto`, click
**Save** and reload the page.

### Option 1: package from the release page (recommended)

```sh
pkg add https://github.com/iktinoz/opnsense-theme-everforest/releases/download/v1.0/os-theme-everforest-devel-1.0.pkg
```

- Remove: `pkg delete os-theme-everforest-devel`
- Update: run `pkg add` with the URL of the new release.
- The package is not in the official OPNsense repository. **System > Firmware**
  does not update it.
- Not yet tested: whether a major OPNsense upgrade (for example 26.7 to 27.1)
  removes packages that are not in the official repository. Check the theme
  after such an upgrade, and install it again if it is gone.

### Option 2: install script

```sh
fetch -o - https://github.com/iktinoz/opnsense-theme-everforest/releases/download/v1.0/opnsense-theme-everforest-1.0.tar.gz | tar -xzf - -C /tmp
sh /tmp/opnsense-theme-everforest-1.0/install.sh
```

- Remove: `sh /tmp/opnsense-theme-everforest-1.0/install.sh --uninstall`
- The script copies the three theme folders to `/usr/local/opnsense/www/themes/`.
  `pkg` does not know about these files.
- Not yet tested: whether firmware updates keep these files.

### Option 3: copy by hand

Copy the folders `everforest-dark`, `everforest-light` and `everforest-auto`
from `src/opnsense/www/themes/` to `/usr/local/opnsense/www/themes/` on the
firewall, for example with `scp -r`.

Check the release files against `SHA256SUMS` on the release page before you
install them.

## How the themes are built

The theme CSS is not written by hand. `scripts/build.py` builds it from the
OPNsense core theme sources:

1. It copies the core sources from `scss/vendor/opnsense-core/` (an unchanged
   copy of core 26.7.10, see `VERSION` there) to a temporary folder.
2. It replaces every hard-coded color in the SCSS and CSS files with an
   Everforest color. The replacement depends on the role of the color, which
   the script reads from the CSS property: background, line (border, stroke),
   text or shadow. Gray values map onto the Everforest gray scale
   (`bg_dim` … `bg5`, `grey0` … `grey2`, `fg`) by lightness. Colored values map
   to the Everforest accent with the nearest hue. `scss/color-overrides.json`
   lists the exceptions.
3. It compiles the sources with Dart Sass 1.93.2, the version core uses.
   `scss/_everforest.scss` sets the core color map and the Bootstrap variables
   before the core files load. `scss/_everforest-extras.scss` adds a few rules
   at the end.
4. It recolors the core logos and writes the results to
   `src/opnsense/www/themes/everforest-*/`.

The compiled CSS is committed, like in the official OPNsense themes. CI checks
that it matches the sources.

## Development

Requirements: Python 3, Node.js (for Dart Sass), and `rsvg-convert` only for
`--images`.

```sh
npm ci                          # installs the pinned Dart Sass
python3 scripts/build.py        # builds all themes
python3 scripts/build.py --report   # also prints which source color became which Everforest color
python3 scripts/build.py --images   # also redraws favicon.png and caret.png
python3 scripts/contrast.py     # checks WCAG contrast of the main text/background pairs
```

Preview without an OPNsense system:

```sh
python3 scripts/preview.py --core /path/to/opnsense/core
# then open http://localhost:8000/?theme=everforest-dark
```

`--core` is optional. It points to an `opnsense/core` checkout for fonts, icons
and the core CSS files the themes do not replace.

Update to a new OPNsense core release:

```sh
scripts/update-core.sh 26.7.11
python3 scripts/build.py --report   # check new source colors in the report
python3 scripts/contrast.py
```

Then compare the core theme folders for new files that `scripts/update-core.sh`
does not copy yet.

## Release

1. Set `PLUGIN_VERSION` in `Makefile`.
2. Commit, then tag with the same version: `git tag v1.0 && git push --tags`.
3. The `release` workflow builds the package in a FreeBSD VM with the
   `opnsense/plugins` build system, builds the tarball, and attaches both with
   `SHA256SUMS` to a GitHub release.

The repository root has the same layout as `misc/theme-everforest/` in
[opnsense/plugins](https://github.com/opnsense/plugins), so the plugin can be
submitted there later. Only `Makefile`, `pkg-descr` and `src/` go into the
package.

## License

BSD 2-Clause, see `LICENSE`. The Everforest palette is MIT licensed,
Copyright (c) 2019 sainnhe. The theme sources come from OPNsense core
(BSD 2-Clause). See `THIRD_PARTY_NOTICES.md` for all components.
