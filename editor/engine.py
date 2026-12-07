"""The website editor's engine: the site as the editor's frame shows it.

The frame is the built site with three adaptations for the app window, nothing else
changed: the Google Fonts <link> becomes fluxstyle's inline @font-face rules (the same
families and weights as data: URLs, so the faces load under the app's content rules and
in `shot`); every `assets/images/...` reference becomes a data: URL (the frame is a
srcdoc document, which has no folder to resolve a relative path against); and every
remote <img> (the video poster) is fetched once and inlined the same way, since the
app's content rules load no image from another host. A remote image that cannot be
fetched is named in the reply's `faults`, which the page says.
"""

import base64
import hashlib
import mimetypes
import os
import re
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

KIT = os.environ.get("FLUXTECH_KIT")                  # the variable wins when set
if KIT is None:
    KIT = os.path.expanduser("~/Desktop/FluxTech/universal-tools/desktop-apps/kit")   # the one default, private repos
if not KIT or not os.path.isfile(os.path.join(KIT, "engine_door.py")):
    sys.exit(f"the app kit is not at {KIT!r}: set FLUXTECH_KIT to universal-tools/desktop-apps/kit")
sys.path.insert(0, KIT)
sys.path.insert(0, REPO)
from engine_door import serve, File, CallError, ticket_commands  # noqa: E402

import fluxstyle  # noqa: E402
import build  # noqa: E402

FRAME_HTML = os.path.join(HERE, ".frame.html")       # git-ignored: the last frame the page was given
REMOTE_CACHE = os.path.join(HERE, ".remote")         # git-ignored: remote images, fetched once
REMOTE_TIMEOUT_S = 15
IMAGE_REF = re.compile(r"""assets/images/([A-Za-z0-9._-]+)(\?[^"')\s]*)?""")
REMOTE_IMG = re.compile(r'(<img\b[^>]*?\bsrc=")(https://[^"]+)(")')


def data_url(path):
    kind = mimetypes.guess_type(path)[0]
    if not kind:
        raise CallError("internal", f"no media type for {path}")
    with open(path, "rb") as f:
        return f"data:{kind};base64,{base64.b64encode(f.read()).decode('ascii')}"


def frame_of(html):
    """The site HTML as the frame shows it: web fonts inline, images as data: URLs."""
    html, n = build.WEB_FONT_LINK.subn(
        lambda m: "<style>\n" + fluxstyle.font_face_css() + "\n</style>\n", html)
    if n != 1:
        raise CallError("internal", f"the built page holds {n} Google Fonts links, expected 1")
    cache = {}

    def inline(m):
        name = m.group(1)
        if name not in cache:
            path = os.path.join(build.IMAGES_DIR, name)
            if not os.path.isfile(path):
                raise CallError("missing", f"the page names assets/images/{name}, which is not there")
            cache[name] = data_url(path)
        return cache[name]

    html = IMAGE_REF.sub(inline, html)
    faults = []

    def remote(m):
        try:
            return m.group(1) + remote_data_url(m.group(2)) + m.group(3)
        except OSError as e:
            faults.append(f"the image {m.group(2)} could not be fetched ({e})")
            return m.group(0)

    return REMOTE_IMG.sub(remote, html), faults


def remote_data_url(url):
    """A remote image (the video poster) as a data: URL, fetched once into REMOTE_CACHE:
    the app's frame loads no image from another host."""
    path = os.path.join(REMOTE_CACHE, hashlib.sha256(url.encode()).hexdigest()[:16]
                        + os.path.splitext(urllib.parse.urlsplit(url).path)[1])
    if not os.path.isfile(path):
        with urllib.request.urlopen(url, timeout=REMOTE_TIMEOUT_S) as r:
            body = r.read()
        os.makedirs(REMOTE_CACHE, exist_ok=True)
        with open(path + ".part", "wb") as f:
            f.write(body)
        os.replace(path + ".part", path)
    return data_url(path)


def site_frame(args, ctx):
    with open(build.INDEX_HTML, encoding="utf-8") as f:
        html, faults = frame_of(f.read())
    with open(FRAME_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    return {"frame": File(FRAME_HTML, "text/html"), "faults": faults}


TABLE = {
    "site.frame": {"run": site_frame, "summary": "The built site as the editor's frame shows it (a file)",
                   "args": {}, "mutates": False},
    **ticket_commands(store=os.path.join(HERE, ".tickets.json"), app="website-editor", project=REPO),
}

if __name__ == "__main__":
    serve(TABLE)
