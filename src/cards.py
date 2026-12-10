#!/usr/bin/python3
"""
Render the animated SVG stat cards.

Every card shares one frame (templates/card.svg): background, glow, the light
that runs around the border and the header. The functions below lay out the
body of each card from plain values, so they can be rendered without the API.
"""

import json
import math
import os
from dataclasses import dataclass, field
from html import escape
from datetime import date
from typing import Callable, Dict, List, Tuple

DIRNAME = os.path.realpath(os.path.dirname(__file__))
TEMPLATE_DIR = os.path.join(DIRNAME, "templates")

# Card sizes. The profile README shows overview at 48% width and languages at
# 38%; these proportions give both cards the same height side by side.
WIDE = (460, 238)
NARROW = (380, 248)
# The activity chart spans the README (90% width).
BANNER = (860, 270)
ACTIVITY_DAYS = 31

PAD = 24
RADIUS = 14.5

# Octicons, 16x16.
ICONS = {
    "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
    "star": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 5.5a.75.75 0 0 1-.564.41l-3.097.45 2.24 2.184a.75.75 0 0 1 .216.664l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 0l2.77 1.456-.53-3.084a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 0 0 1-.564-.41L8 2.694Z",
    "fork": "M5 5.372v.878c0 .414.336.75.75.75h4.5a.75.75 0 0 0 .75-.75v-.878a2.25 2.25 0 1 1 1.5 0v.878a2.25 2.25 0 0 1-2.25 2.25h-1.5v2.128a2.251 2.251 0 1 1-1.5 0V8.5h-1.5A2.25 2.25 0 0 1 3.5 6.25v-.878a2.25 2.25 0 1 1 1.5 0ZM5 3.25a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Zm6.75.75a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm-3 8.75a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Z",
    "push": "M1 2.5A2.5 2.5 0 0 1 3.5 0h8.75a.75.75 0 0 1 .75.75v3.5a.75.75 0 0 1-1.5 0V1.5h-8a1 1 0 0 0-1 1v6.708A2.493 2.493 0 0 1 3.5 9h3.25a.75.75 0 0 1 0 1.5H3.5a1 1 0 0 0 0 2h5.75a.75.75 0 0 1 0 1.5H3.5A2.5 2.5 0 0 1 1 11.5Zm13.23 7.79h-.001l-1.224-1.224v6.184a.75.75 0 0 1-1.5 0V9.066L10.28 10.29a.75.75 0 0 1-1.06-1.061l2.505-2.504a.75.75 0 0 1 1.06 0L15.29 9.23a.751.751 0 0 1-.018 1.042.751.751 0 0 1-1.042.018Z",
    "diff": "M8.75 1.75V5H12a.75.75 0 0 1 0 1.5H8.75v3.25a.75.75 0 0 1-1.5 0V6.5H4A.75.75 0 0 1 4 5h3.25V1.75a.75.75 0 0 1 1.5 0ZM4 13h8a.75.75 0 0 1 0 1.5H4A.75.75 0 0 1 4 13Z",
    "calendar": "M4.75 0a.75.75 0 0 1 .75.75V2h5V.75a.75.75 0 0 1 1.5 0V2h1.25c.966 0 1.75.784 1.75 1.75v10.5A1.75 1.75 0 0 1 13.25 16H2.75A1.75 1.75 0 0 1 1 14.25V3.75C1 2.784 1.784 2 2.75 2H4V.75A.75.75 0 0 1 4.75 0ZM2.5 7.5v6.75c0 .138.112.25.25.25h10.5a.25.25 0 0 0 .25-.25V7.5Zm10.75-4H2.75a.25.25 0 0 0-.25.25V6h11V3.75a.25.25 0 0 0-.25-.25Z",
    "people": "M2 5.5a3.5 3.5 0 1 1 5.898 2.549 5.508 5.508 0 0 1 3.034 4.084.75.75 0 1 1-1.482.235 4 4 0 0 0-7.9 0 .75.75 0 0 1-1.482-.236A5.507 5.507 0 0 1 3.102 8.05 3.493 3.493 0 0 1 2 5.5ZM11 4a3.001 3.001 0 0 1 2.22 5.018 5.01 5.01 0 0 1 2.56 3.012.749.749 0 0 1-.885.954.752.752 0 0 1-.549-.514 3.507 3.507 0 0 0-2.522-2.372.75.75 0 0 1-.574-.73v-.352a.75.75 0 0 1 .416-.672A1.5 1.5 0 0 0 11 5.5.75.75 0 0 1 11 4Zm-5.5-.5a2 2 0 1 0-.001 3.999A2 2 0 0 0 5.5 3.5Z",
    "person_add": "M7.9 8.548h-.001a5.528 5.528 0 0 1 3.1 4.659.75.75 0 1 1-1.498.086A4.01 4.01 0 0 0 5.5 9.5a4.01 4.01 0 0 0-4.001 3.793.75.75 0 1 1-1.498-.085 5.527 5.527 0 0 1 3.1-4.66 3.5 3.5 0 1 1 4.799 0ZM13.25 0a.75.75 0 0 1 .75.75V2h1.25a.75.75 0 0 1 0 1.5H14v1.25a.75.75 0 0 1-1.5 0V3.5h-1.25a.75.75 0 0 1 0-1.5h1.25V.75a.75.75 0 0 1 .75-.75ZM5.5 4a2 2 0 1 0-.001 3.999A2 2 0 0 0 5.5 4Z",
    "heart": "m8 14.25.345.666a.75.75 0 0 1-.69 0l-.008-.004-.018-.01a7.152 7.152 0 0 1-.31-.17 22.055 22.055 0 0 1-3.434-2.414C2.045 10.731 0 8.35 0 5.5 0 2.836 2.086 1 4.25 1 5.797 1 7.153 1.802 8 3.02 8.847 1.802 10.203 1 11.75 1 13.914 1 16 2.836 16 5.5c0 2.85-2.045 5.231-3.885 6.818a22.066 22.066 0 0 1-3.744 2.584l-.018.01-.006.003h-.002ZM4.25 2.5c-1.336 0-2.75 1.164-2.75 3 0 2.15 1.58 4.144 3.365 5.682A20.58 20.58 0 0 0 8 13.393a20.58 20.58 0 0 0 3.135-2.211C12.92 9.644 14.5 7.65 14.5 5.5c0-1.836-1.414-3-2.75-3-1.373 0-2.609.986-3.029 2.456a.749.749 0 0 1-1.442 0C6.859 3.486 5.623 2.5 4.25 2.5Z",
}


@dataclass
class Language:
    name: str
    color: str
    percent: float


@dataclass
class CardData:
    login: str
    updated: str
    repositories: int
    stargazers: int
    forks: int
    contributions: int
    additions: int
    deletions: int
    followers: int
    following: int
    starred: int
    sponsoring: int
    joined_year: int
    joined_formatted: str
    joined_relative: str
    current_year: int
    languages: List[Language] = field(default_factory=list)
    # (YYYY-MM-DD, contributions), oldest first.
    activity: List[Tuple[str, int]] = field(default_factory=list)


@dataclass
class Body:
    """What a card adds to the shared frame."""

    heading: str
    chip: str
    desc: str
    svg: str
    subtitle: str = ""
    defs: str = ""
    css: str = ""


def fill_template(data: Dict[str, str], content: str) -> str:
    """Replace every `{{ key }}` placeholder in `content` with its value."""

    for key, value in data.items():
        content = content.replace("{{ " + key + " }}", value)
    return content


def load_themes() -> Dict[str, Dict[str, str]]:
    with open(os.path.join(TEMPLATE_DIR, "themes.json"), "r") as f:
        return json.load(f)


def num(value: float) -> str:
    """Format a coordinate without trailing zeros."""

    return f"{value:.2f}".rstrip("0").rstrip(".")


def compact(n: int) -> str:
    """Fit a count in a tile: 99,999 / 123k / 4.05M."""

    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}".rstrip("0").rstrip(".") + "M"
    if n >= 100_000:
        return f"{n / 1_000:.0f}k"
    return f"{n:,}"


def mono_width(text: str, size: float) -> float:
    return len(text) * size * 0.6


def truncate(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def delay(seconds: float) -> str:
    return f'style="animation-delay: {num(seconds)}s"'


def icon(name: str, x: float, y: float, color: str, extra_class: str = "") -> str:
    cls = f' class="{extra_class}"' if extra_class else ""
    return (
        f'<g transform="translate({num(x)} {num(y)})">'
        f'<path{cls} d="{ICONS[name]}" fill="{color}" /></g>'
    )


def badge(
    name: str, x: float, y: float, color: str, t: Dict[str, str], extra_class: str = ""
) -> str:
    return (
        f'<rect x="{num(x)}" y="{num(y)}" width="24" height="24" rx="7" '
        f'fill="{color}" fill-opacity="{t["badge_opacity"]}" />'
        + icon(name, x + 4, y + 4, color, extra_class)
    )


def panel(x: float, y: float, w: float, h: float, t: Dict[str, str]) -> str:
    return (
        f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="10" '
        f'fill="{t["tile"]}" fill-opacity="{t["tile_opacity"]}" '
        f'stroke="{t["tile_border"]}" stroke-opacity="{t["tile_border_opacity"]}" />'
    )


def tile_row(
    tiles: List[Tuple[str, str, str, str, str]], t: Dict[str, str], width: int, y: float
) -> str:
    """A row of stat tiles: (icon, color, value, label, icon class)."""

    gap = 10
    h = 78
    w = (width - 2 * PAD - gap * (len(tiles) - 1)) / len(tiles)
    out = []
    for i, (name, color, value, label, extra_class) in enumerate(tiles):
        x = PAD + i * (w + gap)
        out.append(
            f'<g class="fade" {delay(0.1 + 0.08 * i)}>'
            + panel(x, y, w, h, t)
            + badge(name, x + 10, y + 10, color, t, extra_class)
            + f'<text x="{num(x + 12)}" y="{num(y + 54)}" class="value mono">{escape(value)}</text>'
            + f'<text x="{num(x + 12)}" y="{num(y + 68)}" class="label">{escape(label)}</text>'
            + "</g>"
        )
    return "\n".join(out)


def overview(d: CardData, t: Dict[str, str]) -> Body:
    width, _ = WIDE
    tiles = tile_row(
        [
            ("repo", t["cyan"], compact(d.repositories), "repositories", ""),
            ("star", t["yellow"], compact(d.stargazers), "stars earned", "twinkle"),
            ("fork", t["purple"], compact(d.forks), "forks", ""),
            ("push", t["green"], compact(d.contributions), "contributions", ""),
        ],
        t,
        width,
        70,
    )

    # Lines changed: a split bar of additions against deletions.
    x, y, w, h = PAD, 158, width - 2 * PAD, 64
    total = d.additions + d.deletions
    bar_x, bar_y, bar_w, bar_h = x + 12, y + 36, w - 24, 6
    add_w = bar_w * (d.additions / total) if total else bar_w / 2
    del_w = bar_w - add_w
    gap = 2 if add_w and del_w else 0
    bar = (
        f'<rect x="{num(bar_x)}" y="{num(bar_y)}" width="{num(bar_w)}" height="{bar_h}" rx="3" '
        f'fill="{t["track"]}" fill-opacity="{t["track_opacity"]}" />'
        f'<g clip-path="url(#split-clip)">'
    )
    if add_w > gap:
        bar += (
            f'<rect class="grow" {delay(0.6)} x="{num(bar_x)}" y="{num(bar_y)}" '
            f'width="{num(add_w - gap / 2)}" height="{bar_h}" fill="{t["green"]}" />'
        )
    if del_w > gap:
        bar += (
            f'<rect class="grow-r" {delay(0.75)} x="{num(bar_x + add_w + gap / 2)}" y="{num(bar_y)}" '
            f'width="{num(del_w - gap / 2)}" height="{bar_h}" fill="{t["red"]}" />'
        )
    bar += (
        f'<rect class="shimmer" x="{num(bar_x - 90)}" y="{num(bar_y)}" width="90" height="{bar_h}" fill="url(#shine)" />'
        "</g>"
    )

    lines = (
        f'<g class="fade" {delay(0.45)}>'
        + panel(x, y, w, h, t)
        + badge("diff", x + 10, y + 10, t["orange"], t)
        + f'<text x="{num(x + 44)}" y="{num(y + 27)}" class="name">Lines of code changed</text>'
        + f'<text x="{num(x + w - 12)}" y="{num(y + 28)}" class="mono" font-size="15" font-weight="700" '
        f'fill="{t["text"]}" text-anchor="end">{total:,}</text>'
        + bar
        + f'<text x="{num(bar_x)}" y="{num(y + 56)}" class="small mono">'
        f'<tspan fill="{t["green"]}">+{d.additions:,}</tspan><tspan fill="{t["muted"]}"> added</tspan></text>'
        + f'<text x="{num(bar_x + bar_w)}" y="{num(y + 56)}" class="small mono" text-anchor="end">'
        f'<tspan fill="{t["red"]}">−{d.deletions:,}</tspan><tspan fill="{t["muted"]}"> removed</tspan></text>'
        + "</g>"
    )

    return Body(
        heading="Activity Overview",
        chip=f"updated {d.updated}",
        desc=(
            f"{d.repositories} repositories, {d.stargazers} stars, {d.forks} forks, "
            f"{d.contributions} contributions, {total} lines of code changed."
        ),
        svg=tiles + "\n" + lines,
        defs=(
            f'<clipPath id="split-clip"><rect x="{num(bar_x)}" y="{num(bar_y)}" '
            f'width="{num(bar_w)}" height="{bar_h}" rx="3" /></clipPath>'
        ),
    )


def languages(d: CardData, t: Dict[str, str]) -> Body:
    langs = d.languages[:8]
    cx, cy, r, stroke = 88, 154, 50, 14
    circ = 2 * math.pi * r

    # Donut: one dashed circle per language, revealed clockwise by a mask.
    segments = []
    start = 0.0
    for lang in langs:
        length = circ * lang.percent / 100
        dash = max(length - 1.5, 0.6) if len(langs) > 1 else length
        segments.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{lang.color}" '
            f'stroke-width="{stroke}" stroke-dasharray="{num(dash)} {num(circ)}" '
            f'stroke-dashoffset="{num(-start)}" />'
        )
        start += length

    top = langs[0] if langs else Language("—", t["muted"], 0)
    orbit = 67
    donut = (
        f'<g class="fade" {delay(0.1)}>'
        f'<g class="spin"><circle cx="{cx}" cy="{cy}" r="{orbit}" fill="none" stroke="{t["muted"]}" '
        f'stroke-opacity="0.35" stroke-dasharray="1.5 5" />'
        f'<circle cx="{cx}" cy="{cy - orbit}" r="2.5" fill="{t["cyan"]}" /></g>'
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["track"]}" '
        f'stroke-opacity="{t["track_opacity"]}" stroke-width="{stroke}" />'
        f'<g mask="url(#donut-mask)" transform="rotate(-90 {cx} {cy})">{"".join(segments)}</g>'
        f'<text x="{cx}" y="{cy + 3}" class="mono" font-size="17" font-weight="700" fill="{t["text"]}" '
        f'text-anchor="middle">{top.percent:.0f}%</text>'
        f'<text x="{cx}" y="{cy + 18}" class="label" text-anchor="middle">{escape(truncate(top.name, 12))}</text>'
        "</g>"
    )

    # Legend: name, a bar relative to the top language, share.
    x0, x1 = 172, NARROW[0] - PAD
    pitch = 19.5
    first = cy - (len(langs) - 1) * pitch / 2 + 4
    top_share = max((lang.percent for lang in langs), default=1) or 1
    bar_x, bar_w = x0 + 92, x1 - 44 - (x0 + 92)
    rows = []
    for i, lang in enumerate(langs):
        y = first + i * pitch
        rows.append(
            f'<g class="fade" {delay(0.2 + 0.06 * i)}>'
            f'<circle cx="{x0 + 4.5}" cy="{num(y - 4)}" r="4.5" fill="{lang.color}" />'
            f'<text x="{x0 + 16}" y="{num(y)}" class="name" font-size="11.5">{escape(truncate(lang.name, 12))}</text>'
            f'<rect x="{bar_x}" y="{num(y - 6)}" width="{bar_w}" height="4" rx="2" '
            f'fill="{t["track"]}" fill-opacity="{t["track_opacity"]}" />'
            f'<rect class="grow" {delay(0.55 + 0.06 * i)} x="{bar_x}" y="{num(y - 6)}" '
            f'width="{num(max(bar_w * lang.percent / top_share, 2))}" height="4" rx="2" fill="{lang.color}" />'
            f'<text x="{x1}" y="{num(y)}" class="mono small" fill="{t["muted"]}" text-anchor="end">{lang.percent:.1f}%</text>'
            "</g>"
        )

    return Body(
        heading="Languages",
        chip=f"{d.repositories} repos",
        desc="Most used languages: "
        + ", ".join(f"{lang.name} {lang.percent:.1f}%" for lang in langs)
        + ".",
        svg=donut + "\n" + "\n".join(rows),
        defs=(
            f'<mask id="donut-mask" maskUnits="userSpaceOnUse" x="0" y="0" width="{NARROW[0]}" height="{NARROW[1]}">'
            f'<circle class="reveal" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#ffffff" '
            f'stroke-width="{stroke + 4}" stroke-dasharray="{num(circ + 1)} {num(circ + 1)}" /></mask>'
        ),
        css=(
            ".reveal { animation: reveal 1.6s cubic-bezier(0.65, 0, 0.35, 1) 0.35s both; }\n"
            f"@keyframes reveal {{ from {{ stroke-dashoffset: {num(circ + 1)}; }} to {{ stroke-dashoffset: 0; }} }}"
        ),
    )


def community(d: CardData, t: Dict[str, str]) -> Body:
    width, _ = WIDE
    tiles = tile_row(
        [
            ("people", t["blue"], compact(d.followers), "followers", ""),
            ("person_add", t["cyan"], compact(d.following), "following", ""),
            ("star", t["yellow"], compact(d.starred), "starred", "twinkle"),
            ("heart", t["red"], compact(d.sponsoring), "sponsoring", ""),
        ],
        t,
        width,
        70,
    )

    # Membership timeline: one node per year since joining.
    x, y, w, h = PAD, 158, width - 2 * PAD, 64
    years = list(range(d.joined_year, max(d.current_year, d.joined_year) + 1))
    line_y = y + 41
    xa, xb = x + 22, x + w - 22
    step = (xb - xa) / (len(years) - 1) if len(years) > 1 else 0
    every = math.ceil(len(years) / 8)
    nodes = []
    for i, year in enumerate(years):
        nx = xa + i * step
        last = i == len(years) - 1
        if last:
            nodes.append(
                f'<circle class="pop" {delay(0.7 + 0.08 * i)} cx="{num(nx)}" cy="{line_y}" r="4.5" fill="{t["green"]}" />'
                f'<circle class="ping" cx="{num(nx)}" cy="{line_y}" r="4.5" fill="{t["green"]}" />'
            )
        else:
            nodes.append(
                f'<circle class="pop" {delay(0.7 + 0.08 * i)} cx="{num(nx)}" cy="{line_y}" r="4" '
                f'fill="{t["node_fill"]}" stroke="{t["purple"]}" stroke-width="1.5" />'
            )
        if last or i % every == 0:
            nodes.append(
                f'<text x="{num(nx)}" y="{y + 58}" class="mono" font-size="9.5" fill="{t["muted"]}" '
                f'text-anchor="middle">{year}</text>'
            )

    timeline = (
        f'<g class="fade" {delay(0.45)}>'
        + panel(x, y, w, h, t)
        + badge("calendar", x + 10, y + 10, t["purple"], t)
        + f'<text x="{num(x + 44)}" y="{num(y + 27)}" class="name">Joined GitHub</text>'
        + f'<text x="{num(x + w - 12)}" y="{num(y + 28)}" class="mono" font-size="14" font-weight="700" '
        f'fill="{t["text"]}" text-anchor="end">{escape(d.joined_relative)}</text>'
        + f'<rect x="{num(xa)}" y="{line_y - 1}" width="{num(xb - xa)}" height="2" rx="1" '
        f'fill="{t["track"]}" fill-opacity="{t["track_opacity"]}" />'
        + f'<rect class="grow" {delay(0.6)} x="{num(xa)}" y="{line_y - 1}" width="{num(max(step * (len(years) - 1), 0.01))}" '
        f'height="2" rx="1" fill="url(#accent)" />' + "".join(nodes) + "</g>"
    )

    return Body(
        heading="Community",
        chip=f"since {d.joined_formatted}",
        desc=(
            f"{d.followers} followers, following {d.following}, {d.starred} starred repositories, "
            f"sponsoring {d.sponsoring}. Joined GitHub {d.joined_relative}."
        ),
        svg=tiles + "\n" + timeline,
    )


def nice_ceiling(value: int) -> int:
    """Round the chart's top up so the midline is a whole number too."""

    if value <= 4:
        return 4
    if value <= 10:
        step = 2
    elif value <= 50:
        step = 10
    elif value <= 100:
        step = 20
    else:
        step = 10 ** (len(str(value)) - 1)
    return math.ceil(value / step) * step


def smooth_path(points: List[Tuple[float, float]]) -> str:
    """
    Monotone cubic curve through the points (Fritsch-Carlson), so the line
    never overshoots below zero or above a peak.
    """

    if len(points) == 1:
        x, y = points[0]
        return f"M{num(x)} {num(y)}"

    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    secants = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    tangents = [secants[0]]
    for i in range(1, n - 1):
        a, b = secants[i - 1], secants[i]
        tangents.append((a + b) / 2 if a * b > 0 else 0.0)
    tangents.append(secants[-1])
    for i in range(n - 1):
        if secants[i] == 0:
            tangents[i] = tangents[i + 1] = 0.0
            continue
        a = tangents[i] / secants[i]
        b = tangents[i + 1] / secants[i]
        if a * a + b * b > 9:
            k = 3 / math.sqrt(a * a + b * b)
            tangents[i] = k * a * secants[i]
            tangents[i + 1] = k * b * secants[i]

    path = f"M{num(xs[0])} {num(ys[0])}"
    for i in range(n - 1):
        h = xs[i + 1] - xs[i]
        path += (
            f" C{num(xs[i] + h / 3)} {num(ys[i] + tangents[i] * h / 3)}"
            f" {num(xs[i + 1] - h / 3)} {num(ys[i + 1] - tangents[i + 1] * h / 3)}"
            f" {num(xs[i + 1])} {num(ys[i + 1])}"
        )
    return path


def short_date(iso: str) -> str:
    try:
        day = date.fromisoformat(iso)
    except ValueError:
        return ""
    return f"{day:%b} {day.day}"


def activity(d: CardData, t: Dict[str, str]) -> Body:
    width, height = BANNER
    days = d.activity[-ACTIVITY_DAYS:] or [("", 0)]
    values = [count for _, count in days]
    total = sum(values)
    best = max(values)
    top = nice_ceiling(best)

    px, py, pw, ph = PAD, 68, width - 2 * PAD, height - 68 - 16
    x0, x1 = px + 40, px + pw - 18
    yt, yb = py + 40, py + ph - 38
    n = len(days)
    step = (x1 - x0) / (n - 1) if n > 1 else 0
    points = [
        (x0 + i * step if n > 1 else x1, yb - (yb - yt) * value / top)
        for i, value in enumerate(values)
    ]
    line = smooth_path(points)
    area = f"{line} L{num(points[-1][0])} {yb} L{num(points[0][0])} {yb} Z"

    grid = []
    for value in (0, top // 2, top):
        gy = yb - (yb - yt) * value / top
        grid.append(
            f'<line x1="{x0}" y1="{num(gy)}" x2="{x1}" y2="{num(gy)}" stroke="{t["muted"]}" '
            f'stroke-opacity="{0.35 if value == 0 else 0.18}" stroke-dasharray="{"" if value == 0 else "3 5"}" />'
            f'<text x="{x0 - 10}" y="{num(gy + 3.5)}" class="mono" font-size="9.5" fill="{t["muted"]}" '
            f'text-anchor="end">{value}</text>'
        )

    labels = []
    for i, (iso, _) in enumerate(days):
        if (n - 1 - i) % 5 == 0:
            labels.append(
                f'<text x="{num(points[i][0])}" y="{yb + 22}" class="mono" font-size="9.5" '
                f'fill="{t["muted"]}" text-anchor="middle">{escape(short_date(iso))}</text>'
            )

    peak = max(range(n), key=lambda i: (values[i], i))
    dots = []
    for i, (x, y) in enumerate(points):
        today = i == n - 1
        if today:
            dots.append(
                f'<circle class="ping" cx="{num(x)}" cy="{num(y)}" r="4" fill="{t["green"]}" />'
            )
        dots.append(
            f'<circle class="pop" {delay(0.9 + 0.025 * i)} cx="{num(x)}" cy="{num(y)}" '
            f'r="{4 if today or i == peak else 2.6}" fill="{t["green"] if today else t["node_fill"]}" '
            f'stroke="{t["green"] if today else t["cyan"] if i == peak else t["blue"]}" stroke-width="1.5" />'
        )
    if best > 0:
        bx, by = points[peak]
        text = f"{best} on {short_date(days[peak][0])}".strip()
        tw = mono_width(text, 10) + 14
        bx = min(max(bx, x0 + tw / 2), x1 - tw / 2)
        dots.append(
            f'<g class="fade" {delay(1.6)}>'
            f'<rect x="{num(bx - tw / 2)}" y="{num(by - 30)}" width="{num(tw)}" height="18" rx="9" '
            f'fill="{t["cyan"]}" fill-opacity="{t["badge_opacity"]}" stroke="{t["cyan"]}" stroke-opacity="0.4" />'
            f'<text x="{num(bx)}" y="{num(by - 17.5)}" class="mono" font-size="10" font-weight="700" '
            f'fill="{t["text"]}" text-anchor="middle">{escape(text)}</text></g>'
        )

    body = (
        f'<g class="fade" {delay(0.1)}>'
        + panel(px, py, pw, ph, t)
        + "".join(grid)
        + "".join(labels)
        + "</g>"
        + f'<path class="fade-in" d="{area}" fill="url(#area-fill)" />'
        + f'<g clip-path="url(#area-clip)"><rect class="shimmer" x="{num(x0 - 160)}" y="{yt - 10}" '
        f'width="160" height="{yb - yt + 10}" fill="url(#shine)" /></g>'
        + f'<path class="draw" d="{line}" pathLength="1" fill="none" stroke="url(#line-grad)" '
        f'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" />'
        + "".join(dots)
    )

    average = total / n
    return Body(
        heading="Contribution Activity",
        chip=f"last {n} days",
        subtitle=f"{total:,} contributions · best day {best} · {average:.1f}/day",
        desc=f"{total} contributions in the last {n} days; best day {best}, {average:.1f} per day.",
        svg=body,
        defs=(
            f'<linearGradient id="area-fill" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{t["cyan"]}" stop-opacity="0.32" />'
            f'<stop offset="0.6" stop-color="{t["blue"]}" stop-opacity="0.1" />'
            f'<stop offset="1" stop-color="{t["blue"]}" stop-opacity="0" /></linearGradient>'
            f'<linearGradient id="line-grad" gradientUnits="userSpaceOnUse" x1="{x0}" y1="0" x2="{x1}" y2="0">'
            f'<stop offset="0" stop-color="{t["cyan"]}" /><stop offset="0.5" stop-color="{t["blue"]}" />'
            f'<stop offset="1" stop-color="{t["purple"]}" /></linearGradient>'
            f'<clipPath id="area-clip"><path d="{area}" /></clipPath>'
        ),
        css=(
            ".draw { stroke-dasharray: 1; animation: draw 2.2s cubic-bezier(0.65, 0, 0.35, 1) 0.3s both; }\n"
            ".fade-in { animation: fade-in 1.2s ease 0.9s both; }\n"
            "@keyframes draw { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } }\n"
            "@keyframes fade-in { from { opacity: 0; } to { opacity: 1; } }"
        ),
    )


CARDS: Dict[str, Tuple[Callable[[CardData, Dict[str, str]], Body], Tuple[int, int]]] = {
    "overview": (overview, WIDE),
    "languages": (languages, NARROW),
    "community": (community, WIDE),
    "activity": (activity, BANNER),
}


def render(name: str, d: CardData, theme: str) -> str:
    """Render one card in one theme ("dark" or "light")."""

    t = load_themes()[theme]
    build, (width, height) = CARDS[name]
    body = build(d, t)

    with open(os.path.join(TEMPLATE_DIR, "card.svg"), "r") as f:
        template = f.read()

    inner_w, inner_h = width - 1, height - 1
    perimeter = 2 * (inner_w + inner_h) - 8 * RADIUS + 2 * math.pi * RADIUS
    tail, head = 150.0, 48.0
    chip_x = width - PAD
    values = {
        "width": str(width),
        "height": str(height),
        "inner_width": str(inner_w),
        "inner_height": str(inner_h),
        "radius": num(RADIUS),
        "perimeter": num(perimeter),
        "tail": num(tail),
        "tail_gap": num(perimeter - tail),
        "head": num(head),
        "head_gap": num(perimeter - head),
        "head_start": num(tail - head),
        "head_end": num(tail - head + perimeter),
        "glow_a_x": str(width - 30),
        "heading": escape(body.heading),
        "subtitle": escape(
            f"@{d.login} · {body.subtitle}" if body.subtitle else f"@{d.login}"
        ),
        "chip": escape(body.chip),
        "chip_x": num(chip_x),
        "dot_x": num(chip_x - mono_width(body.chip, 10) - 9),
        "desc": escape(body.desc),
        "defs": body.defs,
        "css": body.css,
        "body": body.svg,
    }
    values.update({f"c.{key}": value for key, value in t.items()})
    return fill_template(values, template)
