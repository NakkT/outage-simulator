"""Draws the tables, bars, step cards and line charts of the report from data.json."""

import json
import math

import js
from jsffi import create_proxy

with open("data.json") as results_file:
    stored = json.loads(results_file.read())
DATA = stored["results"]
SECURITY = stored["security"]

DAY, BUCKET = 1200, 10
BANDS = [(403, 553, "zone-a down"), (800, 950, "3× traffic")]
BY_KEY = {d["key"]: d for d in DATA}
CAUSE = {"no healthy server": "No healthy server", "load balancer down": "Load balancer down",
         "server error": "Server errors", "overloaded": "Overload"}
document = js.document


def round_half_up(n):
    return int(math.floor(n + 0.5))


def fmt_int(n):
    return "{:,}".format(round_half_up(n))


def fixed(value, places):
    """Text with that many decimals, rounded the way the browser rounds."""
    return js.Number.prototype.toFixed.call(value, places)


def plain(value):
    """A number as the browser writes it: 1, not 1.0."""
    return js.String(value)


def fmt_pct(a, places):
    return fixed(a * 100, places) + "%"


def status(a):
    if a >= 0.995:
        return "good", "Operational"
    if a >= 0.9:
        return "warn", "Partial outage"
    return "crit", "Major outage"


def top_cause(d):
    failures = d["failures"]
    return CAUSE[max(failures, key=lambda cause: failures[cause])] if failures else "None"


def make(tag, class_name=None, text=None):
    element = document.createElement(tag)
    if class_name is not None:
        element.className = class_name
    if text is not None:
        element.textContent = text
    return element


def on(element, event, handler):
    element.addEventListener(event, create_proxy(handler))


def find_all(selector, inside=None):
    found = (inside or document).querySelectorAll(selector)
    return [found.item(i) for i in range(found.length)]


# Tooltip ----------------------------------------------------------------
tip = document.getElementById("tip")


def show_tip(x, y, title, rows):
    """Each row is (value, label, whether it gets the color key)."""
    tip.replaceChildren()
    tip.append(make("div", "t-title", title))
    for value, label, key in rows:
        row = make("div", "t-row")
        if key:
            row.append(make("i"))
        row.append(make("b", text=value), make("span", text=label))
        tip.append(row)
    tip.hidden = False
    width, height = tip.offsetWidth, tip.offsetHeight
    left, top = x + 14, y - height - 12
    if left + width > js.window.innerWidth - 8:
        left = x - width - 14
    if left < 8:
        left = 8
    if top < 8:
        top = y + 16
    tip.style.left = plain(left) + "px"
    tip.style.top = plain(top) + "px"


def hide_tip(event=None):
    tip.hidden = True


# Status pills, stats, table, bars ---------------------------------------
def pill(element, d):
    state, label = status(d["availability"])
    element.dataset.s = state
    element.replaceChildren()
    element.append(make("i"), document.createTextNode(label))


table_body = document.getElementById("results-body")
for d in DATA:
    row = make("tr")
    cells = [d["name"], None, fmt_pct(d["availability"], 2), fmt_int(d["downtime_s"]) + " s",
             fmt_int(d["failed_requests"]), top_cause(d)]
    for i, content in enumerate(cells):
        cell = make("td")
        if 2 <= i <= 4:
            cell.className = "num"
        if i == 1:
            badge = make("span", "pill")
            pill(badge, d)
            cell.append(badge)
        else:
            cell.textContent = content
        row.append(cell)
    table_body.append(row)

bars = document.getElementById("bars")
BAR_MAX = 30000


def add_bar(d):
    row = make("div", "bar-row")
    row.tabIndex = 0
    row.setAttribute("aria-label", "%s: %s failed requests, %s served" % (
        d["name"], fmt_int(d["failed_requests"]), fmt_pct(d["availability"], 2)))
    name = make("span", "bar-name", d["name"])
    track = make("div", "bar-track")
    width = plain(d["failed_requests"] / BAR_MAX * 100)
    bar = make("div", "bar")
    bar.style.width = width + "%"
    value = make("span", "bar-val", fmt_int(d["failed_requests"]))
    value.style.left = "calc(%s%% + 6px)" % width
    track.append(bar, value)
    row.append(name, track)
    bars.append(row)

    def rows():
        return [(fmt_int(d["failed_requests"]), "failed requests", True),
                (fmt_pct(d["availability"], 2), "served", False),
                (fmt_int(d["downtime_s"]) + " s", "downtime", False)]

    def focused(event):
        box = bar.getBoundingClientRect()
        show_tip(box.right, box.top, d["name"], rows())

    on(row, "pointermove", lambda e: show_tip(e.clientX, e.clientY, d["name"], rows()))
    on(row, "pointerleave", hide_tip)
    on(row, "focus", focused)
    on(row, "blur", hide_tip)


for d in DATA:
    add_bar(d)


# Security ----------------------------------------------------------------
def held_time(setup):
    if not setup["broken"]:
        return "Held for the full hour"
    t = max(s["broken_at"] for s in setup["servers"] if s["broken_at"] is not None)
    if t < 1:
        return "Under 1 second"
    return "%s seconds" % plain(t) if t < 60 else "%d minutes" % round_half_up(t / 60)


def render_security():
    section = document.getElementById("security")
    if not SECURITY:
        section.hidden = True
        return
    document.getElementById("sec-sub").textContent = (
        "The attacker tries %d likely passwords at %d guesses per second against each server, "
        "for up to an hour. Every setup faces the same attack."
        % (SECURITY["wordlist_size"], SECURITY["guesses_per_second"]))
    body = document.getElementById("sec-body")
    for setup in SECURITY["setups"]:
        row = make("tr")
        name = make("td", text=setup["name"])
        chips = make("td")
        wrap = make("div", "sec-chips")
        for server in setup["servers"]:
            chip = make("span")
            broken = server["broken_at"] is not None
            chip.className = "srv " + ("broken" if broken else "held")
            chip.title = ("%s broken into at %s s" % (server["name"], plain(server["broken_at"]))
                          if broken else server["name"] + " held")
            chip.append(make("b", text="✕" if broken else "✓"), document.createTextNode(server["name"]))
            wrap.append(chip)
        chips.append(wrap)
        result = make("td")
        badge = make("span", "pill")
        badge.dataset.s = "crit" if setup["broken"] else "good"
        badge.append(make("i"), document.createTextNode("%d of %d broken into" % (setup["broken"], len(setup["servers"]))))
        result.append(badge)
        row.append(name, chips, result, make("td", text=held_time(setup)),
                   make("td", "num", fmt_int(setup["guesses"])), make("td", "num", fmt_int(setup["lockouts"])))
        body.append(row)


render_security()


# Line chart --------------------------------------------------------------
NS = "http://www.w3.org/2000/svg"
TEXT_STYLE = {"fill": "var(--muted)", "font-size": 11, "font-family": "var(--mono)"}


def line_chart(host, d, series):
    values = d[series]
    is_servers = series == "servers_timeline"
    y_max = 12 if is_servers else 1
    y_ticks = [0, 6, 12] if is_servers else [0, 0.5, 1]
    failures = [] if is_servers else [e for e in d["events"] if e[1] in ("crash", "gray failure")]
    if is_servers:
        label = "Servers serving traffic over the 20-minute test for %s, between %s and %s." % (
            d["name"], plain(min(values)), plain(max(values)))
    else:
        label = "Share of requests served over the 20-minute test for %s. Lowest 10-second window: %s." % (
            d["name"], fmt_pct(min(values), 0))
    state = {"active": None, "width": 0}

    def y_label(v):
        return plain(v) if is_servers else "%d%%" % round_half_up(v * 100)

    def draw():
        full_width = max(260, host.clientWidth)
        height = int(host.getAttribute("data-h") or 150)
        left, right, top, bottom = 38, 8, 26, 24
        inner_w, inner_h = full_width - left - right, height - top - bottom

        def x(t):
            return left + t / DAY * inner_w

        def y(v):
            return top + inner_h - v / y_max * inner_h

        svg = document.createElementNS(NS, "svg")
        svg.setAttribute("width", plain(full_width))
        svg.setAttribute("height", plain(height))
        svg.setAttribute("viewBox", "0 0 %s %d" % (plain(full_width), height))
        svg.setAttribute("role", "img")
        svg.setAttribute("aria-label", label + " Use left and right arrow keys to read values.")
        svg.setAttribute("tabindex", "0")

        def add(tag, attributes, text=None):
            node = document.createElementNS(NS, tag)
            for key, v in attributes.items():
                v = v if isinstance(v, str) else plain(v)
                if v.startswith("var("):
                    node.style.setProperty(key, v)
                else:
                    node.setAttribute(key, v)
            if text is not None:
                node.textContent = text
            svg.append(node)
            return node

        def add_text(content, attributes):
            attributes.update(TEXT_STYLE)
            add("text", attributes, content)

        for a, b, band_label in BANDS:
            add("rect", {"x": x(a), "y": top, "width": x(b) - x(a), "height": inner_h, "fill": "var(--band)"})
            add_text(band_label, {"x": x(a) + 2, "y": top - 14})
        for v in y_ticks:
            add("line", {"x1": left, "x2": left + inner_w, "y1": y(v), "y2": y(v),
                         "stroke": "var(--axis)" if v == 0 else "var(--rule)", "stroke-width": 1})
            add_text(y_label(v), {"x": left - 6, "y": y(v) + 4, "text-anchor": "end"})
        marks = [(0, "0"), (300, "5 min"), (600, "10 min"), (900, "15 min"), (1200, "20 min")]
        for i, (t, mark) in enumerate(marks):
            anchor = "start" if i == 0 else "end" if i == len(marks) - 1 else "middle"
            add_text(mark, {"x": x(t), "y": height - 6, "text-anchor": anchor})
        for event in failures:
            t = event[0]
            add("path", {"d": "M%s,%s L%s,%s L%s,%s Z" % (
                plain(x(t) - 3.5), plain(top - 7), plain(x(t) + 3.5), plain(top - 7), plain(x(t)), plain(top - 1)),
                "fill": "var(--muted)"})
        points = [(x(i * BUCKET + BUCKET / 2), y(v)) for i, v in enumerate(values)]
        line = "".join([("L" if i else "M") + fixed(px, 1) + "," + fixed(py, 1) for i, (px, py) in enumerate(points)])
        base = plain(y(0))
        add("path", {"d": "%sL%s,%sL%s,%sZ" % (line, fixed(points[-1][0], 1), base, fixed(points[0][0], 1), base),
                     "fill": "var(--series-wash)"})
        add("path", {"d": line, "fill": "none", "stroke": "var(--series)", "stroke-width": 2,
                     "stroke-linejoin": "round", "stroke-linecap": "round"})

        cross = add("line", {"y1": top, "y2": top + inner_h, "stroke": "var(--ink-2)", "stroke-width": 1,
                             "visibility": "hidden"})
        dot = add("circle", {"r": 4.5, "fill": "var(--series)", "stroke": "var(--surface)", "stroke-width": 2,
                             "visibility": "hidden"})
        hit = add("rect", {"x": left, "y": 0, "width": inner_w, "height": height, "fill": "transparent"})

        def show(i, cx=None, cy=None):
            state["active"] = i
            px, py = points[i]
            cross.setAttribute("x1", plain(px))
            cross.setAttribute("x2", plain(px))
            cross.setAttribute("visibility", "visible")
            dot.setAttribute("cx", plain(px))
            dot.setAttribute("cy", plain(py))
            dot.setAttribute("visibility", "visible")
            v = values[i]
            title = "%d–%d s" % (i * BUCKET, (i + 1) * BUCKET)
            if is_servers:
                rows = [(plain(v), "servers serving", True)]
            else:
                rows = [(fmt_pct(v, 1), "of requests served", True),
                        (plain(d["servers_timeline"][i]), "servers serving", False)]
            if cx is None:
                box = svg.getBoundingClientRect()
                cx, cy = box.left + px, box.top + py
            show_tip(cx, cy, title, rows)

        def clear(event=None):
            state["active"] = None
            cross.setAttribute("visibility", "hidden")
            dot.setAttribute("visibility", "hidden")
            hide_tip()

        def index_at(client_x):
            box = svg.getBoundingClientRect()
            return max(0, min(len(values) - 1, math.floor((client_x - box.left - left) / inner_w * len(values))))

        def focused(event):
            show(values.index(min(values)) if state["active"] is None else state["active"])

        def key_pressed(event):
            if event.key not in ("ArrowLeft", "ArrowRight"):
                return
            event.preventDefault()
            step = 1 if event.key == "ArrowRight" else -1
            show(max(0, min(len(values) - 1, (state["active"] or 0) + step)))

        on(hit, "pointermove", lambda e: show(index_at(e.clientX), e.clientX, e.clientY))
        on(hit, "pointerleave", clear)
        on(svg, "focus", focused)
        on(svg, "blur", clear)
        on(svg, "keydown", key_pressed)
        host.replaceChildren(svg)

    def resized(*ignored):
        if host.clientWidth != state["width"]:
            state["width"] = host.clientWidth
            draw()

    draw()
    state["width"] = host.clientWidth
    js.ResizeObserver.new(create_proxy(resized)).observe(host)


# Step cards --------------------------------------------------------------
for index, step in enumerate(find_all(".step")):
    d = BY_KEY[step.dataset.scn]
    pill(step.querySelector(".pill"), d)
    previous = DATA[index - 1] if index > 0 else None
    stats = step.querySelector(".stats")
    items = [
        (fmt_pct(d["availability"], 2 if d["availability"] > 0.99 else 1), "requests served",
         (d["availability"] - previous["availability"]) * 100 if previous else None, " pts", 1),
        (fmt_int(d["downtime_s"]) + " s", "downtime",
         d["downtime_s"] - previous["downtime_s"] if previous else None, " s", 0),
        (fmt_int(d["failed_requests"]), "failed requests",
         d["failed_requests"] - previous["failed_requests"] if previous else None, "", 0),
    ]
    for value, label, delta, unit, places in items:
        box = make("div")
        box.append(make("b", text=value), make("span", text=label))
        if delta is not None:
            amount = fixed(abs(delta), places) if places else fmt_int(abs(delta))
            box.append(make("em", text=("+" if delta >= 0 else "−") + amount + unit + " vs step " + str(index)))
        stats.append(box)
    for chart in find_all(".chart", step):
        line_chart(chart, d, chart.dataset.series)
