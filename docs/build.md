# Build, brand surface and screenshots (`build.py`)

`build.py` pulls the brand surface from `fluxstyle` at build
time: the brand-core `:root` tokens (`fluxstyle.brand_css()`, injected at the
`/* fluxstyle:brand-tokens */` marker in `sections/head.html`) followed by the flow fill
(`fluxstyle.flow_css()`, the logo's fractal flow pattern: the tile's data URI once, plus
the site's two aliases `--flow-fill` and `--flow-fill-size` for the chosen grain), the web-font
`<link>` (`fluxstyle.font_link_tag()`, at the `<!-- fluxstyle:font-link -->`
marker), the paper-wrinkle SVG (`fluxstyle.paper_texture_svg()`, as the still texture's
data URI at `/* fluxstyle:paper-svg */` in `head.html`, and its filter parameters and ink as
the moving layer's `DESIGN` at `/* fluxstyle:paper-design */` in `closing.html`, the ink
checked against `--c-ink`), the three logo SVGs (`fluxstyle.logo_path()` → `assets/images/`), and the
nine disc icons (`fluxstyle.icon_page()` → `assets/images/icon-*.png`, each under the flow
fill with its grain set for the width `head.html` gives the icon's `<img>` class).
The flow fill's two settings are `FLOW_GRAIN` (wide, medium or fine) and `FLOW_STRENGTH`
(1, 2 or 3) at the top of `build.py`, one pair for the CSS and the icons alike; after a
change, run `python3 build.py --icons`, send its shot lines, then `python3 build.py`
(a plain build redraws no icon for a new setting).

## Icons and shot lines

`build.py` starts no browser and no process: for each icon PNG to draw it writes the
page beside the PNG (`icon-*.png.html`, git-ignored, never served) and prints the
installed `shot` line that draws it. Its stdout ends with the jobs block of
`fluxstyle.print_jobs` (read back by `fluxstyle.read_jobs`); a complete build has no
job and ends with "Nothing to draw: ..." instead. An icon PNG is owed while it is
missing or its page is newer than it (an icon page newer than its PNG is drawn
again; the test reads file times only, so a PNG whose time moved without a draw, after
a git checkout or a `touch`, reads as drawn). While one is owed, a plain build stops
before `index.html` and names the rerun; `python3 build.py --icons` prints the lines
for all nine (after a fluxstyle change). Send each line as its own command, then rerun
`python3 build.py`. The icon `<img>` URLs in `sections/` carry a cache tag (`?v=...`),
changed whenever the icons are redrawn.

## Build Script Behavior

`build.py` assembles the full template by concatenating `sections/*.html` partials in
`SECTION_ORDER`, processes markdown formatting (bold → italic → highlight → links, in that
order), wraps `\n\n`-separated paragraphs in `<span class="p">` tags, and replaces
`{{element_id}}` tokens to produce `index.html`. It validates that every YAML key has a
matching placeholder (and errors on orphaned placeholders).
Its steps are also a library (`validate`, `render`, `field_registry`, `owed_icons`,
`build_site`, `write_text`) that prints nothing and refuses with `BuildError`
(`ForbiddenPhrase` for the patent words); the command line prints and exits, and the editor's
engine calls the same functions.

## Commands

```bash
python3 build.py              # Build index.html, or print the jobs block of the icons to draw
python3 build.py --icons      # The shot lines for all nine icons (after a fluxstyle change)
python3 build.py --html-only  # The same as a plain run (the family's callers name the flag)
python3 build.py --check      # Dry run: validate YAML keys match template placeholders
                              # and block copy holding a FORBIDDEN_PHRASES entry (build.py):
                              # patent wording that is false until the filing exists
python3 build.py --shot-copy  # Also write index.shot.html, the copy without web fonts for shot
```

`build.py` reads its inputs and writes its outputs beside itself, so it runs the same from
any working folder (`python3 <repo>/build.py`).

## Screenshots of the page

The built page's Google Fonts `<link>` cannot load from
the sandbox and `shot` refuses a page whose stylesheet or font does not load, so a capture is
taken of the screenshot copy, `index.shot.html`: the built page with its web-font links
removed and nothing else changed, written beside `index.html` (so its relative asset paths
resolve) by `build.py --shot-copy` and git-ignored, never served. It shows fallback fonts in
place of Poppins and Source Code Pro. The pair, each its own command:

```bash
python3 <repo>/build.py --shot-copy
/Users/johntherrien/.fluxtech-outside/tools/shot <repo>/index.shot.html <out.png> --height 15000 --wait-ms 2500
```

The input is the file path alone, no `#fragment`. A reveal fires only inside the viewport
minus its bottom tenth, so a section below the fold is captured with `--height` taller than
the whole page (15000 px covers it, with `--wait-ms 2500`); a `--full-page` capture shows
every unrevealed section blank.
