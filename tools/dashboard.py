"""Balance dashboard: one page with the numbers that say whether the game is fair.

Runs the bot soak (whole games played by the auto-player), the guardian simulator and the wild-pair
simulator in parallel, then writes:

    reports/balance.json   every number, for comparing later
    reports/balance.html   the dashboard (self-contained: open it in any browser)

    python3 tools/dashboard.py                       # the full run (a few minutes)
    python3 tools/dashboard.py --quick               # smaller samples, for a quick look
    python3 tools/dashboard.py --baseline old.json   # show what changed since an earlier run
    python3 tools/dashboard.py --render balance.json # redraw the page from saved numbers
    python3 tools/dashboard.py --check               # fail if a guardian is clearly out of range (CI)

With data packs in $DEEPBOUND_MODS_DIR, the numbers include them (the page says which).
"""
import argparse
import datetime
import html
import json
import os
import statistics
import subprocess
import sys
import tempfile
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
os.environ.setdefault("DEEPBOUND_SAVE_DIR", tempfile.mkdtemp(prefix="deepbound-dash-"))

GUARDIAN_TARGET = (40, 70)      # % of fights a typical party at that depth should win
PAIR_TARGET = (1.5, 2.5)        # a wild pair should cost about twice a single fight (it pays twice)
RARITIES = ["Common", "Uncommon", "Rare", "Very Rare", "Legendary"]


def wilson(pct, n, z=1.96):
    """The 95% range a win rate of pct% over n fights could really be (Wilson score interval), in %."""
    if not n:
        return 0.0, 100.0
    p = pct / 100.0
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return 100.0 * max(0.0, mid - half), 100.0 * min(1.0, mid + half)


def guardian_state(g):
    """'too hard' / 'too easy' only when the whole likely range is outside the target; 'watch' when the
    measured rate is outside but chance could explain it; else 'on target'."""
    lo, hi = GUARDIAN_TARGET
    clo, chi = g.get("ci") or wilson(g["win"], g["n"])
    if chi < lo:
        return "too hard"
    if clo > hi:
        return "too easy"
    if not lo <= g["win"] <= hi:
        return "watch"
    return "on target"


# ==================================================================== collecting
def boss_job(args):
    sid, floor, n, seed = args
    import bosssim as BS
    from deepbound import species as SP
    BS.RNG.seed(seed)
    wins, rounds = 0, []
    for _ in range(n):
        res, rd = BS.trial(sid, floor)
        wins += res == "win"
        rounds.append(rd)
    return dict(floor=floor, sid=sid, name=SP.SPECIES[sid]["name"], n=n, win=100.0 * wins / n,
                ci=wilson(100.0 * wins / n, n), rounds=statistics.mean(rounds), party_level=BS.party_level(floor))


def pack_job(args):
    floor, n, seed = args
    import packsim as PS
    PS.RNG.seed(seed)
    out = dict(floor=floor, n=n)
    for pack in (False, True):
        rs = [PS.trial(floor, pack) for _ in range(n)]
        out["pair" if pack else "single"] = dict(lost=100.0 * sum(r[0] == "lose" for r in rs) / n,
                                                 hp=100.0 * statistics.mean(r[1] for r in rs),
                                                 faints=statistics.mean(r[2] for r in rs),
                                                 rounds=statistics.mean(r[3] for r in rs))
    out["ratio"] = out["pair"]["hp"] / max(0.1, out["single"]["hp"])
    return out


def soak_job(args):
    import botsoak
    return botsoak.soak(args)


def _add_rows(into, rows):
    for k, v in rows.items():
        cur = into.setdefault(str(k), [0] * len(v))
        for i, x in enumerate(v):
            cur[i] += x


def collect(a):
    import botsoak
    from deepbound import species as SP
    from deepbound.datafiles import active
    seeds = botsoak.seeds(a.seeds)
    boss_jobs = [(sid, fl, a.boss, 1000 + fl * 7 + i) for fl in sorted(SP.BOSSES)
                 for i, sid in enumerate(SP.BOSSES[fl])]
    pack_jobs = [(fl, a.pack, 77 + fl) for fl in a.pack_floors]
    with Pool(a.jobs) as pool:
        soak_async = pool.map_async(soak_job, [(s, a.steps) for s in seeds])
        boss_async = pool.map_async(boss_job, boss_jobs)
        pack_async = pool.map_async(pack_job, pack_jobs)
        reports, guardians, packs = soak_async.get(), boss_async.get(), pack_async.get()
    types, floors, binds, ends, wild, banked = {}, {}, {}, {}, {}, []
    for r in reports:
        for (mode, kind, res), n in r["results"].items():
            t = types.setdefault("%s %s" % (mode, kind), {})
            t[res] = t.get(res, 0) + n
        _add_rows(floors, r["floors"])
        _add_rows(binds, r["binds"])
        _add_rows(ends, r["ends"])
        _add_rows(wild, r["wild"])
        banked += r["banked"]
    battles = sum(sum(t.values()) for k, t in types.items() if k.endswith("wild"))
    lost = sum(t.get("lose", 0) for k, t in types.items() if k.endswith("wild"))
    throws = sum(v[0] for v in binds.values())
    held = sum(v[1] for v in binds.values())
    deadliest = sorted(([sid, SP.SPECIES[sid]["name"], SP.SPECIES[sid]["rarity"], b, l]
                        for sid, (b, l) in wild.items() if b >= 10),
                       key=lambda r: (-r[4] / r[3], -r[3]))[:12]
    try:
        commit = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True,
                                text=True).stdout.strip()
    except OSError:
        commit = ""
    return dict(
        meta=dict(date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), commit=commit, seeds=a.seeds,
                  steps=a.steps, boss_n=a.boss, pack_n=a.pack, packs=[p["name"] for p in active()]),
        kpi=dict(wild_loss=100.0 * lost / max(1, battles),
                 guardian_win=statistics.mean(g["win"] for g in guardians),
                 bind_hold=100.0 * held / max(1, throws),
                 deepest=statistics.mean(r["deepest"] for r in reports),
                 banked=statistics.median(banked) if banked else 0),
        seeds=[dict(seed=r["seed"], deepest=r["deepest"], runs=r["runs"], rank=r["rank"],
                    crash=r["crash"] or "") for r in reports],
        types=types, floors=floors, binds=binds, ends=ends, deadliest=deadliest,
        guardians=guardians, packs=packs)


# ==================================================================== drawing
CSS = """
.viz-root {
  color-scheme: light;
  --surface-1: #ffffff; --page: #f9f9f9; --text-primary: #191919; --text-secondary: #666666;
  --grid: #e7e7e7; --axis: #c2c2c2; --border: rgba(11,11,11,0.10); --band: #efefef;
  --series-1: #257de0; --series-2: #f47230; --critical: #dc3c3d; --warning: #fbb315;
}
@media (prefers-color-scheme: dark) {
  :root:where(:not([data-theme="light"])) .viz-root {
    color-scheme: dark;
    --surface-1: #191919; --page: #0b0b0b; --text-primary: #efefef; --text-secondary: #9c9c9c;
    --grid: #303030; --axis: #474747; --border: rgba(255,255,255,0.10); --band: #383838;
    --series-1: #338ced; --series-2: #e76624;
  }
}
:root[data-theme="dark"] .viz-root {
  color-scheme: dark;
  --surface-1: #191919; --page: #0b0b0b; --text-primary: #efefef; --text-secondary: #9c9c9c;
  --grid: #303030; --axis: #474747; --border: rgba(255,255,255,0.10); --band: #383838;
  --series-1: #338ced; --series-2: #e76624;
}
body { margin: 0; }
.viz-root { background: var(--page); color: var(--text-primary); min-height: 100vh;
  font: 14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; padding: 28px 32px 48px; box-sizing: border-box; }
h1 { font-size: 22px; font-weight: 600; margin: 0 0 4px; }
.sub { color: var(--text-secondary); margin: 0 0 20px; }
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-bottom: 20px; }
.tile, figure { background: var(--surface-1); border: 1px solid var(--border); border-radius: 10px; }
.tile { padding: 14px 16px; }
.tile .label { color: var(--text-secondary); font-size: 13px; }
.tile .value { font-size: 28px; font-weight: 600; margin-top: 2px; }
.tile .delta, .tile .note { color: var(--text-secondary); font-size: 12px; margin-top: 2px; }
.grid2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(560px, 1fr)); gap: 16px; }
figure { margin: 0 0 16px; padding: 16px 18px 12px; overflow-x: auto; }
figcaption { font-weight: 600; font-size: 15px; }
figure .what { color: var(--text-secondary); font-size: 13px; margin: 2px 0 10px; max-width: 70ch; }
svg { display: block; }
svg text { fill: var(--text-secondary); font-size: 12px; font-variant-numeric: tabular-nums; }
svg text.ink { fill: var(--text-primary); }
.mark { cursor: default; outline: none; }
.mark:hover, .mark:focus { filter: brightness(1.12); }
.legend { display: flex; gap: 16px; color: var(--text-secondary); font-size: 12px; margin: 0 0 6px; }
.legend span::before { content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 2px;
  margin-right: 6px; vertical-align: -1px; background: var(--c); }
details { margin-top: 8px; font-size: 13px; }
summary { color: var(--text-secondary); cursor: pointer; }
table { border-collapse: collapse; margin-top: 6px; font-variant-numeric: tabular-nums; }
th, td { text-align: right; padding: 3px 10px; border-bottom: 1px solid var(--grid); }
th:first-child, td:first-child { text-align: left; }
th { color: var(--text-secondary); font-weight: 500; }
.status { display: flex; align-items: center; gap: 6px; margin-top: 4px; }
.status i { width: 8px; height: 8px; border-radius: 50%; background: var(--warning); display: inline-block; }
.status.bad i { background: var(--critical); }
.status.quiet i { background: var(--text-secondary); }
.banner { background: var(--surface-1); border: 1px solid var(--border); border-left: 4px solid var(--critical);
  border-radius: 8px; padding: 10px 14px; margin-bottom: 16px; white-space: pre-wrap; }
#tip { position: fixed; pointer-events: none; background: var(--surface-1); color: var(--text-primary);
  border: 1px solid var(--border); border-radius: 6px; padding: 6px 9px; font-size: 12px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.15); display: none; white-space: pre; z-index: 9; }
.themes { float: right; color: var(--text-secondary); font-size: 12px; }
.themes button { background: none; border: 1px solid var(--border); color: inherit; border-radius: 6px;
  padding: 2px 8px; cursor: pointer; margin-left: 4px; }
"""

SCRIPT = """
const tip = document.getElementById('tip');
function show(el, x, y) {
  tip.textContent = el.getAttribute('data-tip');
  tip.style.display = 'block';
  const w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.left = Math.min(x + 14, innerWidth - w - 8) + 'px';
  tip.style.top = Math.max(8, y - h - 10) + 'px';
}
document.querySelectorAll('[data-tip]').forEach(el => {
  el.addEventListener('pointermove', e => show(el, e.clientX, e.clientY));
  el.addEventListener('pointerleave', () => tip.style.display = 'none');
  el.addEventListener('focus', () => { const r = el.getBoundingClientRect(); show(el, r.right, r.top); });
  el.addEventListener('blur', () => tip.style.display = 'none');
});
document.querySelectorAll('[data-set-theme]').forEach(b => b.addEventListener('click', () => {
  const t = b.getAttribute('data-set-theme');
  if (t === 'auto') document.documentElement.removeAttribute('data-theme');
  else document.documentElement.setAttribute('data-theme', t);
}));
"""

esc = html.escape


def nice_max(v, steps=4):
    """A round axis top at or above v, and its tick step."""
    if v <= 0:
        return 1, 0.25
    raw = v / steps
    mag = 10 ** len(str(int(raw))) / 10 if raw >= 1 else 0.1
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            step = m * mag
            break
    return step * steps if step * steps >= v else step * (steps + 1), step


def fmt(v, digits=0):
    return ("{:,.%df}" % digits).format(v)


def col_path(x, y, w, h, r=4):
    """A column growing up from the baseline: rounded at the data end, square at the base."""
    if h <= 0:
        return ""
    r = min(r, w / 2, h)
    return ("M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Z" % (
        x, y + h, x, y + r, x, y, x + r, y, x + w - r, y, x + w, y, x + w, y + r, x + w, y + h))


def bar_path(x, y, w, h, r=4):
    """A bar growing right from the baseline: rounded at the data end."""
    if w <= 0:
        return ""
    r = min(r, h / 2, w)
    return ("M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Z" % (
        x, y, x + w - r, y, x + w, y, x + w, y + r, x + w, y + h - r, x + w, y + h, x + w - r, y + h, x, y + h))


def columns(cats, series, *, stacked=False, unit="", width=640, height=200, tips=None, ref=None):
    """Vertical columns over categories. series = [(name, css var, values)]."""
    left, bottom, top = 44, 28, 10
    pw, ph = width - left - 8, height
    totals = [sum(s[2][i] for s in series) for i in range(len(cats))] if stacked else \
        [max(s[2][i] for s in series) for i in range(len(cats))]
    vmax, step = nice_max(max(totals + [ref or 0, 0.0001]))
    slot = pw / len(cats)
    out = ['<svg width="%d" height="%d" role="img">' % (width, top + ph + bottom)]
    y0 = top + ph
    t = 0
    while t <= vmax + 1e-9:
        y = y0 - ph * t / vmax
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="var(--%s)" stroke-width="1"/>' % (
            left, width - 8, y, y, "axis" if t == 0 else "grid"))
        out.append('<text x="%d" y="%.1f" text-anchor="end" dominant-baseline="middle">%s%s</text>' % (
            left - 6, y, fmt(t, 0 if step >= 1 else 1), unit))
        t += step
    if ref is not None:
        y = y0 - ph * ref / vmax
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="var(--text-secondary)" '
                   'stroke-width="1"/>' % (left, width - 8, y, y))
    n = 1 if stacked else len(series)
    cw = min(24.0, (slot - 6) / n - (2 if n > 1 else 0))
    label_every = 1 if slot >= 22 else 2
    for i, c in enumerate(cats):
        x0 = left + slot * i + (slot - (cw * n + 2 * (n - 1))) / 2
        base = 0.0
        for k, (name, var, vals) in enumerate(series):
            v = vals[i]
            h = ph * v / vmax
            if stacked:
                yb = y0 - ph * base / vmax
                top_seg = all(series[j][2][i] == 0 for j in range(k + 1, len(series)))
                gap = 2 if base > 0 else 0
                hh = max(0, h - gap)
                d = col_path(x0, yb - gap - hh, cw, hh, 4 if top_seg else 0)
                base += v
                x = x0
            else:
                x = x0 + k * (cw + 2)
                d = col_path(x, y0 - h, cw, h)
            if d:
                tip = (tips(i, k) if tips else "%s  %s\n%s%s" % (c, name, fmt(v, 1), unit))
                out.append('<path class="mark" tabindex="0" d="%s" fill="var(%s)" data-tip="%s"/>' % (
                    d, var, esc(tip)))
        if i % label_every == 0:
            out.append('<text x="%.1f" y="%d" text-anchor="middle">%s</text>' % (
                left + slot * i + slot / 2, y0 + 16, esc(str(c))))
    out.append("</svg>")
    return "".join(out)


def hbars(rows, *, vmax=100, unit="%", band=None, width=640, label_w=230):
    """Horizontal bars, one series. rows = [(label, value, tip, baseline value or None[, (lo, hi)])]: the
    optional range is drawn as a thin line with end ticks."""
    rh, bh, top = 30, 14, 6
    pw = width - label_w - 60
    height = top + rh * len(rows) + 22
    out = ['<svg width="%d" height="%d" role="img">' % (width, height)]
    x0 = label_w
    if band:
        bx, bw = x0 + pw * band[0] / vmax, pw * (band[1] - band[0]) / vmax
        out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="var(--band)"/>' % (
            bx, top, bw, rh * len(rows)))
    for t in range(0, int(vmax) + 1, int(vmax) // 4 or 1):
        x = x0 + pw * t / vmax
        out.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="var(--%s)"/>' % (
            x, x, top, top + rh * len(rows), "axis" if t == 0 else "grid"))
        out.append('<text x="%.1f" y="%d" text-anchor="middle">%d%s</text>' % (
            x, top + rh * len(rows) + 16, t, unit))
    for i, (label, v, tip, base, *rest) in enumerate(rows):
        y = top + rh * i + (rh - bh) / 2
        out.append('<text class="ink" x="%d" y="%.1f" dominant-baseline="middle">%s</text>' % (
            0, y + bh / 2, esc(label)))
        w = pw * min(v, vmax) / vmax
        out.append('<path class="mark" tabindex="0" d="%s" fill="var(--series-1)" data-tip="%s"/>' % (
            bar_path(x0, y, w, bh), esc(tip)))
        if rest and rest[0]:
            lx, hx, cy = x0 + pw * rest[0][0] / vmax, x0 + pw * min(rest[0][1], vmax) / vmax, y + bh / 2
            out.append('<path d="M%.1f %.1fH%.1fM%.1f %.1fV%.1fM%.1f %.1fV%.1f" stroke="var(--text-secondary)" '
                       'stroke-width="1.5" fill="none"/>' % (lx, cy, hx, lx, cy - 5, cy + 5, hx, cy - 5, cy + 5))
        if base is not None:
            bx = x0 + pw * min(base, vmax) / vmax
            out.append('<line x1="%.1f" x2="%.1f" y1="%.1f" y2="%.1f" stroke="var(--text-primary)" '
                       'stroke-width="2"/>' % (bx, bx, y - 3, y + bh + 3))
        right = max(w, pw * min(rest[0][1], vmax) / vmax if rest and rest[0] else 0)
        out.append('<text class="ink" x="%.1f" y="%.1f" dominant-baseline="middle">%s%s</text>' % (
            x0 + right + 6, y + bh / 2, fmt(v), unit))
    out.append("</svg>")
    return "".join(out)


def table(head, rows):
    out = ["<table><tr>", "".join("<th>%s</th>" % esc(h) for h in head), "</tr>"]
    for r in rows:
        out.append("<tr>%s</tr>" % "".join("<td>%s</td>" % esc(str(c)) for c in r))
    out.append("</table>")
    return "".join(out)


def figure(title, what, chart, tbl, legend=None):
    lg = ""
    if legend:
        lg = '<div class="legend">%s</div>' % "".join(
            '<span style="--c: var(%s)">%s</span>' % (var, esc(name)) for name, var in legend)
    return ('<figure><figcaption>%s</figcaption><div class="what">%s</div>%s%s'
            '<details><summary>Table view</summary>%s</details></figure>' % (esc(title), esc(what), lg, chart, tbl))


def tile(label, value, delta=None, note=None):
    return ('<div class="tile"><div class="label">%s</div><div class="value">%s</div>%s%s</div>' % (
        esc(label), esc(value), '<div class="delta">%s</div>' % esc(delta) if delta else "",
        '<div class="note">%s</div>' % esc(note) if note else ""))


def render(m, base=None):
    k, bk = m["kpi"], (base or {}).get("kpi", {})

    def delta(key, unit, digits=1):
        if key not in bk:
            return None
        d = k[key] - bk[key]
        return "%s%s%s vs baseline (%s%s)" % ("+" if d >= 0 else "-", fmt(abs(d), digits), unit,
                                              fmt(bk[key], digits), unit.strip())
    meta = m["meta"]
    parts = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width, initial-scale=1">'
             '<title>Deepbound balance</title><style>%s</style></head><body><div class="viz-root">' % CSS]
    parts.append('<div class="themes">Theme <button data-set-theme="light">Light</button>'
                 '<button data-set-theme="dark">Dark</button><button data-set-theme="auto">Auto</button></div>')
    parts.append("<h1>Deepbound balance</h1>")
    parts.append('<p class="sub">%s%s. Bot soak: seeds %s, %s steps each. Guardian fights: %d per guardian. '
                 'Wild pairs: %d per floor.%s%s</p>' % (
                     esc(meta["date"]), " at commit " + esc(meta["commit"]) if meta.get("commit") else "",
                     esc(str(meta["seeds"])), fmt(meta["steps"]), meta["boss_n"], meta["pack_n"],
                     " Data packs: " + esc(", ".join(meta["packs"])) + "." if meta.get("packs") else "",
                     " Compared with the run of %s." % esc(base["meta"]["date"]) if base else ""))
    crashes = [s for s in m["seeds"] if s["crash"]]
    if crashes:
        parts.append('<div class="banner"><span class="status bad"><i></i><b>%d soak game%s crashed</b></span>'
                     '\n%s</div>' % (len(crashes), "" if len(crashes) == 1 else "s",
                                     esc(crashes[0]["crash"][-1500:])))
    parts.append('<div class="kpis">%s</div>' % "".join([
        tile("Wild battles lost", "%s%%" % fmt(k["wild_loss"], 1), delta("wild_loss", " pts"),
             "the bot's losses in single and paired wild fights"),
        tile("Guardian fights won", "%s%%" % fmt(k["guardian_win"]), delta("guardian_win", " pts", 0),
             "average over the ten guardians; target %d-%d%%" % GUARDIAN_TARGET),
        tile("Binds that hold", "%s%%" % fmt(k["bind_hold"]), delta("bind_hold", " pts", 0),
             "of every vessel the bot threw"),
        tile("Deepest floor reached", fmt(k["deepest"], 1), delta("deepest", ""), "average over soak games"),
        tile("Gold banked per run", fmt(k["banked"]), delta("banked", "", 0), "median, safe returns only"),
    ]))

    # guardians
    bg = {(g["floor"], g["sid"]): g["win"] for g in (base or {}).get("guardians", [])}
    rows, trows = [], []
    for g in m["guardians"]:
        b = bg.get((g["floor"], g["sid"]))
        state = guardian_state(g)
        ci = tuple(g.get("ci") or wilson(g["win"], g["n"]))
        rows.append(("Floor %d  %s" % (g["floor"], g["name"]), g["win"],
                     "won %s%% of %d fights (likely %s-%s%%)\n%s (floor %d)\n%s rounds on average, "
                     "party level %d%s" % (
                         fmt(g["win"]), g["n"], fmt(ci[0]), fmt(ci[1]), g["name"], g["floor"], fmt(g["rounds"], 1),
                         g["party_level"], "\nbaseline %s%%" % fmt(b) if b is not None else ""), b, ci))
        trows.append([g["floor"], g["name"], "%s%%" % fmt(g["win"]), "%s-%s%%" % (fmt(ci[0]), fmt(ci[1])),
                      fmt(g["rounds"], 1), "%s%%" % fmt(b) if b is not None else "-", state])
    notes = {"too hard": "too hard", "too easy": "too easy",
             "watch": "outside the target, but chance could explain it - worth watching"}
    off = [r for r in trows if r[-1] != "on target"]
    status = "".join('<div class="status%s"><i></i>%s: %s</div>' % (
        " bad" if r[-1] == "too hard" else (" quiet" if r[-1] == "watch" else ""), esc(r[1]), esc(notes[r[-1]]))
        for r in off)
    g_fig = figure("Guardian fights won", "A typical party for the depth (the best four of eight monsters at "
                   "about the local level, with the draughts the shop sells by then) against each guardian and "
                   "its minions. The shaded band is the %d-%d%% target; the thin line on each bar is the range its "
                   "true rate likely lies in (95%%), and a guardian is only called off target when that whole "
                   "range is outside the band%s." % (
                       GUARDIAN_TARGET + ("; the black tick is the baseline run" if base else "",)),
                   hbars(rows, band=GUARDIAN_TARGET, width=760, label_w=250) + status,
                   table(["Floor", "Guardian", "Won", "Likely range", "Rounds", "Baseline", ""], trows))

    # where runs end
    fl = sorted({int(f) for f in m["ends"]} | {int(f) for f in m["floors"]})
    home = [m["ends"].get(str(f), [0, 0])[0] for f in fl]
    wiped = [m["ends"].get(str(f), [0, 0])[1] for f in fl]
    e_fig = figure("Where runs end", "Every run the bot made in the soak, by the floor it ended on: carried home "
                   "(stairs, waystone or scroll) or wiped out.",
                   columns(fl, [("Came home", "--series-1", home), ("Wiped", "--series-2", wiped)], stacked=True,
                           tips=lambda i, k: "Floor %d\ncame home %d\nwiped %d" % (fl[i], home[i], wiped[i])),
                   table(["Floor", "Came home", "Wiped"], [[f, h, w] for f, h, w in zip(fl, home, wiped)]),
                   legend=[("Came home", "--series-1"), ("Wiped", "--series-2")])

    # loss rate by floor
    rate = [100.0 * m["floors"].get(str(f), [0, 0, 0])[1] / max(1, m["floors"].get(str(f), [1, 0, 0])[0])
            for f in fl]
    cnt = [m["floors"].get(str(f), [0, 0, 0])[0] for f in fl]
    l_fig = figure("Battles lost, by floor", "The share of the bot's battles on each floor that ended in a "
                   "wipe. Floors with few battles swing more; hover for the counts.",
                   columns(fl, [("Lost", "--series-1", rate)], unit="%",
                           tips=lambda i, k: "Floor %d\nlost %s%% of %d battles" % (fl[i], fmt(rate[i], 1), cnt[i])),
                   table(["Floor", "Battles", "Lost", "Rate", "Rounds per battle"],
                         [[f, c, m["floors"].get(str(f), [0, 0, 0])[1], "%s%%" % fmt(r, 1),
                           fmt(m["floors"].get(str(f), [0, 0, 1])[2] / max(1, c), 1)]
                          for f, c, r in zip(fl, cnt, rate)]))

    # wild pairs
    pf = [p["floor"] for p in m["packs"]]
    single = [p["single"]["hp"] for p in m["packs"]]
    pair = [p["pair"]["hp"] for p in m["packs"]]
    lo, hi = PAIR_TARGET
    p_status = "".join('<div class="status%s"><i></i>Floor %d: a pair costs %sx a single fight (%s)</div>' % (
        " bad" if p["ratio"] > hi else "", p["floor"], fmt(p["ratio"], 1),
        "too punishing" if p["ratio"] > hi else "too cheap") for p in m["packs"] if not lo <= p["ratio"] <= hi)
    p_fig = figure("What a wild pair costs", "HP a typical party spends beating one wild monster, and a wild "
                   "pair, on the same floor. A pair pays out twice, so it should cost about twice as much "
                   "(%s-%sx)." % PAIR_TARGET,
                   columns(pf, [("One monster", "--series-1", single), ("A pair", "--series-2", pair)], unit="%",
                           tips=lambda i, k: "Floor %d\none monster: %s%% HP\na pair: %s%% HP\nratio %sx" % (
                               pf[i], fmt(single[i], 1), fmt(pair[i], 1), fmt(m["packs"][i]["ratio"], 2))) + p_status,
                   table(["Floor", "One: HP spent", "One: lost", "Pair: HP spent", "Pair: lost", "Ratio"],
                         [[p["floor"], "%s%%" % fmt(p["single"]["hp"], 1), "%s%%" % fmt(p["single"]["lost"], 1),
                           "%s%%" % fmt(p["pair"]["hp"], 1), "%s%%" % fmt(p["pair"]["lost"], 1),
                           "%sx" % fmt(p["ratio"], 2)] for p in m["packs"]]),
                   legend=[("One monster", "--series-1"), ("A pair", "--series-2")])

    # binding by rarity
    rar = [r for r in RARITIES if r in m["binds"]]
    hold = [100.0 * m["binds"][r][1] / max(1, m["binds"][r][0]) for r in rar]
    b_fig = figure("Binds that hold, by rarity", "Of the vessels the bot threw at wild monsters of each rarity, "
                   "the share that bound. The bot throws once a monster is below about half HP.",
                   hbars([(r, h, "%s\n%d of %d vessels held" % (r, m["binds"][r][1], m["binds"][r][0]), None)
                          for r, h in zip(rar, hold)], label_w=110),
                   table(["Rarity", "Thrown", "Held", "Rate"],
                         [[r, m["binds"][r][0], m["binds"][r][1], "%s%%" % fmt(h)] for r, h in zip(rar, hold)]))

    # tables: battle types, deadliest species, soak games
    trows = []
    for key in sorted(m["types"]):
        t = m["types"][key]
        n = sum(t.values())
        trows.append([key, n, "%s%%" % fmt(100.0 * t.get("lose", 0) / n, 1), t.get("win", 0), t.get("bound", 0),
                      t.get("fled", 0)])
    t_fig = ('<figure><figcaption>Battles by type</figcaption><div class="what">Every battle in the soak.</div>'
             '%s</figure>' % table(["Type", "Battles", "Lost", "Won", "Bound", "Fled"], trows))
    d_fig = ('<figure><figcaption>Deadliest wild species</figcaption><div class="what">Wild species that most '
             'often took part in a lost battle (at least 10 battles).</div>%s</figure>' % table(
                 ["Species", "Rarity", "Battles", "Lost", "Rate"],
                 [[r[1], r[2], r[3], r[4], "%s%%" % fmt(100.0 * r[4] / r[3], 1)] for r in m["deadliest"]]))
    s_fig = ('<figure><figcaption>Soak games</figcaption><div class="what">Each seed is one whole game played '
             'by the auto-player.</div>%s</figure>' % table(
                 ["Seed", "Deepest", "Runs", "Binder Rank", ""],
                 [[s["seed"], s["deepest"], s["runs"], s["rank"], "CRASH" if s["crash"] else ""]
                  for s in m["seeds"]]))
    parts.append(g_fig)
    parts.append('<div class="grid2">%s%s%s%s</div>' % (e_fig, l_fig, p_fig, b_fig))
    parts.append('<div class="grid2">%s%s%s</div>' % (t_fig, d_fig, s_fig))
    parts.append('<div id="tip" role="tooltip"></div><script>%s</script></div></body></html>' % SCRIPT)
    return "".join(parts)


# ==================================================================== main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="smaller samples (about a minute)")
    ap.add_argument("--seeds", help="soak seeds, e.g. 1-8")
    ap.add_argument("--steps", type=int, help="soak steps per seed")
    ap.add_argument("--boss", type=int, help="fights per guardian")
    ap.add_argument("--pack", type=int, help="fights per floor in the wild-pair test")
    ap.add_argument("--pack-floors", default="4,7,10,13,16,22")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--out", default=os.path.join(ROOT, "reports"))
    ap.add_argument("--baseline", help="an earlier balance.json to compare against")
    ap.add_argument("--render", help="redraw the page from a saved balance.json instead of running")
    ap.add_argument("--check", action="store_true",
                    help="exit with an error if a guardian is clearly out of its target range (for CI)")
    ap.add_argument("--summary", help="also write a short Markdown summary to this file (CI: $GITHUB_STEP_SUMMARY)")
    a = ap.parse_args(argv)
    a.seeds = a.seeds or ("1-4" if a.quick else "1-8")
    a.steps = a.steps or (4000 if a.quick else 15000)
    a.boss = a.boss or (40 if a.quick else 400)
    a.pack = a.pack or (30 if a.quick else 120)
    a.pack_floors = [int(x) for x in a.pack_floors.split(",")]
    base = None
    if a.baseline:
        with open(a.baseline) as fh:
            base = json.load(fh)
    os.makedirs(a.out, exist_ok=True)
    if a.render:
        with open(a.render) as fh:
            m = json.load(fh)
    else:
        m = collect(a)
        if base is not None and os.path.abspath(a.baseline) == os.path.abspath(os.path.join(a.out, "balance.json")):
            pass                        # (the baseline was read before it is overwritten)
        with open(os.path.join(a.out, "balance.json"), "w") as fh:
            json.dump(m, fh, indent=1)
    page = os.path.join(a.out, "balance.html")
    with open(page, "w") as fh:
        fh.write(render(m, base))
    print("wrote %s" % page)
    k = m["kpi"]
    print("wild battles lost %.1f%%   guardian fights won %.0f%%   binds that hold %.0f%%   deepest %.1f   "
          "gold per run %d" % (k["wild_loss"], k["guardian_win"], k["bind_hold"], k["deepest"], k["banked"]))
    off = [g for g in m["guardians"] if guardian_state(g) in ("too hard", "too easy")]
    if a.summary:
        with open(a.summary, "a") as fh:
            fh.write(summary_markdown(m, off))
    for g in off:
        print("OUT OF RANGE: floor %d %s wins %.0f%% (likely %.0f-%.0f%%; target %d-%d%%)" % (
            g["floor"], g["name"], g["win"], *(g.get("ci") or wilson(g["win"], g["n"])), *GUARDIAN_TARGET))
    crashed = any(s["crash"] for s in m["seeds"])
    return 1 if crashed or (a.check and off) else 0


def summary_markdown(m, off):
    """A short report for a CI job's summary page."""
    k = m["kpi"]
    out = ["## Deepbound balance report", "",
           "%s on `%s`" % (m["meta"]["date"], m["meta"]["commit"]), "",
           "**%s**" % ("All guardians are inside the %d-%d%% target." % GUARDIAN_TARGET if not off else
                       "%d guardian%s clearly out of range." % (len(off), "" if len(off) == 1 else "s")), "",
           "| Floor | Guardian | Wins | Likely range | Verdict |", "|---|---|---|---|---|"]
    for g in m["guardians"]:
        lo, hi = g.get("ci") or wilson(g["win"], g["n"])
        out.append("| %d | %s | %.0f%% | %.0f-%.0f%% | %s |" % (g["floor"], g["name"], g["win"], lo, hi,
                                                         guardian_state(g)))
    out += ["", "Wild battles lost %.1f%%, binds that hold %.0f%%, deepest floor %.1f, gold per run %d." % (
        k["wild_loss"], k["bind_hold"], k["deepest"], k["banked"]), "",
        "The full report (balance.html) is attached to this run.", ""]
    return "\n".join(out)


if __name__ == "__main__":
    sys.exit(main())
