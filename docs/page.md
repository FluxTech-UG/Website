# The page: sections, navigation, motion, conventions

Every rule here binds any edit under `sections/` or `assets/images/`: markup, CSS, page JS,
images, a new section.

## Architecture

```
flux-tech.de/
├── CLAUDE.md              # The overview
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
├── editor/                # The website editor, John's desktop app for the text
├── .gitignore             # The icon pages (assets/images/*.png.html), index.shot.html, __pycache__/
└── assets/
    └── images/            # Logo, headshots, IEA chart, partner logos, icons, diagrams
```

`sections/*.html` are HTML partials with text replaced by `{{key}}` placeholders. They
contain all CSS, JS, layout, and image references. `build.py` concatenates them in a defined
order (`SECTION_ORDER` list in `build.py`) to form the full template, then performs
placeholder replacement from `content.yaml`.

- To edit a section's structure or styling, edit `sections/<name>.html` (markup) and the
  inline `<style>` in `sections/head.html` (CSS).
- CDN script tags can be added to any section partial or to `sections/head.html`.
- Section order (which is also the on-page scroll order) is the `SECTION_ORDER` list in
  `build.py`.
- If you add a section, update `SECTION_ORDER`, add the matching links to the top nav **and**
  the dot-nav in `head.html`, and add it to the `SECTION_IDS` array in the `closing.html`
  scroll-spy JS.

## HTML Structure & Navigation

The page is **one continuous scroll**, navigated by the header, the dot-nav and in-page
anchors described below. Each `sections/*.html` partial emits one
`<section id="…" class="section" tabindex="-1">`. Section `id`s (`home`, `problem`,
`solution`, `prototype`, `businessmodel`, `physicsengineering`, `market`, `team`, `status`) double
as the in-page anchor targets used by the navigation and the `[here](#…)` cross-links in copy.
Element IDs match the YAML keys (`docs/content.md`, "Keys").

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

## Reveal-on-scroll & motion

Motion is expressive but reduced-motion-safe. Base styles are fully visible with stable final
states; the hidden initial state for `.reveal` elements is declared **only** inside
`@media (prefers-reduced-motion: no-preference)` and scoped to `html.js`, so reduced-motion
**and** no-JS users always get a fully visible, non-animated page (no flash of hidden content).
Reveals fire once via `IntersectionObserver` (then unobserve) and animate only
`opacity`/`transform`. The `<html>` element gets a `.js` class from a tiny inline script in
`head.html` before first paint. A screenshot of the page: `docs/build.md`, "Screenshots of the
page".

### Paper wrinkle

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

## Conventions

- Fonts: Poppins (headings, gradient text, nav, numbers) and Source Code Pro (body).
- Brand palette and type tokens come from `fluxstyle` (`fluxstyle/fluxstyle/brand/tokens.css`),
  injected into `head.html`'s `<style>` at build time as the brand `:root`, never hand-typed
  here. The blue-to-lime `--grad` gradient, the solid teal and green accents, ink, highlight,
  and the Poppins/Source Code Pro stacks all live there; this repo adds only site-layout
  tokens and the `var(--c-*)` references that use them.
- The flow fill lies between any veil and `var(--grad)` on the hero line (face and
  sides), the section-heading faces, `.btn--primary`, `.step__num`, `.video-thumb__play`
  and the disc icons: a box as `background: var(--flow-fill), var(--grad)`, lettering as
  `var(--flow-image)` in its `background-image` list with `var(--flow-fill-size)` and
  `var(--flow-repeat)` in the size and repeat lists (the size list is required). The
  scroll-progress bar, the active nav underline and the dot-nav dots stay the plain
  `var(--grad)`. `head.html` names no grain: a new flow element uses the aliases.
- The icon `<img>` URLs carry a cache tag (`?v=...`), changed whenever the icons are redrawn.
- All images live in `assets/images/` with descriptive kebab-case names. Every `<img>` carries
  explicit `width`/`height` (intrinsic pixels) so reveals and late media don't cause layout
  shift (CLS).
- One shared YouTube lightbox lives in `sections/closing.html`. Any `[data-open-video]`
  trigger carries its own `data-video-id`; the JS reads that id from the clicked trigger
  and builds the `youtube-nocookie` embed URL, so a single code path drives every video.
  Current triggers: the hero's "Watch the pitch" button (id `6mLoOKX7IhY`) and the
  Prototype section thumbnail (id `Zs-HCMfXJaA`).

### Headings and the hero line

Section headings (`.h-section`) and the hero tagline are 3D blocks: the text sits in a
`.face` span with the `background-clip:text` gradient fill under a per-line sheen that is
neutral at the seam between lines (so a descender crossing it takes no strip of the next
line's highlight). A section title's sides are its `::before`, two fading `text-shadow`
steps drawn from a `data-text` copy of the same content key (the build fills both), so a
new section heading carries `data-text="{{key}}"` and the `.face` span or it renders flat.
Body text (`.prose`) uses Source Code Pro.

The hero line's sides are `.side` spans the hero script in `closing.html` (its own script
block) inserts behind the face, each wrapping a span with the text of `data-text` that
carries the gradient under a cold-dark veil; their count, still depth, veil range and curve
are the `--side-*` custom properties on `.hero__tagline` in `head.html` (the script reads
them and refuses a missing or malformed one), and the line leans back four degrees.

The hero's depth carries a sound wave: while the line is in view, the tab visible and motion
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
the script the hero shows the face alone.

### Logo

Three transparent SVGs single-sourced in `fluxstyle` and copied into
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
