#!/usr/bin/env python3
"""Draws the README images for worktrees: plugins/worktrees/assets/*.svg.

Run: python3 scripts/worktrees-assets.py (needs bun, https://bun.sh)

The repo is made up, but every pane is the plugin's own drawing:
scripts/worktrees-art.ts runs `drawPane` on it and hands this script the
trees it returned, as boxes, text and buttons with their props. This script
lays them out the way each surface does and sets them in a picture: the
desktop app with the pane docked, a terminal with the pane above the prompt,
and Remove's question.

The terminal picture pins every run of text to its cells (textLength), so it
lines up in whatever monospace font a viewer has. The desktop pictures set
their words in the system sans: what ends a row is anchored at its end, and
what follows other text on a row is set in the same <text>, so a wider or
narrower font moves nothing out of place.
"""
import json
import os
import subprocess
import sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(__file__)
OUT = os.path.join(HERE, "..", "plugins", "worktrees", "assets")

FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

CLAUDE = "#d97757"

# The desktop app's dark theme.
D_BG = "#171717"
D_CHROME = "#1f1f1f"
D_PANEL = "#1b1b1b"
D_RAISED = "#262626"
D_EDGE = "#333333"
D_TEXT = "#ececec"
D_DIM = "#9b9b9b"
D_BUBBLE = "#2a2a2a"

# The terminal.
T_BG = "#16161a"
T_CHROME = "#222228"
T_EDGE = "#2e2e36"
T_TEXT = "#e6e6e6"
T_DIM = "#8a8a93"

# The theme's named colors the pane uses, as each surface's dark theme has them.
TONES = {
    "success": "#4eba65",
    "suggestion": "#b1b9f9",
    "warning": "#ffc107",
    "error": "#ff6b80",
    "claude": CLAUDE,
    "inactive": "#6b6b73",
}
# The terminal's accent: a hotkey, and the button to press.
ACCENT = TONES["suggestion"]


def art():
    """What worktrees draws for the made-up repo: scripts/worktrees-art.ts, run with bun."""
    try:
        done = subprocess.run(["bun", os.path.join(HERE, "worktrees-art.ts")], check=True, capture_output=True, text=True)
    except FileNotFoundError:
        sys.exit("worktrees-assets.py needs bun (https://bun.sh): it runs the plugin's own drawing code.")
    except subprocess.CalledProcessError as error:
        sys.exit(f"scripts/worktrees-art.ts failed:\n{error.stderr}")
    return json.loads(done.stdout)


def svg(w, h, body, title, font=SANS):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}" font-family="{font}">'
            f"<title>{escape(title)}</title>{body}</svg>\n")


def sans_width(text, size, bold=False):
    """About how wide `text` sets in the system sans."""
    em = 0.0
    for ch in text:
        if ch in " .,:;'!|ijlIft()[]·’":
            em += 0.3
        elif ch in "mwMW@%":
            em += 0.86
        elif "A" <= ch <= "Z":
            em += 0.66
        elif ch.isdigit():
            em += 0.6
        elif ord(ch) > 0x2000:
            em += 0.92
        else:
            em += 0.54
    return em * size * (1.07 if bold else 1)


# ---------------------------------------------------------------- laying a tree out
#
# A tree is the pane's: Box (a row or a column, with gaps, padding, a border),
# Text (runs of text, each with its color and weight) and Button. A surface
# says how big a cell of the layout is and how it draws text and buttons.


class Surface:
    """What both surfaces share: walking the tree. Units are the tree's own: columns across, rows down."""

    cw = 8.0  # a column, px
    lh = 20.0  # a row of text, px
    gap = 20.0  # a row of gap between blocks, px
    text = "#fff"
    dim = "#888"

    # -- text

    def spans(self, node, inherit=None):
        """A Text's runs: (text, color, bold, size), its own props over what it sits in."""
        inherit = inherit or {}
        if isinstance(node, str):
            return [(node, self.color(inherit), bool(inherit.get("bold")), self.size(inherit))] if node else []
        props = {**inherit, **node["props"]}
        out = []
        for kid in node["kids"]:
            out += self.spans(kid, props)
        return out

    def color(self, props):
        if props.get("dimColor"):
            return self.dim
        return TONES.get(props.get("color"), self.text)

    def size(self, props):
        return self.sizes.get(props.get("size"), self.sizes[None])

    def inline(self, node):
        """The runs of something that is only text: a Text, or a Button drawn without chrome. None for anything else."""
        if isinstance(node, str) or node["tag"] == "Text":
            return self.spans(node)
        if node["tag"] == "Button":
            return self.button_spans(node)
        return None

    def spans_width(self, spans):
        return sum(self.width(t, size, bold) for t, _, bold, size in spans)

    # -- measuring

    def measure(self, node, room):
        """(width, height) in px of `node` laid out in `room` px."""
        if self.is_bar(node):
            return self.bar_width(node), self.bar_height
        spans = self.inline(node)
        if spans is not None:
            return self.spans_width(spans), self.lh
        if node["tag"] == "Button":
            return self.button_size(node)
        p = node["props"]
        pl, pr, pt, pb = self.padding(p)
        top = self.gap * p.get("marginTop", 0)
        inner = room - pl - pr
        kids = node["kids"]
        if p.get("flexDirection") == "column":
            sizes = [self.measure(k, inner) for k in kids]
            between = self.gap * p.get("rowGap", 0)
            h = sum(s[1] for s in sizes) + between * max(0, len(kids) - 1)
            return room, top + pt + h + pb
        gap = self.cw * p.get("columnGap", 0)
        sizes = [self.measure(k, inner) for k in kids]
        w = sum(s[0] for s in sizes) + gap * max(0, len(kids) - 1)
        h = max([s[1] for s in sizes] or [0])
        if p.get("flexWrap") == "wrap" and w > inner:
            h = sum(s[1] for s in sizes) + self.wrap_gap * max(0, len(kids) - 1)
        return min(w, room) + pl + pr, top + pt + h + pb

    def padding(self, p):
        x = p.get("paddingX", p.get("padding", 0))
        left = p.get("paddingLeft", x) * self.cw
        right = p.get("paddingRight", x) * self.cw
        if p.get("borderStyle"):
            return left + self.border_x, right + self.border_x, self.border_y, self.border_y
        return left, right, 0, 0

    @staticmethod
    def is_bar(node):
        """The disk bar: a Text of runs of full blocks."""
        if isinstance(node, str) or node["tag"] != "Text" or not node["kids"]:
            return False
        text = "".join(k if isinstance(k, str) else "".join(x for x in k["kids"] if isinstance(x, str)) for k in node["kids"])
        return bool(text) and set(text) == {"█"}

    # -- placing

    def place(self, node, x, y, room, out, end=False):
        """Sets `node` at (x, y) in `room` px, at the row's end when `end`. Returns its height."""
        if self.is_bar(node):
            out.append(self.bar(node, x, y))
            return self.bar_height
        spans = self.inline(node)
        if spans is not None:
            out.append(self.line(spans, x + room if end else x, y, end))
            return self.lh
        if node["tag"] == "Button":
            w, h = self.button_size(node)
            out.append(self.button(node, x + room - w if end else x, y))
            return h
        p = node["props"]
        pl, pr, pt, pb = self.padding(p)
        y0 = y + self.gap * p.get("marginTop", 0)
        inner = room - pl - pr
        kids = node["kids"]
        if p.get("flexDirection") == "column":
            cy = y0 + pt
            for i, kid in enumerate(kids):
                cy += self.place(kid, x + pl, cy, inner, out)
                if i < len(kids) - 1:
                    cy += self.gap * p.get("rowGap", 0)
            cy += pb
            if p.get("borderStyle"):
                out.insert(0, self.frame(x, y0, room, cy - y0, TONES.get(p.get("borderColor"), self.dim)))
            return cy - y
        # A row.
        gap = self.cw * p.get("columnGap", 0)
        sizes = [self.measure(k, inner) for k in kids]
        used = sum(s[0] for s in sizes) + gap * max(0, len(kids) - 1)
        tallest = max([s[1] for s in sizes] or [0])
        if p.get("flexWrap") == "wrap" and used > inner:
            # Each on a line of its own, from the start.
            cy = y0
            for i, kid in enumerate(kids):
                cy += self.place(kid, x + pl, cy, inner, out) + (self.wrap_gap if i < len(kids) - 1 else 0)
            return cy - y
        if p.get("justifyContent") == "space-between" and len(kids) == 2:
            self.place(kids[0], x + pl, y0 + (tallest - sizes[0][1]) / 2, inner, out)
            self.place(kids[1], x + pl, y0 + (tallest - sizes[1][1]) / 2, inner, out, end=True)
            return y0 + tallest - y
        runs = [self.inline(k) for k in kids]
        if kids and all(r is not None for r in runs):
            # Text after text: one line, the gap between them part of it.
            joined = []
            for i, r in enumerate(runs):
                joined += [("GAP", gap, False, 0)] if i else []
                joined += r
            out.append(self.line(joined, x + pl + inner if end else x + pl, y0, end))
            return y0 + self.lh - y
        cx = x + pl + inner - used if end else x + pl
        for kid, (w, h) in zip(kids, sizes):
            self.place(kid, cx, y0 + (tallest - h) / 2, w, out)
            cx += w + gap
        return y0 + tallest - y


class Terminal(Surface):
    """The character grid: every run pinned to its cells."""

    cw = 7.8
    lh = 20.0
    gap = 20.0
    wrap_gap = 0.0
    text = T_TEXT
    dim = T_DIM
    sizes = {None: 13, "heading": 13, "caption": 13}
    border_x = 7.8
    border_y = 20.0
    bar_height = 20.0

    def width(self, text, size, bold):
        return len(text) * self.cw

    def bar_width(self, node):
        return sum(len(t) for t, *_ in self.spans(node)) * self.cw

    def bar(self, node, x, y):
        out = []
        for text, color, _, _ in self.spans(node):
            w = len(text) * self.cw
            out.append(f'<rect x="{x:.1f}" y="{y + 3:.1f}" width="{w:.1f}" height="{self.lh - 6:.1f}" fill="{color}" shape-rendering="crispEdges"/>')
            x += w
        return "".join(out)

    def button_spans(self, node):
        p = node["props"]
        if p.get("plain"):
            if node["kids"]:
                return self.spans({"tag": "Text", "props": {}, "kids": node["kids"]})
            label = [(p["label"], self.dim if p.get("dimColor") else self.text, False, 13)]
            return ([(p["hotkey"], ACCENT, False, 13), (": ", label[0][1], False, 13)] if p.get("hotkey") else []) + label
        return [(f'[ {p["label"]} ]', ACCENT if p.get("variant") == "primary" else self.text, True, 13)]

    def line(self, spans, x, y, end):
        """Runs from `x`, or ending there: each in its cells."""
        cells = sum(g / self.cw if t == "GAP" else len(t) for t, g, *_ in spans)
        cx = x - cells * self.cw if end else x
        out = []
        for text, color, bold, _ in spans:
            if text == "GAP":
                cx += color  # a gap carries its width where a run has its color
                continue
            body = text.strip(" ")
            if body:
                lead = len(text) - len(text.lstrip(" "))
                weight = ' font-weight="700"' if bold else ""
                out.append(f'<text x="{cx + lead * self.cw:.1f}" y="{y + 14.5:.1f}" textLength="{len(body) * self.cw:.1f}" '
                           f'lengthAdjust="spacingAndGlyphs" font-size="13" fill="{color}"{weight} xml:space="preserve">{escape(body)}</text>')
            cx += len(text) * self.cw
        return "".join(out)

    def frame(self, x, y, w, h, color):
        return (f'<rect x="{x + self.cw / 2:.1f}" y="{y + self.lh / 2:.1f}" width="{w - self.cw:.1f}" height="{h - self.lh:.1f}" '
                f'rx="6" fill="none" stroke="{color}" stroke-opacity="0.85"/>')


class Desktop(Surface):
    """The desktop app: a proportional font, native buttons."""

    cw = 8.0
    lh = 22.0
    gap = 14.0
    wrap_gap = 10.0
    text = D_TEXT
    dim = D_DIM
    sizes = {None: 13.5, "heading": 18, "caption": 12}
    border_x = 6.0
    border_y = 12.0
    bar_height = 22.0

    def width(self, text, size, bold):
        return sans_width(text, size, bold)

    def bar_width(self, node):
        return sum(len(t) for t, *_ in self.spans(node)) * self.cw

    def bar(self, node, x, y):
        # One rounded bar, a segment for each worktree's share.
        spans = self.spans(node)
        total = sum(len(t) for t, *_ in spans) * self.cw
        clip = f"bar{int(x)}-{int(y)}"
        out = [f'<clipPath id="{clip}"><rect x="{x:.1f}" y="{y + 6:.1f}" width="{total:.1f}" height="10" rx="5"/></clipPath><g clip-path="url(#{clip})">']
        for text, color, _, _ in spans:
            w = len(text) * self.cw
            out.append(f'<rect x="{x:.1f}" y="{y + 6:.1f}" width="{w - 2:.1f}" height="10" fill="{color}"/>')
            x += w
        return "".join(out) + "</g>"

    def button_spans(self, node):
        # A name to press is drawn as its text; every other button is a native one.
        if node["props"].get("plain") and node["kids"]:
            return self.spans({"tag": "Text", "props": {}, "kids": node["kids"]})
        return None

    def button_size(self, node):
        p = node["props"]
        quiet = p.get("plain")
        return sans_width(p["label"], 12 if quiet else 12.5) + (20 if quiet else 30), 24 if quiet else 30

    def button(self, node, x, y):
        p = node["props"]
        w, h = self.button_size(node)
        if p.get("plain"):
            return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="7" fill="{D_RAISED}" stroke="{D_EDGE}"/>'
                    f'<text x="{x + w / 2:.1f}" y="{y + 16:.1f}" font-size="12" text-anchor="middle" fill="{D_DIM}">{escape(p["label"])}</text>')
        main = p.get("variant") == "primary"
        return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="8" fill="{CLAUDE if main else D_RAISED}" stroke="{CLAUDE if main else D_EDGE}"/>'
                f'<text x="{x + w / 2:.1f}" y="{y + 19.5:.1f}" font-size="12.5" text-anchor="middle" fill="{"#ffffff" if main else D_TEXT}" '
                f'font-weight="{600 if main else 500}">{escape(p["label"])}</text>')

    def line(self, spans, x, y, end):
        """Runs in one <text>, so each follows the last whatever the font; anchored at its end when `end`."""
        size = max((s[3] for s in spans if s[0] != "GAP"), default=13.5)
        body, dx = [], 0
        for text, color, bold, own in spans:
            if text == "GAP":
                dx += color
                continue
            if not text:
                continue
            attrs = f' fill="{color}"' + (' font-weight="650"' if bold else "") + (f' font-size="{own}"' if own != size else "")
            if dx:
                attrs += f' dx="{dx:.0f}"'
                dx = 0
            body.append(f"<tspan{attrs}>{escape(text)}</tspan>")
        anchor = ' text-anchor="end"' if end else ""
        return (f'<text x="{x:.1f}" y="{y + self.lh / 2 + size * 0.36:.1f}" font-size="{size}"{anchor} xml:space="preserve" '
                f'style="font-variant-numeric:tabular-nums">{"".join(body)}</text>')

    def frame(self, x, y, w, h, color):
        return (f'<rect x="{x + 0.5:.1f}" y="{y + 0.5:.1f}" width="{w - 1:.1f}" height="{h - 1:.1f}" rx="10" '
                f'fill="none" stroke="{color}" stroke-opacity="0.8"/>')


def lay(surface, tree, x, y, room):
    """`tree` set at (x, y) in `room` px: its markup and its height."""
    out = []
    h = surface.place(tree, x, y, room, out)
    return "".join(out), h


# ---------------------------------------------------------------- the desktop app


def say(x, y, text, size=13.5, color=D_TEXT, weight=None, anchor=None):
    w = f' font-weight="{weight}"' if weight else ""
    a = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}"{w}{a}>{escape(text)}</text>'


def desktop_window(w, h, title):
    return (f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="{D_BG}" stroke="{D_EDGE}"/>'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="38" rx="12" fill="{D_CHROME}"/>'
            f'<rect x="0.5" y="26" width="{w - 1}" height="13" fill="{D_CHROME}"/>'
            + "".join(f'<circle cx="{20 + i * 20}" cy="19" r="6" fill="{c}"/>' for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")))
            + f'<text x="{w / 2}" y="24" text-anchor="middle" font-size="12.5" fill="{D_DIM}">{escape(title)}</text>')


def preview_desktop(data):
    surface = Desktop()
    pad = 14
    pane_w = data["columns"]["desktop"] * surface.cw + 2 * pad
    convo_w = 452
    w = int(convo_w + pane_w + 1)
    pane, pane_h = lay(surface, data["desktop"], convo_w + pad, 88, pane_w - 2 * pad)
    h = int(88 + pane_h + 22)
    body = [desktop_window(w, h, "my-app · Add retries to the upload client")]

    # The conversation: Claude at work in one of the worktrees.
    x = 28
    y = 74
    body.append(f'<rect x="{convo_w - 28 - 372}" y="{y - 20}" width="372" height="34" rx="17" fill="{D_BUBBLE}"/>')
    body.append(say(convo_w - 28 - 356, y + 2, "Add retries to the upload client, then run the tests"))
    y += 44
    body.append(say(x, y, "I'll add exponential backoff to uploadChunk, then run"))
    y += 21
    body.append(say(x, y, "the suite."))
    y += 32
    for verb, what, note in (("Read", "src/upload/client.ts", "212 lines"),
                             ("Edit", "src/upload/client.ts", "+38 −6"),
                             ("Bash", "npm test", "running…")):
        body.append(f'<circle cx="{x + 4}" cy="{y - 4}" r="3.5" fill="{CLAUDE if note == "running…" else "#4eba65"}"/>')
        body.append(say(x + 16, y, verb, 13, D_TEXT, 600))
        body.append(say(x + 56, y, what, 13, D_DIM))
        body.append(say(convo_w - 28, y, note, 12, D_DIM, anchor="end"))
        y += 26
    y += 8
    body.append(say(x, y, "✻", 14, CLAUDE))
    body.append(say(x + 18, y, "Running 412 tests… 1m 48s", 13, D_DIM))
    prompt_y = h - 66
    body.append(f'<rect x="{x - 6}" y="{prompt_y}" width="{convo_w - 2 * x + 12}" height="44" rx="12" fill="{D_CHROME}" stroke="{D_EDGE}"/>')
    body.append(say(x + 10, prompt_y + 27, "Reply to Claude…", 13.5, D_DIM))

    # The pane, docked beside it, under its title.
    px = convo_w
    body.append(f'<rect x="{px}" y="39" width="{pane_w}" height="{h - 40}" fill="{D_PANEL}"/>')
    body.append(f'<line x1="{px + 0.5}" x2="{px + 0.5}" y1="39" y2="{h - 1}" stroke="{D_EDGE}"/>')
    body.append(say(px + pad + surface.cw, 63, "Worktrees", 13, D_TEXT, 600))
    body.append(f'<path d="M{w - 30} 54l8 8m0-8l-8 8" stroke="{D_DIM}" stroke-width="1.6" stroke-linecap="round"/>')
    body.append(f'<line x1="{px + 1}" x2="{w - 1}" y1="76.5" y2="76.5" stroke="{D_EDGE}"/>')
    body.append(pane)

    title = ("The Claude desktop app. On the left Claude is at work in a worktree, running the tests. Docked on the "
             "right, the worktrees pane for my-app: 13.5 GB in a bar split by worktree and colored by staleness, and "
             "7 worktrees, 2 stale, 7.1 GB to reclaim. Then each worktree with a dot, its size and a Remove button: "
             "main, the main worktree, 1.8 GB; old-experiment, folder missing; spike/graphql, very stale, 3 months "
             "ago, 12 changes, 4.2 GB; feature/rate-limit, stale, 3 weeks ago, 2.9 GB, opened to show its path, its "
             "last commit and Claude session, and that it is clean with its remote branch deleted; "
             "fix/flaky-cart-test, idle, 940 MB; checkout-redesign, in use by another Claude session, 2.4 GB; and "
             "claude/upload-retries, marked you're here, 1.3 GB. Below: Refresh, By size and Prune 1.")
    return svg(w, h, "".join(body), title)


def preview_remove(data):
    """Remove's question, as the pane asks it, side by side for two worktrees: a clean one, and one with changes that is in use."""
    surface = Desktop()
    card_w = data["columns"]["desktop"] * surface.cw
    pad = 28
    gap = 56
    tallest = max(lay(surface, q, 0, 0, card_w)[1] for q in data["questions"])
    w = int(2 * card_w + gap + 2 * pad)
    h = int(tallest + 2 * pad)
    body = [f'<rect width="{w}" height="{h}" rx="14" fill="{D_PANEL}"/>']
    for i, q in enumerate(data["questions"]):
        body.append(lay(surface, q, pad + i * (card_w + gap), pad, card_w)[0])
    title = ("Remove, asked once more, for two worktrees. feature/rate-limit, stale, 3 weeks ago, 2.9 GB: Remove "
             "feature/rate-limit? Deletes the folder, frees 2.9 GB, the branch stays; buttons Remove and Cancel. "
             "checkout-redesign, in use, 2.4 GB: Remove checkout-redesign? Deletes the folder, frees 2.4 GB, the "
             "branch stays; two warnings, 7 uncommitted changes will be lost and a Claude session is working in it; "
             "buttons Discard & remove and Cancel.")
    return svg(w, h, "".join(body), title)


# ---------------------------------------------------------------- the terminal


def preview_cli(data):
    surface = Terminal()
    cw, lh = surface.cw, surface.lh
    cols = data["columns"]["terminal"]
    x0 = 18
    w = int((cols + 4) * cw + 2 * x0)
    top = 52
    mono = lambda x, y, text, color=T_TEXT: (  # noqa: E731
        f'<text x="{x:.1f}" y="{y:.1f}" textLength="{len(text) * cw:.1f}" lengthAdjust="spacingAndGlyphs" '
        f'font-size="13" fill="{color}">{escape(text)}</text>')
    body = [mono(x0, top, "> /worktree"), mono(x0, top + lh, "  ⎿  worktrees: Opened the worktrees pane.", T_DIM)]
    # The pane, inline above the prompt, in its rounded frame.
    fy = top + lh * 2
    pane, pane_h = lay(surface, data["terminal"], x0 + cw, fy + 12, cols * cw + 2 * cw)
    fh = pane_h + 24
    body.append(f'<rect x="{x0 - 4}" y="{fy}" width="{(cols + 4) * cw + 8:.1f}" height="{fh:.1f}" rx="8" fill="none" stroke="{T_DIM}" stroke-opacity="0.7"/>')
    body.append(pane)
    close = x0 - 4 + (cols + 4) * cw + 8 - 3 * cw
    body.append(f'<rect x="{close - cw / 2:.1f}" y="{fy - 8}" width="{2 * cw:.1f}" height="16" fill="{T_BG}"/>')
    body.append(f'<text x="{close + cw / 2:.1f}" y="{fy + 4.5}" text-anchor="middle" font-size="13" fill="{T_DIM}">✕</text>')
    py = fy + fh + 18
    body.append(f'<rect x="{x0 - 6}" y="{py:.1f}" width="{(cols + 4) * cw + 12:.1f}" height="30" rx="6" fill="none" stroke="{T_DIM}" stroke-opacity="0.6"/>')
    body.append(mono(x0, py + 20, ">", T_DIM))
    h = int(py + 46)
    frame = (f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{T_BG}" stroke="{T_EDGE}"/>'
             f'<rect x="0.5" y="0.5" width="{w - 1}" height="30" rx="10" fill="{T_CHROME}"/>'
             f'<rect x="0.5" y="20" width="{w - 1}" height="11" fill="{T_CHROME}"/>'
             + "".join(f'<circle cx="{18 + i * 18}" cy="16" r="5.5" fill="{c}"/>' for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")))
             + f'<text x="{w / 2}" y="20" text-anchor="middle" fill="{T_DIM}" font-family="{SANS}" font-size="12">claude — my-app</text>')
    title = ("A Claude Code terminal after /worktree. Above the prompt, the pane: my-app, 13.5 GB, a bar of where the "
             "disk goes colored by staleness, and 7 worktrees, 2 stale, 7.1 GB to reclaim. Then a worktree every two "
             "lines, with a colored dot, its size, and what matters: main, the main worktree, active 5h ago; "
             "old-experiment, folder missing; spike/graphql, very stale, 3mo ago, 12 changes, 3 ahead, 4.2 GB; "
             "feature/rate-limit, stale, 3w ago, 2.9 GB; fix/flaky-cart-test, idle, 6d ago; checkout-redesign, in "
             "use, 7 changes; claude/upload-retries, you're here, 4 changes. Remove is at the end of each line that "
             "can go, and r: Refresh, s: By size and p: Prune 1 are under the list.")
    return svg(w, h, frame + "".join(body), title, font=FONT)


def main():
    data = art()
    os.makedirs(OUT, exist_ok=True)
    for name, draw in (("preview-desktop.svg", preview_desktop), ("preview-cli.svg", preview_cli), ("preview-remove.svg", preview_remove)):
        with open(os.path.join(OUT, name), "w") as f:
            f.write(draw(data))
        print(f"wrote plugins/worktrees/assets/{name}")


if __name__ == "__main__":
    main()
