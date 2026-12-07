# Website

The site's text is changed in the FluxTech Website Editor, an installed desktop app (`editor/`): hover a box of text, press Edit, type, Save. Each save lands in `content.yaml` and a rebuilt `index.html` on this Mac; Claude publishes them on request.

`python3 build.py` builds `index.html`; an icon PNG is drawn again (its shot line printed and the build stopped before `index.html`) while it is missing or its page `assets/images/<icon>.png.html` is newer than it.
