"""Diary text in the forms agents can write. It is always stored as the editor's HTML."""

import html
import re

from markdown_it import MarkdownIt
from markdownify import MarkdownConverter

from .diary import clean

FORMATS = ("markdown", "html", "plain")
_markdown = MarkdownIt("commonmark", {"html": True, "breaks": True}).enable("strikethrough")


class _Converter(MarkdownConverter):
    def convert_u(self, element, text, parent_tags):
        return f"<u>{text}</u>" if text else ""  # Markdown has no underline.


def to_html(text, form):
    if form == "plain":
        parts = re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip())
        text = "".join(f"<p>{html.escape(part, quote=False).replace(chr(10), '<br>')}</p>" for part in parts if part.strip())
    elif form == "markdown":
        text = re.sub(r">\n+<", "><", _markdown.render(text)).replace("<br />\n", "<br>").strip()
    # The editor has two sizes of heading.
    text = re.sub(r"(</?)h1\b", r"\1h2", text)
    text = re.sub(r"(</?)h[456]\b", r"\1h3", text)
    return clean(text)


def to_markdown(text):
    return _Converter(heading_style="ATX", bullets="-").convert(text).strip()


def to_plain(text):
    text = re.sub(r"<br>|</(p|h2|h3|li|blockquote|pre)>", "\n", text)
    return re.sub(r"\n\s*\n+", "\n", html.unescape(re.sub(r"<[^>]+>", "", text))).strip()
