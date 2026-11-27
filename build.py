#!/usr/bin/env python3
"""
Build script for flux-tech.de.

Reads content.yaml, assembles section partials from sections/, processes
markdown-style formatting, and injects content to produce index.html.

It starts no browser and no process: an icon PNG is drawn by the installed
`shot`, from a page this script writes; an icon is drawn again while its page
(`<png>.html`) is newer than its PNG. While an icon PNG is owed it stops
before index.html, names the rerun and ends its stdout with the jobs block of
`fluxstyle.print_jobs` (read back by `fluxstyle.read_jobs`); a complete build
draws nothing and ends with NO_JOBS_LINE instead.

Usage:
    python3 build.py              # Build index.html (or print the owed icons' shot lines)
    python3 build.py --icons      # Print the shot lines for all nine icons (after a fluxstyle change)
    python3 build.py --html-only  # The same as a plain run (the family's callers name the flag)
    python3 build.py --check      # Dry run: validate YAML keys match template placeholders
                                  # and that no content value holds a FORBIDDEN_PHRASES entry
    python3 build.py --shot-copy  # Also write SHOT_COPY, index.html without its web-font links

Every input and output path is taken from the folder this script sits in (ROOT), so a run
from any working folder writes the same files.
"""

import argparse
import json
import os
import re
import shutil
import sys

import yaml

import fluxstyle

# Ordered list of section partials that compose the full template.
# To reorder sections or add new ones, edit this list.
SECTION_ORDER = [
    "head",
    "home",
    "problem",
    "solution",
    "prototype",
    "businessmodel",
    "physicsengineering",
    "market",
    "team",
    "status",
    "closing",
]

# The repo root: the folder this script sits in. Every input and output path hangs off it.
ROOT = os.path.dirname(os.path.abspath(__file__))
SECTIONS_DIR = os.path.join(ROOT, "sections")
IMAGES_DIR = os.path.join(ROOT, "assets", "images")
INDEX_HTML = os.path.join(ROOT, "index.html")

# The screenshot copy (--shot-copy): index.html with its web-font links removed, because
# the installed `shot` refuses a page whose stylesheet or font does not load and the
# sandbox cannot reach the font hosts. It sits beside index.html so its relative asset
# references resolve; it is git-ignored, so the Pages deploy (the tracked files of main)
# never serves it. WEB_FONT_LINK matches a <link> to either Google Fonts host (the
# stylesheet and any preconnect) with its line's indent and newline.
SHOT_COPY = os.path.join(ROOT, "index.shot.html")
WEB_FONT_LINK = re.compile(
    r'[ \t]*<link\b[^>]*\bhref="https://fonts\.(?:googleapis|gstatic)\.com[^"]*"[^>]*>[ \t]*\n?')

# The flow fill (fluxstyle.flow_css): the logo's fractal flow pattern laid over the brand
# gradient on the hero line, the section headings, the primary button, the step circles,
# the video play button and the nine disc icons. These two values set it for the CSS and
# the icons alike: grain is one of fluxstyle.GRAINS (wide, medium, fine), strength one of
# fluxstyle.STRENGTHS (1, 2, 3). After a change, `python3 build.py --icons`, send each
# shot line, then `python3 build.py`: a plain build redraws no icon for a new setting.
FLOW_GRAIN = "fine"
FLOW_STRENGTH = 1

# Public copy that is false until the priority patent filing exists (and, in Germany,
# misleading advertising). Matched case-insensitively on whole words in every content
# value; a hit blocks the build and the dry run. Retire a phrase here once it is true.
FORBIDDEN_PHRASES = [
    "patent pending",
    "patented",
    "filed",
    "applied for",
    "with counsel",
]

# Logo SVGs are single-sourced in fluxstyle; build.py copies them into
# assets/images/ so the served files are generated, never hand-maintained.
LOGO_VARIANTS = {
    "full": "logo-fluxtech.svg",
    "icon": "logo-fluxtech-icon.svg",
    "wordmark": "logo-fluxtech-wordmark.svg",
}

# Markers in sections/head.html that build.py fills from fluxstyle before the
# content pass (so they are never seen as content placeholders).
BRAND_TOKENS_MARKER = "/* fluxstyle:brand-tokens */"
FONT_LINK_MARKER = "<!-- fluxstyle:font-link -->"
# The paper-wrinkle primitive (fluxstyle.paper_texture_svg): the still texture's
# data URI in head.html, and the same filter's parameters as the moving layer's
# DESIGN object in closing.html, so the two layers share one source.
PAPER_SVG_MARKER = "/* fluxstyle:paper-svg */"
PAPER_DESIGN_MARKER = "/* fluxstyle:paper-design */"


def flow_fill_css():
    """The flow fill's properties at FLOW_STRENGTH (fluxstyle.flow_css, the tile's data
    URI once), then the site's two aliases for FLOW_GRAIN: --flow-fill (the layers as a
    shorthand list) and --flow-fill-size (their size list). head.html names only the
    aliases, --flow-image and --flow-repeat, so the grain lives here alone. Refuses an
    alias target flow_css does not write: an unresolved var() would void the whole
    background of the lettering, whose colour is transparent, and the headings would vanish."""
    css = fluxstyle.flow_css(strength=FLOW_STRENGTH)
    box, size = fluxstyle.grain_properties(FLOW_GRAIN)
    for prop in (box, size, "--flow-image", "--flow-repeat"):
        if f"\n  {prop}:" not in css:
            raise ValueError(f"fluxstyle.flow_css() writes no {prop}; the site's flow aliases need it")
    return (css + "/* The site's flow grain (FLOW_GRAIN in build.py). */\n"
            f":root {{\n  --flow-fill: var({box});\n  --flow-fill-size: var({size});\n}}\n")


def inject_brand(template):
    """Fill the fluxstyle markers in the assembled template: the brand-core
    :root tokens (brand_css) followed by the flow fill (flow_fill_css), the
    web-font <link> (font_link_tag) and the paper texture (paper_svg_uri,
    paper_design_js). All come from fluxstyle, so the site never re-types a
    brand hex, gradient, font, flow tile or wrinkle parameter.
    Fail loud if a marker is missing: a silently un-injected brand is the exact
    drift consuming fluxstyle is meant to prevent.
    """
    for marker in (BRAND_TOKENS_MARKER, FONT_LINK_MARKER, PAPER_SVG_MARKER, PAPER_DESIGN_MARKER):
        if template.count(marker) != 1:
            raise ValueError(f"fluxstyle marker in sections/ {template.count(marker)} times, "
                             f"expected once: {marker}")
    svg = fluxstyle.paper_texture_svg()
    template = template.replace(BRAND_TOKENS_MARKER,
                                fluxstyle.brand_css().strip() + "\n" + flow_fill_css().strip())
    template = template.replace(FONT_LINK_MARKER, fluxstyle.font_link_tag())
    template = template.replace(PAPER_SVG_MARKER, paper_svg_uri(svg))
    template = template.replace(PAPER_DESIGN_MARKER, paper_design_js(svg))
    return template


def paper_svg_uri(svg):
    """The wrinkle SVG as a CSS url() data URI (a '#' escaped, as a data URI needs)."""
    if '"' in svg:
        raise ValueError("fluxstyle.paper_texture_svg() holds a double quote; it cannot sit in url(\"...\")")
    return 'url("data:image/svg+xml,' + svg.replace("#", "%23") + '")'


def _svg_attr(svg, element, attr):
    m = re.search(rf"<{element}\b[^>]*?\b{attr}='([^']*)'", svg)
    if not m:
        raise ValueError(f"fluxstyle.paper_texture_svg(): no {attr} on <{element}>")
    return m.group(1)


def _srgb_byte(linear):
    """A linearRGB value in [0, 1] encoded to an sRGB byte (the filter works in
    linearRGB, so its ink constants are shown through this curve)."""
    v = 12.92 * linear if linear <= 0.0031308 else 1.055 * linear ** (1 / 2.4) - 0.055
    return round(255 * v)


def paper_design_js(svg):
    """The moving layer's DESIGN object: the still filter's height field,
    lighting and ink mapping, read off fluxstyle's wrinkle SVG. The ink is the
    colour matrix's constant column, checked against fluxstyle's --c-ink."""
    matrix = [float(x) for x in _svg_attr(svg, "feColorMatrix", "values").split()]
    if len(matrix) != 20:
        raise ValueError(f"fluxstyle.paper_texture_svg(): colour matrix has {len(matrix)} values, expected 20")
    ink_linear = [matrix[4], matrix[9], matrix[14]]
    ink_hex = fluxstyle.color("ink")
    for v, byte in zip(ink_linear, (int(ink_hex[i:i + 2], 16) for i in (1, 3, 5))):
        if abs(v - byte / 255) > 0.0006:
            raise ValueError(f"paper texture ink {ink_linear} does not match fluxstyle --c-ink {ink_hex}")
    design = {
        "f0": float(_svg_attr(svg, "feTurbulence", "baseFrequency")),
        "octaves": int(_svg_attr(svg, "feTurbulence", "numOctaves")),
        "surfaceScale": float(_svg_attr(svg, "feDiffuseLighting", "surfaceScale")),
        "azimuth": float(_svg_attr(svg, "feDistantLight", "azimuth")),
        "elevation": float(_svg_attr(svg, "feDistantLight", "elevation")),
        "slope": float(_svg_attr(svg, "feFuncA", "slope")),
        "intercept": float(_svg_attr(svg, "feFuncA", "intercept")),
        "ink": [_srgb_byte(v) for v in ink_linear],
    }
    return json.dumps(design)


def sync_logo_assets():
    """Copy the canonical logo SVGs from fluxstyle into assets/images/."""
    for variant, filename in LOGO_VARIANTS.items():
        shutil.copyfile(fluxstyle.logo_path(variant), os.path.join(IMAGES_DIR, filename))
    print(f"Synced {len(LOGO_VARIANTS)} logo SVGs from fluxstyle.")


# The disc icons are drawn from fluxstyle (fluxstyle.icon_page: a white glyph on
# a disc that carries the logo's own gradient under the flow fill at FLOW_GRAIN and
# FLOW_STRENGTH, its grain set for the size the page shows the disc, read from
# head.html by icon_shown_px). build.py writes each icon's page
# beside its PNG (`<name>.png.html`, git-ignored) and prints the shot line that
# draws it; the PNG is made by sending that line. Site file name → fluxstyle glyph.
ICONS = {
    "icon-thermal-capture": "thermal",
    "icon-acoustic-amplification": "acoustic",
    "icon-solid-state-conversion": "conversion",
    "icon-ai-optimization": "ai",
    "icon-seamless-integration": "integration",
    "icon-heat-modulation": "heatmod",
    "icon-economic-compulsion": "economic",
    "icon-commercial-validation": "validation",
    "icon-regulation-mandates": "mandates",
}
ICON_PX = 400
# CSS px per rem while head.html's root rule reads ROOT_RULE (the browser's default 16 px);
# icon_shown_px refuses a template whose root font size is anything else.
ROOT_PX = 16
ROOT_RULE = re.compile(r"\n\s*html\s*\{\s*font-size:\s*100%;")


def icon_shown_px(template):
    """{site icon file name: the disc's shown width in CSS px}, from the template: the
    class of the icon's <img> in sections/ and that class's first (desktop) `width: Nrem`
    in head.html. Refuses an icon placed under no class or under two, and a class
    whose width is not in rem."""
    if not ROOT_RULE.search(template):
        raise ValueError("head.html: the `html { font-size: 100%; ...` rule is gone or changed, so "
                         "ROOT_PX (CSS px per rem) no longer holds; set it for the new root size")
    shown = {}
    for filename in ICONS:
        classes = set(re.findall(rf'<img class="([\w-]+)" src="assets/images/{re.escape(filename)}\.png',
                                 template))
        if len(classes) != 1:
            raise ValueError(f"{filename}.png sits under {len(classes)} <img> classes in sections/, "
                             f"expected one: {sorted(classes)}")
        cls = classes.pop()
        m = re.search(rf"\n\s*\.{re.escape(cls)}\s*\{{[^}}]*?\bwidth:\s*([\d.]+)rem;", template)
        if not m:
            raise ValueError(f"head.html: no `width: <n>rem` in the .{cls} rule; the flow grain of "
                             f"{filename}.png needs the disc's shown size")
        shown[filename] = float(m.group(1)) * ROOT_PX
    return shown

# The last line of a complete build, which has no job to print.
NO_JOBS_LINE = "Nothing to draw: every icon PNG is in place, no shot line to send."


def icon_to_draw(dest):
    """True when the PNG at ``dest`` is owed: it is missing, or its page
    (``<png>.html``) has a later modification time than it. shot writes the PNG
    after reading the page, so a drawn PNG is never older than its page. The
    test reads file times only: a PNG whose time moved without a draw (a git
    checkout, a `touch`) reads as drawn; `--icons` draws all nine again."""
    if not os.path.isfile(dest):
        return True
    page = f"{dest}.html"
    return os.path.isfile(page) and os.path.getmtime(page) > os.path.getmtime(dest)


def icon_jobs(template, force=False):
    """The fluxstyle.ShotJob of every disc icon to draw into assets/images/: with
    ``force`` (`--icons`, after a fluxstyle change) all nine, else each icon whose
    PNG is missing or older than its page (an icon is drawn again while its page
    is newer than its PNG). Writes each job's page beside its PNG and draws
    nothing; fluxstyle refuses a path holding a shell character with ValueError
    before the page is written."""
    shown = icon_shown_px(template)
    jobs = []
    for filename, glyph in ICONS.items():
        dest = os.path.join(IMAGES_DIR, f"{filename}.png")
        if force or icon_to_draw(dest):
            jobs.append(fluxstyle.icon_page(glyph, dest, size=ICON_PX, flow=shown[filename],
                                            grain=FLOW_GRAIN, strength=FLOW_STRENGTH))
    print(f"Icons: {len(jobs)} to draw with shot, {len(ICONS) - len(jobs)} kept.")
    return jobs


def load_content(path=os.path.join(ROOT, "content.yaml")):
    with open(path, "r") as f:
        return yaml.safe_load(f)


def load_template():
    """Assemble the full template by concatenating section partials in order."""
    parts = []
    for name in SECTION_ORDER:
        path = os.path.join(SECTIONS_DIR, f"{name}.html")
        with open(path, "r") as f:
            parts.append(f.read())
    return "".join(parts)


def markdown_to_html(text):
    """Convert markdown-style inline formatting to HTML."""
    # Bold: **text** → <strong>text</strong>  (must run before italic)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    # Italic: *text* → <em>text</em>  (single asterisks; bold already consumed)
    text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
    # Highlight: ==text== → <mark>text</mark>
    text = re.sub(r'==(.+?)==', r'<mark>\1</mark>', text)
    # Links: [text](url) → <a href="url">text</a>
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', text)
    return text


def escape_html_entities(text):
    """Escape bare & characters that aren't already part of HTML entities or tags."""
    text = re.sub(r'&(?!amp;|lt;|gt;|quot;|#\d+;|#x[0-9a-fA-F]+;)', '&amp;', text)
    return text


def process_value(value):
    """Process a YAML value into HTML content for injection into the template."""
    value = str(value).strip()

    # Escape HTML entities before markdown conversion
    value = escape_html_entities(value)

    # Apply markdown conversion
    value = markdown_to_html(value)

    # Split into paragraphs on double newlines
    paragraphs = re.split(r'\n\n', value)

    if len(paragraphs) == 1:
        # Single paragraph: return as-is (no span wrapper needed;
        # the template element may or may not use spans)
        return paragraphs[0]

    # Multiple paragraphs: wrap each in <span class="p">
    spans = []
    for p in paragraphs:
        p = p.strip()
        if p:
            spans.append(f'<span class="p">{p}</span>')
    return ''.join(spans)


def forbidden_phrase_hits(content):
    """(key, phrase) for every content value holding a FORBIDDEN_PHRASES entry."""
    hits = []
    for key, value in content.items():
        text = str(value)
        for phrase in FORBIDDEN_PHRASES:
            if re.search(r"\b" + re.escape(phrase) + r"\b", text, re.IGNORECASE):
                hits.append((key, phrase))
    return hits


def find_template_placeholders(template):
    """Return all {{key}} placeholders found in template."""
    return set(re.findall(r'\{\{([^}]+)\}\}', template))


def without_web_fonts(html):
    """The page with every Google Fonts <link> removed (WEB_FONT_LINK), nothing else
    changed. Refuses a page holding none: --shot-copy would then silently do nothing."""
    stripped, n = WEB_FONT_LINK.subn("", html)
    if n == 0:
        raise ValueError("--shot-copy: no fonts.googleapis.com or fonts.gstatic.com <link> found "
                         "in the built page; WEB_FONT_LINK in build.py no longer matches the font link")
    return stripped


def build(check_only=False, icons=False, shot_copy=False):
    content = load_content()
    template = inject_brand(load_template())

    placeholders = find_template_placeholders(template)
    yaml_keys = set(content.keys())

    # Validate
    missing_in_template = yaml_keys - placeholders
    orphaned_in_template = placeholders - yaml_keys

    errors = False

    if missing_in_template:
        print(f"WARNING: YAML keys with no matching placeholder in template: {sorted(missing_in_template)}")
        errors = True

    if orphaned_in_template:
        print(f"ERROR: Template placeholders with no matching YAML key: {sorted(orphaned_in_template)}")
        print("Build blocked: these would appear as literal {{key}} text on the site.")
        sys.exit(1)

    forbidden = forbidden_phrase_hits(content)
    if forbidden:
        for key, phrase in forbidden:
            print(f"ERROR: {key}: contains \"{phrase}\", which is false until the patent is filed.")
        print("Build blocked: remove the phrase or retire it from FORBIDDEN_PHRASES in build.py.")
        sys.exit(1)

    if not missing_in_template:
        print(f"OK: {len(yaml_keys)} YAML keys match {len(placeholders)} template placeholders; "
              f"no forbidden phrase in the copy.")

    if check_only:
        sys.exit(0)

    sync_logo_assets()
    jobs = icon_jobs(template, force=icons)
    if jobs:
        print(f"Stopped before index.html: {len(jobs)} icon PNGs are to be drawn. Send each "
              "shot line below as its own command, then rerun `python3 build.py`.")
        fluxstyle.print_jobs(jobs)
        return

    # Build
    output = template
    for key, value in content.items():
        processed = process_value(value)
        placeholder = '{{' + key + '}}'
        if placeholder in output:
            output = output.replace(placeholder, processed)

    with open(INDEX_HTML, "w") as f:
        f.write(output)

    print("Built index.html successfully.")
    if shot_copy:
        with open(SHOT_COPY, "w") as f:
            f.write(without_web_fonts(output))
        print(f"Wrote the screenshot copy (no web fonts): {SHOT_COPY}")
    print(NO_JOBS_LINE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build index.html for flux-tech.de.",
                                     allow_abbrev=False)
    parser.add_argument("--check", action="store_true",
                        help="dry run: validate the keys and the forbidden phrases")
    parser.add_argument("--icons", action="store_true",
                        help="print the shot lines for all nine icons, not only the owed")
    parser.add_argument("--html-only", action="store_true",
                        help="accepted for the family's callers; every run is HTML only")
    parser.add_argument("--shot-copy", action="store_true",
                        help="also write index.shot.html beside index.html, without its "
                             "web-font links, for the installed shot to capture")
    args = parser.parse_args()
    build(check_only=args.check, icons=args.icons, shot_copy=args.shot_copy)
