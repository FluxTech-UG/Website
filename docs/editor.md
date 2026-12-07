# The Website Editor (`editor/`)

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
  tool with `publish.json` in the build folder `dist`, as the kit's
  `universal-tools/desktop-apps/kit/docs/build-and-publish.md` says; the URL goes
  into `app.json`'s `artifact`. The outer page takes fluxstyle's brand tokens from the engine
  (`brand.tokens`) and the frame has them in the site's own `:root`. The Dock icon
  (`drawIcon` in `main.js`) is a website editor in general, with no site's brand: a browser
  window with one line of text outlined and a pencil, drawn whole at boot. Try it in a browser on the engine's HTTP door:
  `python3 editor/engine.py --http 0 --port-file F --page editor/dist`.
- **Commands for agents**, each after `python3 editor/engine.py`: `call fields.list`, `call changes.list`,
  `call field.save key=K value=...`, `call field.revert key=K`.
