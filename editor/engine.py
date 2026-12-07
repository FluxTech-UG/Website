"""The website editor's engine: the site as the editor shows it, and the saves of its text.

Every page the editor shows is rendered by build.py's own functions from content.yaml as
it is on disk at the call (build.render; with edit, each text field wrapped in its
<ed-field data-key> marker), then adapted for the app window in four ways: the Google
Fonts <link> becomes fluxstyle's inline @font-face rules (the same families and weights as
data: URLs, so the faces load under the app's content rules and in `shot`), followed by
FIELD_CSS, which lays the field marker out as if it were not there; every `assets/images/...` reference becomes a data: URL (the frame is a
srcdoc document, which has no folder to resolve a relative path against); and every
remote <img> (the video poster) is fetched once and inlined the same way, since the app's
content rules load no image from another host. A remote image that cannot be fetched is
named in the reply's `faults`, which the page says.

A save (`field.save`, `field.revert`) is `apply`: the new file text is made in memory
(content_file splices that one key's entry; a value typed back to the published text
takes the published entry byte for byte, as a revert does), parsed and refused unless that key holds
the new value and every other key is unchanged; then the forbidden phrases, then an
unchanged render writes nothing; then content.yaml and index.html are written
(build.build_site) and `content.changed` is sent to every page.
"""

import base64
import hashlib
import mimetypes
import os
import re
import subprocess
import sys
import threading
import urllib.parse
import urllib.request

import yaml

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
import content_file  # noqa: E402

CONTENT_YAML = os.path.join(REPO, "content.yaml")
FRAME_HTML = os.path.join(HERE, ".frame.html")       # git-ignored: the last frame the page was given
REMOTE_CACHE = os.path.join(HERE, ".remote")         # git-ignored: remote images, fetched once
REMOTE_TIMEOUT_S = 15
IMAGE_REF = re.compile(r"""assets/images/([A-Za-z0-9._-]+)(\?[^"')\s]*)?""")
REMOTE_IMG = re.compile(r'(<img\b[^>]*?\bsrc=")(https://[^"]+)(")')
# The field marker lays out as if it were not there; the editor's own looks are the page's.
FIELD_CSS = f"<style>{build.FIELD_TAG} {{ display: contents; }}</style>\n"
SAVING = threading.Lock()
# The page's two parts that carry no section title (no data-text slot): their names in the
# changes drawer. A section with neither a title nor a name here is refused.
UNTITLED_SECTIONS = {"head": "Header", "closing": "Footer"}


# ---- the frame

def data_url(path):
    kind = mimetypes.guess_type(path)[0]
    if not kind:
        raise CallError("internal", f"no media type for {path}")
    with open(path, "rb") as f:
        return f"data:{kind};base64,{base64.b64encode(f.read()).decode('ascii')}"


def frame_of(html):
    """The site HTML as the frame shows it: web fonts inline, images as data: URLs.
    Answers (html, faults)."""
    html, n = build.WEB_FONT_LINK.subn(
        lambda m: "<style>\n" + fluxstyle.font_face_css() + "\n</style>\n" + FIELD_CSS, html)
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


# ---- content.yaml

def read_content():
    """(text, parsed, sha) of content.yaml as it is on disk now."""
    with open(CONTENT_YAML, encoding="utf-8") as f:
        text = f.read()
    return text, parse(text), sha_of(text)


def sha_of(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def parse(text):
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise CallError("bad_content", f"content.yaml does not parse: {e}")
    if not isinstance(data, dict) or not all(isinstance(v, str) for v in data.values()):
        raise CallError("bad_content", "content.yaml is not a mapping of keys to texts")
    return data


def template():
    return build.inject_brand(build.load_template())


def shown(value):
    """A stored value as the editor shows it: a literal block's final newline dropped."""
    return value.rstrip("\n")


def published():
    """(ref, text) of content.yaml at the checkout's upstream, the published site."""
    def git(*a):
        r = subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True)
        if r.returncode:
            raise CallError("no_published", f"git {' '.join(a)} failed: {r.stderr.strip()}")
        return r.stdout
    ref = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}").strip()
    return ref, git("show", f"{ref}:content.yaml")


def apply(ctx, key, new_text, expected):
    """Write new_text as content.yaml if it changes exactly `key`, to `expected`, and the
    site it renders differs; then rebuild index.html. Called under SAVING."""
    old_text, old, _ = read_content()
    new = parse(new_text)
    others = sorted(k for k in set(new) | set(old) if k != key and new.get(k) != old.get(k))
    if others:
        raise CallError("splice_refused", f"the save of {key} would also change {others}; "
                        "nothing was written")
    if new.get(key) != expected:
        raise CallError("splice_refused", f"the text for {key} would read back from content.yaml "
                        f"as {new.get(key)!r}, not as typed ({expected!r}); nothing was written")
    tpl = template()
    try:
        build.validate(new, tpl)
    except build.ForbiddenPhrase as e:
        words = ", ".join(f'"{phrase}"' for _, phrase in e.hits)
        raise CallError("forbidden_phrase", f"The words {words} cannot go on the site until the patent "
                        "application is filed. Nothing was saved.", {"hits": e.hits})
    except build.BuildError as e:
        raise CallError("build_refused", str(e))
    if build.render(new, tpl) == build.render(old, tpl):
        return {"changed": False, "sha": sha_of(old_text)}
    owed = build.owed_icons()
    if owed:
        raise CallError("icons_owed", f"the icons {owed} are to be drawn first (python3 build.py in a "
                        "Claude session); nothing was written")
    build.write_text(CONTENT_YAML, new_text)
    jobs, _ = build.build_site(new, tpl)
    if jobs:
        raise CallError("internal", "content.yaml was written but index.html was not: icons became owed")
    sha = sha_of(new_text)
    ctx.emit("content.changed", {"key": key, "sha": sha})
    return {"changed": True, "sha": sha}


# ---- commands

def site_frame(args, ctx):
    _, content, sha = read_content()
    tpl = template()
    try:
        build.validate(content, tpl)
        html = build.render(content, tpl, fields=bool(args.get("edit")))
    except build.BuildError as e:
        raise CallError("build_refused", str(e))
    html, faults = frame_of(html)
    build.write_text(FRAME_HTML, html)
    return {"frame": File(FRAME_HTML, "text/html"), "faults": faults, "sha": sha}


def fields_list(args, ctx):
    _, content, sha = read_content()
    try:
        build.validate(content, template())
        registry = build.field_registry()
    except build.BuildError as e:
        raise CallError("build_refused", str(e))
    return {"sha": sha, "fields": [dict(f, value=shown(content[k])) for k, f in registry.items()]}


def field_save(args, ctx):
    key, value = args["key"], args["value"].replace("\r\n", "\n").rstrip()
    if not value:
        raise CallError("bad_args", f"{key} cannot be empty: a box with no text would vanish from the site")
    _, pub_text = published()
    pub = parse(pub_text)
    with SAVING:
        text, content, _ = read_content()
        if key not in content:
            raise CallError("missing", f"content.yaml has no key {key}")
        try:
            if key in pub and shown(pub[key]) == value:
                new_text, expected = content_file.splice_entry(text, key, pub_text), pub[key]
            else:
                new_text, expected = content_file.splice(text, key, value)
        except content_file.SpliceError as e:
            raise CallError("splice_refused", str(e))
        return apply(ctx, key, new_text, expected)


def field_revert(args, ctx):
    key = args["key"]
    ref, pub_text = published()
    with SAVING:
        text, content, _ = read_content()
        pub = parse(pub_text)
        if key not in pub or key not in content:
            raise CallError("missing", f"{key} is not in both the published and the current content.yaml")
        try:
            new_text = content_file.splice_entry(text, key, pub_text)
        except content_file.SpliceError as e:
            raise CallError("splice_refused", str(e))
        return apply(ctx, key, new_text, pub[key])


def section_titles(registry, content):
    """{section: the name the changes drawer shows}: the plain text of the key in the
    section's data-text slot (its title), else its UNTITLED_SECTIONS name."""
    titles = {}
    for name in build.SECTION_ORDER:
        keys = [k for k, f in registry.items()
                if any(w["section"] == name and w["context"] == "data-text" for w in f["where"])]
        if len(keys) > 1:
            raise CallError("internal", f"the section {name} holds {len(keys)} titles (data-text slots): {keys}")
        if keys:
            titles[name] = build.plain_text(content[keys[0]])
        elif name in UNTITLED_SECTIONS:
            titles[name] = UNTITLED_SECTIONS[name]
        else:
            raise CallError("internal", f"the section {name} has no title (data-text slot) and no name "
                            "in UNTITLED_SECTIONS")
    return titles


def changes_list(args, ctx):
    ref, pub_text = published()
    pub = parse(pub_text)
    _, content, sha = read_content()
    try:
        build.validate(content, template())
        registry = build.field_registry()
    except build.BuildError as e:
        raise CallError("build_refused", str(e))
    titles = section_titles(registry, content)

    def where(k):
        if k not in registry:
            return "Not on the page"
        return titles[registry[k]["where"][0]["section"]]

    def differs(k):
        if k not in pub or k not in content:
            return True
        return build.process_value(pub[k]) != build.process_value(content[k])

    items = [{"key": k, "where": where(k), "published": shown(pub[k]) if k in pub else None,
              "current": shown(content[k]) if k in content else None}
             for k in list(content) + [k for k in pub if k not in content] if differs(k)]
    return {"ref": ref, "sha": sha, "items": items}


def brand_tokens(args, ctx):
    angle, stops = fluxstyle.gradient_stops()
    return {"css": fluxstyle.brand_css(), "grad": {"angle": angle, "stops": [list(s) for s in stops]}}


TABLE = {
    "site.frame": {"run": site_frame, "summary": "The site rendered from content.yaml as the frame shows it "
                   "(a file); edit: with the field markers", "args": {"edit": "boolean?"}, "mutates": False},
    "fields.list": {"run": fields_list, "summary": "Every text field: key, kind, where its slots sit, its raw value",
                    "args": {}, "mutates": False},
    "field.save": {"run": field_save, "summary": "Save one field's raw text into content.yaml and rebuild "
                   "index.html", "args": {"key": "string", "value": "string"}, "mutates": True},
    "field.revert": {"run": field_revert, "summary": "Put one field back to its published text (content.yaml "
                     "at the upstream)", "args": {"key": "string"}, "mutates": True},
    "changes.list": {"run": changes_list, "summary": "Every key whose rendered text differs from the "
                     "published content.yaml (at the upstream), with the title of its section",
                     "args": {}, "mutates": False},
    "brand.tokens": {"run": brand_tokens, "summary": "fluxstyle's brand :root tokens (CSS) and the --grad "
                     "stops, for the editor's own page", "args": {}, "mutates": False},
    **ticket_commands(store=os.path.join(HERE, ".tickets.json"), app="website-editor", project=REPO),
}

if __name__ == "__main__":
    serve(TABLE)
