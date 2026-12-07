# YAML Content Format (`content.yaml`)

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

## Keys

`text*` IDs are legacy Carrd numbering (`text15`, `text26`, …); business-model, status and
contract keys use semantic IDs (`text-bm-customer`, `text-status-now`, `text-heatmod`, …).
YAML keys match these element IDs.
