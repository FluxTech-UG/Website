"""content.yaml as text: one key's entry found and replaced, every other byte kept.

A save never re-dumps the file: it splices the key's entry (from its key to the last
line of its value) and leaves the comments, the order and the formatting of every
other key as they are. The editor's engine then parses the result and refuses it unless
exactly that key changed (engine.py, `apply`).
"""

import json

import yaml


class SpliceError(Exception):
    """The file's shape is not one this splice reads: a top-level mapping of strings."""


def entries(text):
    """{key: (start, end, style)} for every top-level entry: text[start:end] runs from the
    key to the end of its value's last line (no newline), style is the value's YAML style
    ('|' for a literal block, '"' for double-quoted, None plain, ...)."""
    root = yaml.compose(text)
    if not isinstance(root, yaml.MappingNode):
        raise SpliceError("content.yaml is not a mapping of keys to texts")
    found = {}
    for k, v in root.value:
        if not isinstance(v, yaml.ScalarNode):
            raise SpliceError(f"{k.value} holds a {v.tag}, not a text")
        start, end = k.start_mark.index, v.end_mark.index
        if v.style in ("|", ">"):
            # a block's end mark lies past its trailing blank lines (and any comment after
            # them): the entry ends at its last indented line
            lines = text[start:end].split("\n")
            keep = [lines[0]]
            for line in lines[1:]:
                if line and not line.startswith(" "):
                    break
                keep.append(line)
            while len(keep) > 1 and not keep[-1].strip():
                keep.pop()
            end = start + len("\n".join(keep))
        found[k.value] = (start, end, v.style)
    return found


def stored(value, style):
    """What the file holds once `value` (the editor's text: no trailing newline) is
    written in `style`: a literal block keeps one final newline (its clip chomping)."""
    return value + "\n" if style == "|" else value


def emit(key, value, style):
    """The entry text for `key`: a literal block when the entry was one or the value spans
    lines, else a double-quoted scalar. Answers (text, style)."""
    if style == "|" or "\n" in value:
        lines = value.split("\n")
        # YAML reads a block's indent from its first non-empty line: one that starts with
        # a space needs the indent written out
        first = next(line for line in lines if line)
        head = f"{key}: |2" if first.startswith(" ") else f"{key}: |"
        return "\n".join([head] + [("  " + line) if line else "" for line in lines]), "|"
    return f"{key}: {json.dumps(value, ensure_ascii=False)}", '"'


def splice(text, key, value):
    """The file text with `key`'s entry replaced by `value` written in its own style."""
    spans = entries(text)
    if key not in spans:
        raise SpliceError(f"content.yaml has no key {key}")
    start, end, style = spans[key]
    entry, style = emit(key, value, style)
    return text[:start] + entry + text[end:], stored(value, style)


def splice_entry(text, key, entry_of):
    """The file text with `key`'s entry replaced by the entry of the same key in another
    version of the file (`entry_of`, a revert to the published text): its bytes as they are."""
    spans, other = entries(text), entries(entry_of)
    if key not in spans or key not in other:
        raise SpliceError(f"{key} is not in both versions of content.yaml")
    start, end, _ = spans[key]
    o_start, o_end, _ = other[key]
    return text[:start] + entry_of[o_start:o_end] + text[end:]
