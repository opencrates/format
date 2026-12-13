"""Site chrome: what every page of a crate shares around its own content, so a visitor always knows where they are.

- a favicon: the crate's mark (its theme's "mark", an icon on the 24px grid) in white on its accent;
- the page's description, canonical address and link preview (Open Graph), unless the page already has them;
- the site bar: a thin bar at the very top with "Open Crates" (back to the hub), the crate's name and its pages
  (for kids, the crate guide, the build guide, the design system), the current one marked.

    site = Site(name="Skywave", url="https://opencrates.org/skywave/", description=pitch,
                links=[("For kids", "index.html"), ("Crate guide", "crate.html"), ("Build guide", "guide/")])
    page = design.with_design(page, theme, site=site, rel="crate.html")
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from html import escape
from urllib.parse import quote

from .icons import PATHS

HUB = "https://opencrates.org/"
SVG = "http://www.w3.org/2000/svg"
SHAPES = {"path", "circle", "rect", "line", "polyline", "polygon", "ellipse", "g"}
SHAPE_ATTRS = {"d", "cx", "cy", "r", "rx", "ry", "x", "y", "width", "height", "x1", "y1", "x2", "y2", "points", "fill",
               "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "transform", "opacity"}
SAFE_VALUE = re.compile(r"[A-Za-z0-9#.,\- ()]*")


@dataclass
class Site:
    name: str                                   # the crate's name, as the bar shows it
    url: str                                    # where the crate's site lives, ending in /
    description: str = ""                       # one or two sentences, for search results and link previews
    links: list = field(default_factory=list)   # (label, path inside the site) for each page the bar lists
    home: str = HUB                             # the Open Crates hub
    bar: bool = True                            # the hub has its own header, so it turns the bar off
    favicon: str | None = None                  # an icon address of the page's own, instead of the generated one


def _parse_mark(mark: str) -> ET.Element:
    """The mark as an SVG tree, or ValueError: only shape elements, only shape attributes, plain values."""
    if not isinstance(mark, str) or not mark.strip():
        raise ValueError("theme: mark should be SVG shapes on a 24px grid, like <path d=\"M4 12h16\"/>")
    try:
        root = ET.fromstring(f'<svg xmlns="{SVG}">{mark}</svg>')
    except ET.ParseError as x:
        raise ValueError(f"theme: mark isn't well-formed SVG ({x})") from None
    if (root.text or "").strip():
        raise ValueError("theme: mark may only hold shapes, not text")
    for el in root.iter():
        if el is root:
            continue
        tag = el.tag.removeprefix("{" + SVG + "}")
        if tag not in SHAPES or (el.text or "").strip() or (el.tail or "").strip():
            raise ValueError("theme: mark may only hold path, circle, rect, line, polyline, polygon, ellipse and g, "
                             "with no text, scripts or links")
        for k, v in el.attrib.items():
            if k not in SHAPE_ATTRS or not SAFE_VALUE.fullmatch(v) or "url" in v.lower():
                raise ValueError(f"theme: mark attribute {k}={v!r} isn't allowed (shapes, sizes, fill and stroke only)")
    return root


def mark_problems(mark: str) -> list[str]:
    """A theme's mark is drawn into every page, so it may only hold SVG shapes with plain shape attributes."""
    try:
        _parse_mark(mark)
    except ValueError as x:
        return [str(x)]
    return []


def clean_mark(mark: str) -> str:
    """The mark rebuilt from its parsed tree, so only what was checked reaches a page."""
    root = _parse_mark(mark)
    ET.register_namespace("", SVG)
    out = []
    for child in root:
        text = ET.tostring(child, encoding="unicode", short_empty_elements=True)
        out.append(text.replace(f' xmlns="{SVG}"', "").replace(f'xmlns:ns0="{SVG}"', "").replace("ns0:", ""))
    return "".join(out)


def mark_svg(mark: str, size: int = 20, cls: str = "oc-mark") -> str:
    return (f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{mark}</svg>')


def favicon(mark: str, color: str) -> str:
    """A data: URL for an SVG favicon: the mark in white on a rounded square of the crate's color."""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="{color}"/>'
           f'<g transform="translate(4 4)" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" '
           f'stroke-linejoin="round">{mark.replace("currentColor", "#fff")}</g></svg>')
    return "data:image/svg+xml," + quote(svg, safe=" =:/,'-")


def _href(rel: str, target: str) -> str:
    """A link from the page at `rel` to `target`, both paths inside the site."""
    up = "../" * rel.count("/")
    return (up + target) or "./"


def _inside(target: str) -> bool:
    """A path inside the site: no scheme, no host, not absolute."""
    return not re.match(r"^\s*([a-z][a-z0-9+.-]*:|/|\\)", target, re.I)


def _norm(target: str) -> str:
    target = target.removeprefix("./")
    return target + "index.html" if target.endswith("/") or target == "" else target


def _address(rel: str) -> str:
    """The page's path as its public address: index.html is the folder."""
    return re.sub(r"(^|/)index\.html$", r"\1", rel)


def _masked(page: str) -> str:
    """The page with comments blanked out (same length), so a tag named inside a comment is never found."""
    return re.sub(r"<!--.*?-->", lambda m: " " * len(m.group(0)), page, flags=re.S)


def _head(page: str) -> str:
    m = _masked(page)
    end = m.find("</head>")
    if end < 0:
        b = BODY.search(m)
        end = b.start() if b else len(m)
    return m[:end]


BODY = re.compile(r"<body\b(?:\"[^\"]*\"|'[^']*'|[^'\">])*>", re.I)


def head_tags(page: str, site: Site, rel: str, title: str, icon: str) -> str:
    """The tags a page lacks: favicon, description, canonical address and link preview."""
    e = lambda v: escape(str(v), quote=True)  # noqa: E731
    url = site.url + _address(rel)
    head = _head(page)
    has = lambda attr, value: re.search(rf"""\b{attr}\s*=\s*["']?{re.escape(value)}["'\s/>]""", head, re.I)  # noqa: E731
    favicon = site.favicon or icon
    if site.favicon and _inside(site.favicon):
        favicon = _href(rel, site.favicon)
    tags = []
    if not has("rel", "icon"):
        tags.append(f'<link rel="icon" href="{e(favicon)}">')
    if site.description and not has("name", "description"):
        tags.append(f'<meta name="description" content="{e(site.description)}">')
    if not has("rel", "canonical"):
        tags.append(f'<link rel="canonical" href="{e(url)}">')
    og = {"og:type": "website", "og:site_name": "Open Crates", "og:title": title, "og:url": url, "og:description": site.description}
    for prop, value in og.items():
        if value and not has("property", prop):
            tags.append(f'<meta property="{prop}" content="{e(value)}">')
    if not has("name", "twitter:card"):
        tags.append('<meta name="twitter:card" content="summary">')
    return "".join(tags)


def bar(site: Site, rel: str, mark: str) -> str:
    """The site bar: the hub, the crate, and the crate's pages, with the current one marked."""
    e = lambda v: escape(str(v), quote=True)  # noqa: E731
    if not re.match(r"^https?://", site.home):
        raise ValueError(f"the site bar's home should be a web address, not {site.home!r}")
    crate_icon = mark_svg(PATHS["crate"], 18, "oc-mark oc-mark--hub")
    items = []
    for label, target in site.links:
        if not _inside(target):
            raise ValueError(f"a site-bar link should be a path inside the site, not {target!r}")
        here = _norm(rel) == _norm(target)
        cur = ' aria-current="page"' if here else ""
        items.append(f'<li><a href="{e(_href(rel, target))}"{cur}>{e(label)}</a></li>')
    return (f'<nav class="oc-sitebar" aria-label="Open Crates and {e(site.name)}"><div class="oc-sitebar__in">'
            f'<a class="oc-sitebar__hub" href="{e(site.home)}">{crate_icon}<span>Open Crates</span></a>'
            f'<span class="oc-sitebar__sep" aria-hidden="true">/</span>'
            f'<a class="oc-sitebar__crate" href="{e(_href(rel, "index.html") if rel != "index.html" else "./")}">'
            f'{mark_svg(mark, 18)}<span>{e(site.name)}</span></a>'
            f'<ul class="oc-sitebar__links">{"".join(items)}</ul></div></nav>')


def add_bar(page: str, html: str) -> str:
    """The page with the bar right after its <body> tag (so it is the first thing a keyboard reaches after the skip
    link, if the page has one)."""
    m = BODY.search(_masked(page))
    if not m:
        raise ValueError("a page with the site bar needs a <body> tag")
    end = m.end()
    skip = re.match(r"""\s*<a\b[^>]*\bclass\s*=\s*["'][^"']*\b(?:oc-)?skip\b[^"']*["'][^>]*>.*?</a>""", page[end:], re.S | re.I)
    if skip:
        end += skip.end()
    return page[:end] + html + page[end:]
