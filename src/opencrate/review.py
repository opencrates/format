"""Review mode: every generated page carries one small loader that does nothing for visitors.

Someone who opens a page with `?edit` turns review mode on in that browser; only then does the loader fetch the
hub's review.js (https://opencrates.org/review.js), which lets the owner queue notes on words or blocks and file
them as one GitHub issue on the crate's repo (`repo` in kit/crate.yaml). The loader also tells review.js which kit
file a page's words come from, so a fix lands in kit/ and never in the generated site.

    from opencrate.review import with_review_loader
    page = with_review_loader("guide/m01.html", html, root)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .kit import Kit, Unit, load

REVIEW_JS = "https://opencrates.org/review.js"

LOADER = ('<script>(function(){try{var q=new URLSearchParams(location.search),k="oc-review";'
          'if(q.has("edit")){if(/^(off|0|false|no)$/i.test(q.get("edit")))localStorage.removeItem(k);'
          'else localStorage.setItem(k,"1")}'
          'if(localStorage.getItem(k)!=="1")return;var c=CONFIG,s=document.createElement("script");'
          's.src=c.src;s.dataset.ocReview="";s.dataset.repo=c.repo;s.dataset.kit=c.kit;s.dataset.kitIds=c.ids;'
          'document.head.appendChild(s)}catch(e){}})()</script>')


def review_repo(root: Path | str, kit: Kit | None = None) -> str:
    repo = (kit or load(root)).crate.get("repo")
    if not isinstance(repo, str) or not repo:
        raise ValueError("kit/crate.yaml needs repo: owner/name, so review notes know where to be filed")
    return repo


def review_ids(unit: Unit) -> list[list[str]]:
    """How review.js maps an element id on a page to the kit file it comes from (`$1` is the id's first number)."""
    d, w, p = unit.list_key, unit.name.lower(), re.escape(unit.prefix)
    return [["^box-(\\d+)$", f"kit/parts.yaml, box $1 (its {w} words: kit/{d}/$01-*.yaml)"],
            [f"^{p}(\\d+)-s(\\d+)$", f"kit/{d}/$1-*.yaml, guide step $2"]]


def review_source(rel: str, root: Path | str, unit: Unit | None = None) -> str:  # noqa: C901
    """Where the words on a generated page (its path inside the site) come from, for review notes."""
    root = Path(root)
    unit = unit or load(root).unit
    m = re.fullmatch(rf"guide/{re.escape(unit.prefix)}(\d{{2,}})(-book)?\.html", rel)
    if m:
        found = sorted((root / "kit").glob(f"{unit.list_key}/{m[1]}-*.yaml"))
        return ((found[0].relative_to(root).as_posix() if found else f"kit/{unit.list_key}/")
                + (", levels (its parts list: kit/parts.yaml)" if m[2] else ", guide"))
    return {"index.html": f"kit/{unit.list_key}/ and kit/features.yaml; page words in site/templates/kid.html",
            "crate.html": "kit/parts.yaml; page words in site/templates/crate.html",
            "guide/index.html": f"kit/{unit.list_key}/; page words in tools/build_site.py",
            "design/index.html": "design/theme.json; the foundation is opencrate.design in opencrates/format"}.get(rel, "kit/")


def with_review_loader(rel: str, page: str, root: Path | str, kit: Kit | None = None) -> str:
    """The page with the review-mode loader just before its last </body> (or </html>, or at the very end).
    Pass `kit` (from opencrate.kit.load) when writing many pages, so the kit is read once, not twice per page."""
    kit = kit or load(root)
    cfg = json.dumps({"src": REVIEW_JS, "repo": review_repo(root, kit), "kit": review_source(rel, root, kit.unit),
                      "ids": json.dumps(review_ids(kit.unit))})
    tag = LOADER.replace("CONFIG", cfg.replace("<", "\\u003c"))
    for end in ("</body>", "</html>"):
        head, sep, tail = page.rpartition(end)
        if sep:
            return head + tag + sep + tail
    return page + tag
