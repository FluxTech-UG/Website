# FluxTech Website: flux-tech.de

Single-page marketing site for FluxTech, hosted on GitHub Pages: a hand-authored
**continuous-scroll** page maintained via a content pipeline.

**In this repo.** `build.py` pulls the brand surface from `fluxstyle` at build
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
`python3 build.py`.
Don't hand-edit any of those: change the brand in `fluxstyle` and rebuild. Only
site-layout tokens (`--maxw`, `--header-h`, `--radius`, `--shadow`, `--measure`)
stay local. Build needs fluxstyle installed: `pip install -e ../../fluxstyle`.

## Architecture

```
flux-tech.de/
├── CLAUDE.md              # You are here
├── content.yaml           # Source of truth for all site text
├── build.py               # Assembles sections → injects YAML content → writes index.html
├── sections/              # Hand-authored HTML partials
│   ├── head.html          # <head> + inline CSS (the whole stylesheet) + opening <body>,
│   │                      #   SVG defs, skip link, scroll-progress bar, sticky header nav,
│   │                      #   side dot-nav, and the opening <main> tag
│   ├── home.html          # #home: hero (logo, tagline, pitch-video button, partners)
│   ├── problem.html       # #problem (incl. IEA chart figure)
│   ├── solution.html      # #solution
│   ├── prototype.html     # #prototype: copy + video thumbnail (opens shared lightbox)
│   ├── businessmodel.html # #businessmodel (3-card grid)
│   ├── physicsengineering.html # #physicsengineering: numbered walkthrough of 6 steps
│   ├── market.html        # #market (3-card grid with icons)
│   ├── team.html          # #team (member cards)
│   ├── status.html        # #status: where the company stands now + contact
│   └── closing.html       # Closes </main>, site footer + credits, back-to-top, shared video
│                          #   lightbox, and ALL the page JS (scroll-spy, reveal, nav, etc.)
├── index.html             # Built output, served by GitHub Pages. NEVER edit directly
├── editor/                # The website editor, John's desktop app for the text (below)
├── .gitignore             # The icon pages (assets/images/*.png.html), index.shot.html, __pycache__/
└── assets/
    └── images/            # Logo, headshots, IEA chart, partner logos, icons, diagrams
```

## Content Pipeline

`content.yaml` is the single source of truth for all visible text. John changes the copy in
the website editor (next section), which writes `content.yaml` and a rebuilt `index.html` in
the main checkout. A Claude session publishes on request: it reads the editor's changes
(`git diff content.yaml`, or the app's changes list), commits `content.yaml` and `index.html`
and pushes; GitHub Pages serves the updated `index.html`. A Claude session may also edit
`content.yaml` directly and run `python3 build.py`.

`sections/*.html` are HTML partials with text replaced by `{{key}}` placeholders. They
contain all CSS, JS, layout, and image references. `build.py` concatenates them in a defined
order (`SECTION_ORDER` list in `build.py`) to form the full template, then performs
placeholder replacement from `content.yaml`.

- To edit a section's structure or styling, edit `sections/<name>.html` (markup) and the
  inline `<style>` in `sections/head.html` (CSS).
- Text content lives in `content.yaml` (John's surface for it is the editor).
- CDN script tags can be added to any section partial or to `sections/head.html`.
- Section order (which is also the on-page scroll order) is the `SECTION_ORDER` list in
  `build.py`.

`index.html` is a build artifact. Every line is generated by `build.py`. Manual edits will be
overwritten on next build.

## The Website Editor (`editor/`)

An installed desktop app on the family's kit (`universal-tools/desktop-apps/kit`): "FluxTech
Website Editor". John sees the site with its usual look, hovers a box of text, presses Edit,
types in the box in its own typography and saves (Save, Cmd-S; Cancel, Escape). Edit mode
takes every click inside the site, so links and the video lightbox stay still while editing;
the bar's Editing text button (Cmd-E) switches to Viewing, where the site behaves as on the
web. The Changes drawer lists every key whose rendered text differs from the published
`content.yaml` (at the checkout's upstream, `@{u}`), under its section's title (the text of
the key in the section's `data-text` slot; Header and Footer from the engine's
`UNTITLED_SECTIONS`), old and new, each with Revert; Claude publishes on request.

- **One renderer.** The engine (`editor/engine.py`, Python) renders every page it shows with
  `build.py`'s library functions from `content.yaml` as it is on disk: `render(content,
  template, fields=True)` wraps each text slot in `<ed-field data-key="...">` (laid out as
  `display: contents`); an attribute slot (a title's `data-text`) takes the value's plain
  text (`build.plain_text`: tags stripped) with quotes and ampersands escaped, so the 3D sides
  follow an edit after the save's re-render. The frame is a `srcdoc` document: the
  engine inlines fluxstyle's font faces, every `assets/images` file and the remote video poster
  as data: URLs (the app's content rules load nothing from other hosts).
- **The field registry** is `build.field_registry()`: each key with its kind (`text`) and
  where its slots sit.
- **A save** (`field.save {key, value}`) splices that key's entry into the text of
  `content.yaml` (`editor/content_file.py`; comments and every other key's bytes kept), parses
  the result and refuses it, writing nothing, unless that key holds the new value and every
  other key is unchanged; a value typed back to the published text takes the published entry
  byte for byte. A `FORBIDDEN_PHRASES` hit is refused in plain words in the page; a
  render equal to the current one writes nothing; then `content.yaml` and `index.html` are
  written (`build.build_site`) and every page gets `content.changed` and re-renders at the same
  scroll. `field.revert {key}` puts the key's published entry back, byte for byte.
- **Files**: `app.json` (name, the `full-access` permission, the engine, the feedback block),
  `index.html`, `main.js`, `style.css`, `engine.py`, `content_file.py`. Git-ignored: `dist/`
  (the build), the socket and log, `.frame.html` (the last frame), `.remote/` (the fetched
  poster) and `.tickets.json`.
- **Build and publish** from the main checkout (the build writes the engine's absolute folder
  into the app): `../../universal-tools/desktop-apps/kit/app build editor`, then the Artifact
  tool with `dist/publish.json`, as the kit's `docs/build-and-publish.md` says; the URL goes
  into `app.json`'s `artifact`. The outer page takes fluxstyle's brand tokens from the engine
  (`brand.tokens`) and the frame has them in the site's own `:root`. The Dock icon
  (`drawIcon` in `main.js`) is a website editor in general, with no site's brand: a browser
  window with one line of text outlined and a pencil, drawn whole at boot. Try it in a browser on the engine's HTTP door:
  `editor/engine.py --http 0 --port-file F --page editor/dist`.
- **Commands for agents**: `editor/engine.py call fields.list`, `call changes.list`,
  `call field.save key=K value=...`, `call field.revert key=K`.

## YAML Content Format

Content uses markdown-style inline formatting, converted to HTML by `build.py`:

| Markdown | HTML output |
|---|---|
| `**bold text**` | `<strong>bold text</strong>` |
| `*italic text*` | `<em>italic text</em>` |
| `==highlighted text==` | `<mark>highlighted text</mark>` |
| `[link text](url)` | `<a href="url">link text</a>` |
| `[link text](mailto:x)` | `<a href="mailto:x">link text</a>` |

Raw HTML (e.g., `<br />`, `<sub>`, `<sup>`) is allowed in YAML values when no markdown
equivalent exists. The build script passes these through unchanged.

Paragraphs within a single YAML value are separated by `\n\n`. The build script wraps each
paragraph in `<span class="p">...</span>`. These `.p` spans are styled by the stylesheet as
block-level paragraphs, so multi-paragraph values get consistent spacing, including inside
`.card` / `.feature-list`.

## HTML Structure & Navigation

The page is **one continuous scroll**, navigated by the header, the dot-nav and in-page
anchors described below. Each `sections/*.html` partial emits one
`<section id="…" class="section" tabindex="-1">`. Section `id`s (`home`, `problem`,
`solution`, `prototype`, `businessmodel`, `physicsengineering`, `market`, `team`, `status`) double
as the in-page anchor targets used by the navigation and the `[here](#…)` cross-links in copy.

The navigation system (all CSS in `head.html`, all JS in `closing.html`):

- **Sticky top header** with the FluxTech brand + eight section links. On mobile it collapses
  to a horizontally scrollable chip row (labels stay visible, no hamburger).
- **Scroll-spy** via one `IntersectionObserver` (`rootMargin: -45% 0 -45%`). The active
  section's links in the top nav and dot-nav get both `.active` and `aria-current="true"`.
- **Scroll progress bar**: native CSS `animation-timeline: scroll()` where supported, with a
  small JS `scaleX` fallback otherwise.
- **Side dot-nav**: fixed vertical column, one labelled `<a>` dot per section, desktop only
  (hidden at `max-width: 85em`, where it would overlap the content). Driven by the same
  observer.
- **Smooth scroll + focus management**: a delegated click handler on `a[href^="#"]` scrolls
  the target into view (respecting `prefers-reduced-motion`) and moves keyboard focus to the
  target section (`tabindex="-1"` + `focus({preventScroll:true})`). `scroll-margin-top` on
  every section keeps anchored tops clear of the sticky header.
- **"Next" affordance** at the foot of each section advances to the next one in scroll order.
- **Back-to-top** button, revealed once the hero scrolls out of view.

`text*` IDs are legacy Carrd numbering (`text15`, `text26`, …); business-model, status and
contract keys use semantic IDs (`text-bm-customer`, `text-status-now`, `text-heatmod`, …).
YAML keys match these element IDs.

## Reveal-on-scroll & motion

Motion is expressive but reduced-motion-safe. Base styles are fully visible with stable final
states; the hidden initial state for `.reveal` elements is declared **only** inside
`@media (prefers-reduced-motion: no-preference)` and scoped to `html.js`, so reduced-motion
**and** no-JS users always get a fully visible, non-animated page (no flash of hidden content).
Reveals fire once via `IntersectionObserver` (then unobserve) and animate only
`opacity`/`transform`. The `<html>` element gets a `.js` class from a tiny inline script in
`head.html` before first paint.

Screenshots of this page (`shot`): the built page's Google Fonts `<link>` cannot load from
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

The paper-wrinkle texture on every section moves like a fluid at its critical point. The
last script in `closing.html` runs one simulation for the page (a spectral Langevin model of
critical density fluctuations on a periodic grid, so a seamless tile; grid, cell size and
step rate are its `C4` constants), lights it like the still texture and paints it into a
`.paper-live` canvas in each section in view: as wide as the section and
`vh * (1 + 2 * OVERSCAN)` tall (vh the viewport height, never taller than the section), in
CSS pixels, centred on the visible part, with the pattern fixed to the document so it meets
itself across section borders. Each step repaints it; between steps a scroll repaints a
canvas only when its visible part comes within `RECENTRE` of a viewport of its edge. A
painted section carries `.paper-moving`, which hides its `.section::before`, the still SVG
texture. Its two tunables: strength is `--paper-strength` on `:root` in `head.html` (the
shown strength as a multiple of the designed texture, the SVG at opacity 0.1; shared with
the still fallback), speed is `PAPER_SPEED` at the top of that script. Its cost guards: the
simulation is built only when a section is first in view with the tab visible; it stops
while the tab is hidden or no section is in view; and when the step plus paint time of its
first `MEASURE_STEPS` steps averages over `BUDGET_MS` (or their sum passes the whole
window's budget earlier) it returns to the still texture for the visit and releases its
listeners and memory (the outcome is written to `data-paper` on `<html>`). Reduced-motion
and no-JS visitors get the still texture at the same strength.

Either layer integrates the visitor's scrolling within its section: its opacity is the
section's `--paper-alpha`, the one mapping of the `--paper` custom property, which the
`closing.html` integrator raises by `0.8 × Σ|Δp|` (p = the section's scroll-through
progress, so one full pass lands on the shown strength, and scrolling back over the
section saturates a fifth deeper) from a rest value of 12 % of the shown strength.
Reduced-motion and no-JS visitors get the shown strength, static.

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

## Conventions

- Fonts: Poppins (headings, gradient text, nav, numbers) and Source Code Pro (body).
- Brand palette and type tokens come from `fluxstyle` (`brand/tokens.css`), injected into
  `head.html`'s `<style>` at build time as the brand `:root`, never hand-typed here. The
  blue-to-lime `--grad` gradient, the solid teal and green accents, ink, highlight, and the
  Poppins/Source Code Pro stacks all live there; this repo adds only site-layout tokens and
  the `var(--c-*)` references that use them.
- The flow fill lies between any veil and `var(--grad)` on the hero line (face and
  sides), the section-heading faces, `.btn--primary`, `.step__num`, `.video-thumb__play`
  and the disc icons: a box as `background: var(--flow-fill), var(--grad)`, lettering as
  `var(--flow-image)` in its `background-image` list with `var(--flow-fill-size)` and
  `var(--flow-repeat)` in the size and repeat lists (the size list is required). The
  scroll-progress bar, the active nav underline and the dot-nav dots stay the plain
  `var(--grad)`. `head.html` names no grain: a new flow element uses the aliases.
- The icon `<img>` URLs carry a cache tag (`?v=...`), changed whenever the icons are redrawn.
- Section headings (`.h-section`) and the hero tagline are 3D blocks: the text sits in a
  `.face` span with the `background-clip:text` gradient fill under a per-line sheen that is
  neutral at the seam between lines (so a descender crossing it takes no strip of the next
  line's highlight). A section title's sides are its `::before`, two fading `text-shadow`
  steps drawn from a `data-text` copy of the same content key (the build fills both), so a
  new section heading carries `data-text="{{key}}"` and the `.face` span or it renders flat.
  The hero line's sides are `.side` spans the hero script in `closing.html` (its own script
  block) inserts behind the face, each wrapping a span with the text of `data-text` that
  carries the gradient under a cold-dark veil; their count, still depth, veil range and curve
  are the `--side-*` custom properties on `.hero__tagline` in `head.html` (the script reads
  them and refuses a missing or malformed one), and the line leans back four degrees. The
  hero's depth carries a sound wave: while the line is in view, the tab visible and motion
  allowed, the stack reaches `--wave-peak` and each side is masked to where the wave's depth
  reaches it, thick at crests and thin at troughs, one profile for every wrapped line at the
  same x. Its tunables sit beside the `--side-*` ones: `--wave-peak` and `--wave-floor`
  (em), `--wave-length` and `--wave-speed` (em, em a second), `--wave-mode` (travelling or
  standing) and `--wave-edge` (the fade at each end of a layer's stretch). The values written
  every frame (`--wave-phase`, `--w`) are registered with `@property` as not inherited and
  written on the wrappers, so a frame restyles only the masks. `.is-wave` follows the motion
  setting and carries the masks, the wave depth and the fill on the inner spans;
  `.is-wave-running` follows whether the wave animates (in view, tab visible) and makes the
  filled spans composited layers, released when it stops. Layer k counts as reached once the
  depth passes k - 1/2 steps, so the outermost layer shows at the crest. Reduced-motion
  visitors get the still stack of `--side-depth`, the same pixels as before the wave; without
  the script the hero shows the face alone. Body text (`.prose`) uses
  Source Code Pro.
- All images live in `assets/images/` with descriptive kebab-case names. Every `<img>` carries
  explicit `width`/`height` (intrinsic pixels) so reveals and late media don't cause layout
  shift (CLS).
- **Logo**: three transparent SVGs single-sourced in `fluxstyle` and copied into
  `assets/images/` by `build.py` (`fluxstyle.logo_path()`); derived from one master lockup
  (gradient icon over wordmark):
  - `logo-fluxtech.svg`: full stacked lockup (copied in, not placed on the page at present).
  - `logo-fluxtech-icon.svg`: gradient icon only → **hero** mark, **header** mark, **Status**
    mark, **favicon**. The swirl is a cut-out, so it takes the colour behind it: the hero's
    dark band (`--hero-bg-rgb`) on the hero, white in the header.
  - `logo-fluxtech-wordmark.svg`: "FluxTech." as outlined black (`#1a1d21`) paths, Poppins
    SemiBold, no font dependency → **header** wordmark, and the **hero** wordmark turned
    white by a CSS filter (`.hero__logo-word`) on the dark band.

  The header brand is the icon + wordmark composed side by side via the `.brand` flex row (each
  sized independently: `.brand__icon`, `.brand__word`); the hero stacks the same two files
  (`.hero__logo`) the way the master lockup stacks them. The wordmark is intentionally **black**,
  not the page's teal-green gradient. All three share one coordinate space (`userSpaceOnUse`
  gradient), so if the mark changes, re-crop the variants from the master with their bounding
  boxes rather than editing each by hand.
- One shared YouTube lightbox lives in `sections/closing.html`. Any `[data-open-video]`
  trigger carries its own `data-video-id`; the JS reads that id from the clicked trigger
  and builds the `youtube-nocookie` embed URL, so a single code path drives every video.
  Current triggers: the hero's "Watch the pitch" button (id `6mLoOKX7IhY`) and the
  Prototype section thumbnail (id `Zs-HCMfXJaA`).

## What to Preserve

- The `content.yaml` → `build.py` → `index.html` pipeline (YAML source of truth, `{{key}}`
  placeholder injection, `SECTION_ORDER`, key-validation). Keep markdown conversion and the
  `.p` paragraph wrapping working.
- The **Status** section states where the company stands now and how to get in touch; it
  carries no funding ask, no round figure, no amount and no grant arithmetic (the Funding
  repo's posture is the source: `Funding/company/fluxtech-shared/SKILL.md`, Funding
  Posture). It never says "not raising": John's choice is to let the dated progress
  ledger speak, with the WIPANO grant as one of its dated lines.
- The eight content sections + hero, all copy, the IEA chart, headshots, partner logos, icons,
  the heat-modulation diagram, and external links.
- The navigation system and reveal/motion behaviour described above. If you add a section,
  update `SECTION_ORDER`, add the matching links to the top nav **and** the dot-nav in
  `head.html`, and add it to the `SECTION_IDS` array in the `closing.html` scroll-spy JS.
- The brand identity: Poppins gradient headings, Source Code Pro body, the palette above.

## Shared rules

@../../fluxtech-meta/rules/category/consumer.md
