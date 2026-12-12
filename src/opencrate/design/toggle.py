"""The light/dark toggle every Open Crates page carries.

A page follows the device's light or dark setting until the reader picks one with the toggle; clicking the picked
one again goes back to following the device. The pick is stored in this browser only (localStorage "oc-theme"),
so it carries across every page on opencrates.org. The tokens' dark values sit in BOTH
`@media (prefers-color-scheme:dark){:root:not([data-theme=light]){...}}` and `:root[data-theme=dark]{...}`,
so a page follows the device even with scripts off.
"""
from __future__ import annotations

MARK = "<!--THEME-->"
KEY = "oc-theme"

# The toggle draws in currentColor, so it suits a light page and a night band alike. Each button is 32px: under the
# 44px a primary control gets, over the 24px WCAG 2.2 minimum, and well apart from its neighbour.
CSS = (".oc-theme{display:inline-flex;gap:2px;padding:2px;border:1px solid rgba(128,128,128,.5);border-radius:999px;"
       "vertical-align:middle;flex:none}"
       ".oc-theme button{appearance:none;background:none;border:0;margin:0;padding:0;font:inherit;color:inherit;cursor:pointer;"
       "width:32px;height:32px;display:grid;place-items:center;border-radius:999px;opacity:.7}"
       ".oc-theme button:hover{opacity:1}.oc-theme button[aria-pressed=true]{opacity:1;box-shadow:inset 0 0 0 2px currentColor}"
       ".oc-theme button:focus-visible{outline:2px solid currentColor;outline-offset:2px}"
       ".oc-theme svg{width:18px;height:18px;display:block}@media print{.oc-theme{display:none!important}}")

# Runs in <head>, before anything is drawn, so a picked theme never flashes the other one first. Clicks are
# handled for the whole document, so it doesn't matter where on the page the toggle sits.
JS = ("(function(){var k=\"oc-theme\",r=document.documentElement;"
      "function set(v){if(v===\"light\"||v===\"dark\")r.setAttribute(\"data-theme\",v);else r.removeAttribute(\"data-theme\")}"
      "function sync(){var p=r.getAttribute(\"data-theme\");"
      "[].forEach.call(document.querySelectorAll(\".oc-theme button\"),function(b){var on=b.value===p;"
      "b.setAttribute(\"aria-pressed\",on?\"true\":\"false\");"
      "b.title=on?b.getAttribute(\"aria-label\")+\" is on. Click again to follow your device.\":b.getAttribute(\"aria-label\")})}"
      "try{set(localStorage.getItem(k))}catch(e){}"
      "document.addEventListener(\"click\",function(ev){var b=ev.target.closest&&ev.target.closest(\".oc-theme button\");if(!b)return;"
      "var v=b.value===r.getAttribute(\"data-theme\")?null:b.value;set(v);"
      "try{if(v)localStorage.setItem(k,v);else localStorage.removeItem(k)}catch(e){}sync()});"
      "addEventListener(\"storage\",function(ev){if(ev.key===k){set(ev.newValue);sync()}});"
      "if(document.readyState===\"loading\")document.addEventListener(\"DOMContentLoaded\",sync);else sync()})()")

SUN = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">'
       '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4'
       'M17.7 6.3l1.4-1.4"/></svg>')
MOON = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round">'
        '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>')
TOGGLE = ('<span class="oc-theme" role="group" aria-label="Color theme (follows your device until you pick one)">'
          f'<button type="button" value="light" aria-label="Light" aria-pressed="false">{SUN}</button>'
          f'<button type="button" value="dark" aria-label="Dark" aria-pressed="false">{MOON}</button></span>')
