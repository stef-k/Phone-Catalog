"""Render the packaged guides into a browser-readable manual at build time."""
import re
from pathlib import Path
from posixpath import dirname, join, normpath
from urllib.parse import unquote

from jinja2 import Environment
from markdown_it import MarkdownIt

PAGES = {
    "docs/guide.el.md": "el",
    "docs/guide.md": "en",
    "UPGRADE.md": "upgrade",
    "migration/README.md": "access",
}
LANGUAGES = {"Ελληνικά": "el", "English": "en"}


def _link(source, href, language):
    """Keep guide links inside the manual and rebase remaining file links."""
    if href.startswith(("https://", "http://")):
        return href
    file, _, section = href.partition("#")
    path = normpath(join(dirname(source), file)) if file else source
    if path in ("LICENSE", "settings.example.toml"):
        return path
    target = PAGES[path]
    if section:
        return f"#{target}-{unquote(section)}"
    if target in ("upgrade", "access"):
        target += "-" + language
    return "#" + target


def _page(package, source, key):
    parser = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = parser.parse((package / source).read_text(encoding="utf-8"))
    topics = []
    language = "en" if key == "en" else "el"
    for index, token in enumerate(tokens):
        if token.type == "heading_open" and token.tag in ("h2", "h3"):
            title = tokens[index + 1].content
            # Mirror the plain Markdown headings and scope IDs to the source file.
            slug = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
            if title in LANGUAGES:
                language = LANGUAGES[title]
                slug = language
            anchor = f"{key}-{slug}"
            token.attrSet("id", anchor)
            topics.append((anchor, title, language))
        if token.nesting == 1 and token.level == 0:
            token.attrSet("lang", language)
        for child in token.children or ():
            if child.type == "link_open":
                child.attrSet("href", _link(source, child.attrGet("href"), language))
    return key, topics, parser.renderer.render(tokens, parser.options, {})


def write_help(package: Path):
    """Create Help.html alongside the original guides in a staged Windows package."""
    template = Path(__file__).with_name("help.html").read_text(encoding="utf-8")
    pages = [_page(package, source, key) for source, key in PAGES.items()]
    html = Environment(autoescape=True).from_string(template).render(pages=pages)
    (package / "Help.html").write_text(html, encoding="utf-8")
