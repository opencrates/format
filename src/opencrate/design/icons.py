"""The shared icon set: drawn on a 24px grid with 2px round strokes in currentColor, so an icon takes the color and
size of the text around it. A crate draws its own icons the same way (DESIGN.md "Iconography").

    icon("cart")                  # decorative: hidden from screen readers, the words beside it say what it means
    icon("alert", "Warning")      # standalone: read out as "Warning"
"""
from __future__ import annotations

from html import escape

PATHS = {
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "moon": '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>',
    "crate": '<path d="M3 8h18v12H3zM3 8l2-4h14l2 4M3 13h18M8 8v12M16 8v12"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18"/>',
    "arrow-right": '<path d="M4 12h15M13 6l6 6-6 6"/>',
    "external": '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
    "alert": '<path d="M12 3l10 18H2zM12 10v5M12 18v.5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "cart": '<path d="M3 4h2l2.5 11h11L21 8H7"/><circle cx="9.5" cy="19.5" r="1.5"/><circle cx="17" cy="19.5" r="1.5"/>',
    "printer": '<path d="M7 9V3h10v6M7 17H4v-7a1 1 0 0 1 1-1h14a1 1 0 0 1 1 1v7h-3M7 14h10v7H7z"/>',
    "wrench": '<path d="M14.5 6.5a4 4 0 0 0 5 5L21 13l-8 8-3-3 8-8M14.5 6.5L12 4a4 4 0 0 0-5.5 5.5L3 13l3 3 3.5-3.5"/>',
    "star": '<path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3 6.4 20.2l1.1-6.2L3 9.6l6.2-.9z"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
}


def icon(name: str, label: str | None = None, cls: str = "oc-icon") -> str:
    """One icon as inline SVG. Give a label only when no words beside it say the same thing."""
    if name not in PATHS:
        raise KeyError(f"no icon named {name!r}; the set is: {', '.join(PATHS)}")
    a11y = f'role="img" aria-label="{escape(label, quote=True)}"' if label else 'aria-hidden="true"'
    return (f'<svg class="{escape(cls, quote=True)}" viewBox="0 0 24 24" {a11y} fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{PATHS[name]}</svg>')
