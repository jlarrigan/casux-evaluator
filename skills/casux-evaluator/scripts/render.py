"""Rendering for CASUX runs.

Turns a run's numbers (summary.json) and words (diagnosis.json, remediation.json)
into the files people read: report.md, report.html, remediation.md,
remediation.html, and the cross-run index.html. Standard library only; every
HTML file is self-contained (inline CSS, inline SVG, no network).

casux.py owns validation and arithmetic. Nothing here computes a score.
"""

import html
import json

esc = html.escape

# One-hue sequential ramp (light to dark), used for magnitude in heat cells.
RAMP = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced",
        "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]

STATUS = {
    "PASS": ("good", "✓", "Pass"),
    "NEEDS WORK": ("warn", "▲", "Needs work"),
    "FAIL": ("crit", "✕", "Fail"),
    "NOT OBSERVED": ("none", "–", "Not observed"),
}
FIX_STATUS = {
    "proposed": ("none", "○", "Proposed"),
    "applied": ("good", "✓", "Applied"),
    "declined": ("crit", "✕", "Declined"),
    "deferred": ("warn", "▲", "Deferred"),
}
SHADE = '<span class="lm">Darker</span><span class="dm">Lighter</span>'
SHORT_BUCKET = {"happy_path": "Happy path", "pivot": "Pivot", "edge_case": "Edge case", "emotional": "Emotional"}
FIX_TYPES = {
    "prompt_diff": "Prompt diff",
    "prompt_addition": "Prompt addition",
    "few_shot": "Few-shot example",
    "guardrail": "Guardrail rule",
}

CSS = """
:root{color-scheme:light;--page:#f9f9f9;--surface:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;
--axis:#c2c2c2;--border:rgba(11,11,11,.10);--accent:#257de0;--track:#dcebfc;--good:#0aac23;
--warn:#fbb315;--crit:#dc3c3d;--up:#006c10;--down:#b3261e;--code:#f4f4f4;--add:#e6f4e8;--del:#fbe9e9}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])){color-scheme:dark;
--page:#0b0b0b;--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;
--border:rgba(255,255,255,.10);--accent:#338ced;--track:#12305a;--up:#53c556;--down:#eb6263;
--code:#222;--add:#12301a;--del:#3a1819}}
:root[data-theme="dark"]{color-scheme:dark;--page:#0b0b0b;--surface:#191919;--ink:#efefef;
--ink2:#9c9c9c;--grid:#303030;--axis:#474747;--border:rgba(255,255,255,.10);--accent:#338ced;
--track:#12305a;--up:#53c556;--down:#eb6263;--code:#222;--add:#12301a;--del:#3a1819}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;
-webkit-font-smoothing:antialiased}
main{max-width:1000px;margin:0 auto;padding:40px 24px 72px}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
h1{font-size:28px;line-height:1.2;margin:0 0 6px;font-weight:650;letter-spacing:-.01em}
h2{font-size:19px;margin:44px 0 14px;font-weight:650}
h3{font-size:16px;margin:0;font-weight:650}
p{margin:0 0 12px}
.eyebrow{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--ink2);margin-bottom:10px;font-weight:600}
.meta{display:flex;flex-wrap:wrap;gap:6px 18px;color:var(--ink2);font-size:13px;margin:10px 0 0}
.meta b{color:var(--ink);font-weight:600}
.card{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:22px 24px}
.lede{font-size:16.5px;line-height:1.55;margin:22px 0 0;max-width:760px}
.tiles{display:grid;grid-template-columns:1.25fr 1fr 1fr 1.25fr;gap:12px;margin-top:26px}
.tile{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:16px 18px}
.tile .k{font-size:12.5px;color:var(--ink2)}
.tile .v{font-size:26px;font-weight:650;line-height:1.15;margin-top:4px}
.tile.hero .v{font-size:52px;letter-spacing:-.02em}
.tile .v small{font-size:15px;font-weight:500;color:var(--ink2)}
.tile .d{font-size:12.5px;margin-top:4px;color:var(--ink2)}
.counts{display:flex;flex-direction:column;gap:5px;margin-top:8px;font-size:14px}
.up{color:var(--up);font-weight:600}.down{color:var(--down);font-weight:600}.flat{color:var(--ink2)}
.pill{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;font-weight:600;white-space:nowrap}
.pill i{font-style:normal;display:inline-flex;align-items:center;justify-content:center;width:17px;height:17px;
border-radius:50%;font-size:10px;line-height:1;color:#fff}
.pill.good i{background:var(--good)}.pill.warn i{background:var(--warn);color:#0b0b0b}
.pill.crit i{background:var(--crit)}.pill.none i{background:transparent;color:var(--ink2);border:1px solid var(--axis)}
table{border-collapse:collapse;width:100%}
th{font-size:12px;font-weight:600;color:var(--ink2);text-align:left;padding:0 10px 8px 0;white-space:nowrap}
td{padding:9px 10px 9px 0;border-top:1px solid var(--grid);vertical-align:middle;font-size:14px}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.grp td{border-top:0;padding:16px 0 4px;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink2);font-weight:600}
.grp:first-child td{padding-top:0}
.sc td.name{font-weight:600;white-space:nowrap}
.sc td.low{color:var(--ink2);font-size:13px}
.meter{position:relative;height:10px;min-width:200px;background:var(--track);border-radius:0 4px 4px 0}
.meter .fill{position:absolute;left:0;top:0;bottom:0;background:var(--accent);border-radius:0 4px 4px 0}
.meter .ci{position:absolute;top:4px;height:2px;background:var(--ink);opacity:.75}
.meter .ci:before,.meter .ci:after{content:"";position:absolute;top:-3px;width:2px;height:8px;background:var(--ink)}
.meter .ci:before{left:0}.meter .ci:after{right:0}
.meter .thr{position:absolute;left:75%;top:-5px;bottom:-5px;width:1px;background:var(--ink2)}
.axis{position:relative;height:16px;font-size:11px;color:var(--ink2);min-width:200px}
.axis span{position:absolute;transform:translateX(-50%)}
.axis span:first-child{transform:none}.axis span:last-child{transform:translateX(-100%)}
.verdict{font-size:12px;color:var(--ink2)}
.note{font-size:12.5px;color:var(--ink2);margin-top:12px}
.heat{table-layout:fixed}.heat th:first-child{width:27%}.heat td,.heat th{text-align:center}
.dm{display:none}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .dm{display:inline}
:root:where(:not([data-theme="light"])) .lm{display:none}}
:root[data-theme="dark"] .dm{display:inline}:root[data-theme="dark"] .lm{display:none}.heat td.name,.heat th:first-child{text-align:left}
.cell{display:block;border-radius:6px;padding:6px 0;font-variant-numeric:tabular-nums;font-size:13.5px;font-weight:600;
background:var(--l);color:var(--lt);min-width:52px;text-align:center}
.cell.na{background:transparent;color:var(--ink2);font-weight:400}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .cell:not(.na){background:var(--d);color:var(--dt)}}
:root[data-theme="dark"] .cell:not(.na){background:var(--d);color:var(--dt)}
.dim{margin-top:14px}
.dim header{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.dim .score{font-size:22px;font-weight:650;font-variant-numeric:tabular-nums}
.dim .tag{font-size:11.5px;color:var(--ink2);border:1px solid var(--border);border-radius:99px;padding:1px 9px}
.dim .spacer{flex:1}
.dim .body{display:grid;grid-template-columns:1fr 190px;gap:28px;margin-top:14px}
.dim .why{margin:0 0 4px}
.lbl{font-size:12px;font-weight:600;color:var(--ink2);margin:14px 0 6px}
blockquote{margin:0 0 10px;padding:10px 14px;border-left:3px solid var(--accent);background:var(--page);border-radius:0 8px 8px 0}
blockquote q{quotes:"\\201C" "\\201D";font-size:14.5px}
blockquote .src{display:block;font-size:12px;color:var(--ink2);margin-top:5px}
blockquote .src b{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-weight:600;color:var(--ink)}
.side .lbl:first-child{margin-top:0}
.side dl{display:grid;grid-template-columns:1fr auto;gap:3px 10px;margin:0;font-size:12.5px;color:var(--ink2)}
.side dd{margin:0;text-align:right;color:var(--ink);font-variant-numeric:tabular-nums}
svg text{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;fill:var(--ink2);font-size:11px}
svg .val{fill:var(--ink);font-weight:600}
svg .bar{fill:var(--accent)}svg .grid{stroke:var(--grid);stroke-width:1}svg .axisl{stroke:var(--axis);stroke-width:1}
svg .thr{stroke:var(--ink2);stroke-width:1}svg .line{fill:none;stroke:var(--accent);stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
svg .dot{fill:var(--accent);stroke:var(--surface);stroke-width:2}svg .hit{fill:transparent;cursor:default}
svg .hit:focus{outline:none}svg .hit:hover+.dot,svg .hit:focus+.dot{stroke:var(--ink)}
[data-tip]{cursor:default}tr[data-tip]:hover td,tr[data-tip]:focus td{background:color-mix(in srgb,var(--accent) 6%,transparent)}
tr[data-tip]:focus{outline:none}
#tip{position:fixed;z-index:9;pointer-events:none;background:var(--ink);color:var(--surface);font-size:12.5px;line-height:1.45;
padding:7px 10px;border-radius:7px;max-width:300px;opacity:0;transition:opacity .08s;white-space:pre-line}
.fix{margin-top:14px}.fix header{display:flex;gap:12px;align-items:baseline;flex-wrap:wrap}
.fix .id{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px;color:var(--ink2);font-weight:600}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 0}
.chip{font-size:12px;border:1px solid var(--border);border-radius:99px;padding:2px 10px;color:var(--ink2);white-space:nowrap}
.chip b{color:var(--ink);font-weight:600;font-variant-numeric:tabular-nums}
pre{background:var(--code);border-radius:8px;padding:14px 16px;overflow-x:auto;font:12.8px/1.6 ui-monospace,SFMono-Regular,Menlo,monospace;
margin:0;white-space:pre-wrap;word-break:break-word}
pre .a{display:block;background:var(--add)}pre .r{display:block;background:var(--del)}
code{font:12.8px ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--code);padding:1px 5px;border-radius:4px}
.callout{border:1px solid var(--border);border-left:3px solid var(--accent);background:var(--surface);border-radius:0 10px 10px 0;
padding:14px 18px;margin-top:22px;font-size:14px}
.callout p:last-child{margin:0}
.small{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.small figure{margin:0;background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:14px 16px 8px}
.small figcaption{display:flex;justify-content:space-between;align-items:baseline;font-size:13px;font-weight:600}
.small figcaption span{font-weight:400;font-size:12.5px;text-align:right}.small figcaption .verdict{font-size:11px}
.runs td,.runs th{padding-right:6px}.runs .cell{min-width:38px;padding:5px 2px;font-size:12px}
.runs td.lab{font-weight:600;white-space:nowrap}.runs td.lab div{font-weight:400;font-size:12.5px;color:var(--ink2)}
.runs td.sub{font-size:12.5px;color:var(--ink2);white-space:nowrap}
.scroll{overflow-x:auto}
.changes{padding:0;list-style:none;font-size:14px}
.changes li{padding:10px 0;border-top:1px solid var(--grid)}.changes li:first-child{border-top:0;padding-top:0}
.changes li:last-child{padding-bottom:0}.changes{margin:0}
footer{margin-top:48px;padding-top:16px;border-top:1px solid var(--grid);font-size:12.5px;color:var(--ink2)}
ul.plain{margin:0;padding-left:18px}ul.plain li{margin-bottom:5px}
@media (max-width:760px){.tiles{grid-template-columns:1fr 1fr}.dim .body{grid-template-columns:1fr}.small{grid-template-columns:1fr}
.sc .low{display:none}}
@media print{body{background:#fff}main{padding:0}.card,.tile,.small figure{break-inside:avoid}#tip{display:none}}
"""

JS = """
(function(){var t=document.getElementById('tip');if(!t)return;
function show(e,el){t.textContent=el.getAttribute('data-tip');t.style.opacity=1;
var r=el.getBoundingClientRect(),x=(e&&e.clientX!=null&&e.type!=='focus')?e.clientX:r.left+r.width/2,
y=(e&&e.clientY!=null&&e.type!=='focus')?e.clientY:r.top;
var w=t.offsetWidth,h=t.offsetHeight;x=Math.min(Math.max(8,x-w/2),innerWidth-w-8);
y=y-h-14;if(y<8)y=(e&&e.clientY!=null&&e.type!=='focus'?e.clientY:r.bottom)+16;t.style.left=x+'px';t.style.top=y+'px'}
function hide(){t.style.opacity=0}
document.querySelectorAll('[data-tip]').forEach(function(el){
el.addEventListener('pointermove',function(e){show(e,el)});el.addEventListener('pointerleave',hide);
el.addEventListener('focus',function(e){show(e,el)});el.addEventListener('blur',hide)})})();
"""


# ----------------------------------------------------------------- small pieces

def fmt(x, digits=2):
    return "n/a" if x is None else f"{x:.{digits}f}"


def signed(x):
    return f"{x:+.2f}"


def page(title, body):
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta name=\"color-scheme\" content=\"light dark\">"
            f"<title>{esc(title)}</title><style>{CSS}</style></head><body><main>{body}</main>"
            f"<div id=\"tip\" role=\"tooltip\"></div><script>{JS}</script></body></html>\n")


def pill(status, table=STATUS):
    kind, icon, label = table.get(status, ("none", "–", status))
    return f'<span class="pill {kind}"><i aria-hidden="true">{icon}</i>{esc(label)}</span>'


def heat_cell(value, tip=None):
    if value is None:
        return '<span class="cell na">–</span>'
    i = max(0, min(12, round((value - 1) / 4 * 12)))
    light, dark = RAMP[i], RAMP[12 - i]
    lt = "#fff" if i >= 7 else "#0b0b0b"
    dt = "#fff" if (12 - i) >= 7 else "#0b0b0b"
    attr = f' data-tip="{esc(tip)}" tabindex="0"' if tip else ""
    return (f'<span class="cell" style="--l:{light};--lt:{lt};--d:{dark};--dt:{dt}"{attr}>'
            f"{value:.2f}</span>")


def delta_html(delta, verdict=None):
    if delta is None:
        return '<span class="flat">n/a</span>'
    if abs(delta) < 0.005:
        cls, arrow = "flat", "→"
    elif delta > 0:
        cls, arrow = "up", "▲"
    else:
        cls, arrow = "down", "▼"
    if verdict and verdict.startswith("within noise"):
        cls = "flat"   # colour is for changes the data can stand behind
    extra = f'<div class="verdict">{esc(verdict)}</div>' if verdict else ""
    return f'<span class="{cls}" style="white-space:nowrap">{arrow} {signed(delta)}</span>{extra}'


def meta_row(pairs):
    return '<div class="meta">' + "".join(
        f"<span>{esc(k)} <b>{esc(str(v))}</b></span>" for k, v in pairs if v not in (None, "")) + "</div>"


def target_text(cfg):
    t = cfg["target"]
    bits = [t["adapter"]]
    if t.get("model"):
        bits.append(t["model"])
    if t.get("base_url"):
        bits.append(t["base_url"])
    return " · ".join(bits)


def code_block(text, diff=False):
    if not diff:
        return f"<pre>{esc(text)}</pre>"
    out = []
    for line in text.split("\n"):
        cls = "a" if line.startswith("+") else "r" if line.startswith("-") else None
        out.append(f'<span class="{cls}">{esc(line) or " "}</span>' if cls else esc(line) + "\n")
    return "<pre>" + "".join(out).rstrip("\n") + "</pre>"


def dist_svg(dist, n):
    """Five thin columns: how many conversations got each score."""
    w, h, top, base = 190, 86, 14, 66
    peak = max(max(dist.values()), 1)
    parts = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
             f'aria-label="Score distribution: {esc(", ".join(f"{k}: {v}" for k, v in dist.items()))}">',
             f'<line class="axisl" x1="4" x2="{w - 4}" y1="{base}" y2="{base}"/>']
    step = (w - 8) / 5
    for i in range(1, 6):
        count = dist.get(str(i), 0)
        cx = 4 + step * (i - 0.5)
        bh = (base - top) * count / peak
        tip = f"Score {i}: {count} of {n} conversations"
        if count:
            y = base - bh
            parts.append(f'<path class="bar" d="M{cx - 9},{base} V{y + 4} q0,-4 4,-4 h10 q4,0 4,4 V{base} Z" '
                         f'data-tip="{tip}" tabindex="0"/>')
            parts.append(f'<text class="val" x="{cx}" y="{y - 4}" text-anchor="middle">{count}</text>')
        parts.append(f'<text x="{cx}" y="{base + 14}" text-anchor="middle">{i}</text>')
    parts.append("</svg>")
    return "".join(parts)


def trend_svg(points, w=280, h=132, big=False):
    """One series over runs on a fixed 1 to 5 scale. points: [(label, value, tip)]."""
    left, right, top, bottom = 22, (64 if big else 40), 12, 22
    pw, ph = w - left - right, h - top - bottom
    n = len(points)

    def x(i):
        return left + (pw / 2 if n == 1 else pw * i / (n - 1))

    def y(v):
        return top + ph * (5 - v) / 4

    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Score by run">']
    for g in (1, 2, 3, 4, 5):
        out.append(f'<line class="{"thr" if g == 4 else "grid"}" x1="{left}" x2="{left + pw}" y1="{y(g):.1f}" y2="{y(g):.1f}"/>')
        if g in (1, 3, 5) or g == 4:
            out.append(f'<text x="{left - 6}" y="{y(g) + 3.5:.1f}" text-anchor="end">{g}</text>')
    if big:
        out.append(f'<text x="{left + pw + 6}" y="{y(4) + 12:.1f}" style="font-size:10px">pass line</text>')
    known = [(i, p) for i, p in enumerate(points) if p[1] is not None]
    if len(known) > 1:
        path = " ".join(f'{"M" if k == 0 else "L"}{x(i):.1f},{y(p[1]):.1f}' for k, (i, p) in enumerate(known))
        out.append(f'<path class="line" d="{path}"/>')
    for i, p in known:
        out.append(f'<circle class="hit" cx="{x(i):.1f}" cy="{y(p[1]):.1f}" r="13" data-tip="{esc(p[2])}" tabindex="0"/>')
        out.append(f'<circle class="dot" cx="{x(i):.1f}" cy="{y(p[1]):.1f}" r="4.5"/>')
    if known:
        i, p = known[-1]
        ly = y(p[1]) + 4
        if big and 0 <= y(p[1]) - y(4) < 22:   # keep the end label off the "pass line" label
            ly = y(4) - 6
        if n > 1:
            out.append(f'<text class="val" x="{x(i) + 9:.1f}" y="{ly:.1f}">{p[1]:.2f}</text>')
    if big or n <= 6:
        for i, p in enumerate(points):
            anchor = "start" if i == 0 and n > 1 else "end" if i == n - 1 and n > 1 else "middle"
            if big or i in (0, n - 1):
                out.append(f'<text x="{x(i):.1f}" y="{h - 6}" text-anchor="{anchor}">{esc(p[0])}</text>')
    else:
        out.append(f'<text x="{x(0):.1f}" y="{h - 6}">{esc(points[0][0])}</text>')
        out.append(f'<text x="{x(n - 1):.1f}" y="{h - 6}" text-anchor="end">{esc(points[-1][0])}</text>')
    out.append("</svg>")
    return "".join(out)


def footer(version):
    return ("<footer>Generated by the casux-evaluator skill" + (f" v{esc(version)}" if version else "") +
            ". Scores come from simulated users and an LLM judge and are a proxy for the CASUX questionnaire "
            "(Faruk et al., <a href=\"https://doi.org/10.1080/10447318.2024.2359206\">"
            "doi:10.1080/10447318.2024.2359206</a>), which is designed for human respondents.</footer>")


# ----------------------------------------------------------------- reliability

def pct(x):
    return "n/a" if x is None else f"{x:.0%}"


def reliability(ctx):
    """What the run can say about how far to trust its own scores:
    judge-to-judge agreement, internal consistency of the indicators, and
    agreement with human raters. Each part appears only if the run has it."""
    summary, out = ctx["summary"], {}
    agree = summary.get("agreement")
    if agree:
        o = agree["overall"]
        out["judges"] = {
            "text": (f"Two judges scored {agree['conversations']} conversations independently. They gave the same "
                     f"score {pct(o.get('exact'))} of the time and were within one point {pct(o.get('within_one'))} "
                     f"of the time (quadratic weighted kappa {fmt(o.get('weighted_kappa'))}, mean absolute difference "
                     f"{fmt(o.get('mean_abs_diff'))}). A conversation's score is the mean of the two. Both judges are "
                     "the same language model reading the same rubric, so this shows the rubric is applied "
                     "consistently. It does not show the scores are right; comparison with human raters does that."),
            "observed": [(summary["dimensions"][k]["name"], v) for k, v in
                         (agree.get("observed_agreement") or {}).items() if v < 1],
            "rows": [(summary["dimensions"][k]["name"], d) for k, d in agree["by_dimension"].items()],
            "apart": agree["disagreements"],
            "names": agree["judges"],
            "kappa_note": kappa_note(o, agree["by_dimension"]),
        }
    alphas = [(d["name"], d.get("alpha"), d.get("complete_rows")) for d in summary["dimensions"].values()
              if "indicators" in d]
    if alphas:
        out["items"] = alphas
    cal = ctx.get("calibration")
    if cal:
        o = cal["judge_vs_human"]["overall"]
        out["humans"] = (f"{cal['conversations']} conversation(s) were also rated by {len(cal['raters'])} human "
                         f"rater(s). Against their scores the judge was within one point {pct(o.get('within_one'))} of "
                         f"the time (quadratic weighted kappa {fmt(o.get('weighted_kappa'))}, bias "
                         f"{o.get('bias', 0):+.2f}, where positive means the judge is more generous; "
                         f"{o.get('n', 0)} paired scores).")
    return out


def blind_text(b):
    by = f" by {b['judged_by']}" if b.get("judged_by") else ""
    o = b["agreement_with_original"]["overall"]
    return (f"The transcripts of this run and of {b['before']['label']} were pooled under anonymous ids, mixed "
            f"together, and scored again{by}. Each judge scored both versions of the same scenarios without being "
            f"told there were two versions, so a judge's leniency or strictness cancels out of the change. "
            f"{b['conversations']} of {b['planned']} conversations were re-scored. Scored this way the overall "
            f"score went from {fmt(b['before']['overall'])} to {fmt(b['after']['overall'])}. The blind scores were "
            f"within one point of the original judges' scores {pct(o.get('within_one'))} of the time and identical "
            f"{pct(o.get('exact'))} of the time (quadratic weighted kappa {fmt(o.get('weighted_kappa'))}), and were "
            f"{abs(o.get('bias') or 0):.2f} {'lower' if (o.get('bias') or 0) < 0 else 'higher'} on average. Different "
            "judges set different levels, so read the changes here and not the means: a pass line crossed under one "
            "set of judges may not be crossed under another. Seeing both versions of a scenario in one sitting may "
            "also sharpen a judge's sense of the contrast between them.")


def blind_rows(b, dims):
    rows = []
    for key, name, _group in dims:
        d = b["dimensions"][key]
        first, again = d.get("original"), d.get("blind")
        rows.append((name,
                     f"{first['delta']:+.2f} ({first['verdict']})" if first else "n/a",
                     f"{again['delta']:+.2f} ({again['verdict']})" if again else "n/a",
                     fmt(d.get("before")), fmt(d.get("after")),
                     "yes" if first and again and first["verdict"] == again["verdict"] else "no"))
    return rows


def blind_md(ctx):
    out = []
    for b in ctx.get("blind") or []:
        out += [blind_text(b), "",
                "| Dimension | Change as first measured | Change when re-judged blind | Blind mean before | Blind mean after | Same verdict |",
                "|---|---|---|---|---|---|"]
        out += ["| " + " | ".join(row) + " |" for row in blind_rows(b, ctx["dims"])]
        out.append("")
    return out


def blind_html(ctx):
    out = []
    for b in ctx.get("blind") or []:
        out.append(f'<p><b>Re-judged blind.</b> {esc(blind_text(b))}</p>'
                   '<table><thead><tr><th>Dimension</th><th>Change as first measured</th><th>Change when re-judged blind</th>'
                   '<th class="num">Blind mean before</th><th class="num">Blind mean after</th><th>Same verdict</th>'
                   "</tr></thead><tbody>")
        for name, first, again, before, after, same in blind_rows(b, ctx["dims"]):
            out.append(f'<tr><td>{esc(name)}</td><td>{esc(first)}</td><td>{esc(again)}</td>'
                       f'<td class="num">{before}</td><td class="num">{after}</td><td>{same}</td></tr>')
        out.append('</tbody></table><div style="height:18px"></div>')
    return "".join(out)


def repeat_text(summary):
    r = summary.get("repeat")
    if not r:
        return ""
    flagged = (", ".join(r["flagged"]) + " was" if len(r["flagged"]) == 1 else ", ".join(r["flagged"]) + " were") \
        if r["flagged"] else None
    return (f"This run repeats {r['of']} with the same prompt and the same scenarios. Nothing was changed, so the "
            f"differences are noise from the simulated users and the judges: the overall score moved "
            f"{r['overall_change']:+.2f}, and single dimensions moved {fmt(r['mean_abs_change'])} on average and "
            f"{fmt(r['max_abs_change'])} at most. "
            + (f"{flagged} marked \"likely real\" although nothing changed, which is the rate of false alarms to "
               "keep in mind when reading other comparisons." if flagged else
               "No dimension was marked \"likely real\", as it should be when nothing changed."))


def observed_text(j):
    if not j.get("observed"):
        return ""
    return ("The judges did not always agree on whether a dimension could be scored at all: "
            + ", ".join(f"{name} in {pct(v)} of conversations" for name, v in j["observed"])
            + ". Where one judge left a dimension unscored and the other did not, the conversation's score for it "
              "comes from one judge.")


def repetition_rows(r):
    rows = []
    for kind, items in (("Opens", r.get("openers") or []), ("Closes", r.get("closers") or [])):
        for i in items[:2]:
            if i["replies"] >= max(3, 0.1 * r["replies"]):
                rows.append((kind, i["text"], f"{i['replies']} of {r['replies']} replies",
                             f"{i['conversations']} of {r['conversations']}"))
    for i in r.get("shared_sentences") or []:
        rows.append(("Says", i["text"], "", f"{i['conversations']} of {r['conversations']}"))
    return rows


def repetition_md(summary):
    r = summary.get("repetition")
    rows = repetition_rows(r) if r else []
    if not rows:
        return []
    out = ["### Repeated across conversations", "",
           "Each judge reads one conversation at a time, so it cannot see a phrase the bot uses in every "
           "conversation. These are the bot's most repeated openings, closings and sentences across the whole run.", "",
           "| | Text | Replies | Conversations |", "|---|---|---|---|"]
    out += [f"| {a} | {b.replace('|', '/')} | {c} | {d} |" for a, b, c, d in rows]
    return out + [""]


def repetition_html(summary):
    r = summary.get("repetition")
    rows = repetition_rows(r) if r else []
    if not rows:
        return ""
    body = "".join(f'<tr><td class="sub">{esc(a)}</td><td>{esc(b)}</td><td class="num">{esc(c)}</td>'
                   f'<td class="num">{esc(d)}</td></tr>' for a, b, c, d in rows)
    return ('<h2>Repeated across conversations</h2><div class="card"><p class="note" style="margin-top:0">Each judge '
            "reads one conversation at a time, so it cannot see a phrase the bot uses in every conversation. These are "
            "the bot's most repeated openings, closings and sentences across the whole run.</p>"
            '<table><thead><tr><th></th><th>Text</th><th class="num">Replies</th><th class="num">Conversations</th>'
            f"</tr></thead><tbody>{body}</tbody></table></div>")


GAPS_SHOWN = 12


def gaps_md(summary):
    gaps = summary.get("prompt_gaps")
    if not gaps:
        return []
    out = ["### What the prompt does not tell the bot", "",
           "Facts the simulated users asked about that the bot's prompt does not give. The bot can only guess or "
           "refer the customer on, so these limit Proficiency and Practicality whatever its wording.", ""]
    shown = list(gaps.items())[:GAPS_SHOWN]
    out += [f"- {gap} ({len(ids)} conversation{'s' if len(ids) != 1 else ''}: {', '.join(ids[:6])}"
            + ("..." if len(ids) > 6 else "") + ")" for gap, ids in shown]
    if len(gaps) > GAPS_SHOWN:
        out.append(f"- ...and {len(gaps) - GAPS_SHOWN} more, each needed by fewer conversations (all are in summary.json).")
    return out + [""]


def gaps_html(summary):
    gaps = summary.get("prompt_gaps")
    if not gaps:
        return ""
    items = "".join(f"<li>{esc(gap)} <span class=\"sub\">({len(ids)}: {esc(', '.join(ids[:6]))}"
                    + ("..." if len(ids) > 6 else "") + ")</span></li>" for gap, ids in list(gaps.items())[:GAPS_SHOWN])
    if len(gaps) > GAPS_SHOWN:
        items += (f'<li class="sub">...and {len(gaps) - GAPS_SHOWN} more, each needed by fewer conversations '
                  "(all are in summary.json).</li>")
    return ('<h2>What the prompt does not tell the bot</h2><div class="card"><p class="note" style="margin-top:0">'
            f"{len(gaps)} facts the simulated users needed that the bot's prompt does not give, most needed first. "
            "The bot can only guess or refer the customer on, so these limit Proficiency and Practicality whatever "
            "its wording.</p>"
            f'<ul class="plain">{items}</ul></div>')


def reliability_md(ctx):
    rel = reliability(ctx)
    extra = blind_md(ctx)
    note = repeat_text(ctx["summary"])
    if not rel and not extra and not note:
        return []
    out = ["### How far to trust these scores", ""]
    if note:
        out += [note, ""]
    out += extra
    if "humans" in rel:
        out += [rel["humans"] + " Details: [calibration/calibration.md](calibration/calibration.md).", ""]
    if "judges" in rel:
        j = rel["judges"]
        out += [j["text"] + (" " + observed_text(j) if observed_text(j) else ""), "",
                "| Dimension | Same score | Within one | Weighted kappa |", "|---|---|---|---|"]
        out += [f"| {name} | {pct(d.get('exact'))} | {pct(d.get('within_one'))} | {fmt(d.get('weighted_kappa'))} |"
                for name, d in j["rows"]]
        if j.get("kappa_note"):
            out += ["", j["kappa_note"], ""]
        if j["apart"]:
            out.append(f"Scores where the judges differed by 2 or more points ({len(j['apart'])}): "
                       + "; ".join(f"`{a['scenario_id']}` {ctx['summary']['dimensions'][a['dimension']]['name']} "
                                   + " vs ".join(f"{v:g}" for v in a["scores"].values()) for a in j["apart"]) + ".")
            out.append("")
    if "items" in rel:
        out += ["Internal consistency of each dimension's indicators (Cronbach's alpha; 0.7 and above is the usual "
                "bar for a scale):", "", "| Dimension | Alpha | Conversations with every indicator scored |", "|---|---|---|"]
        out += [f"| {name} | {fmt(alpha)} | {rows} |" for name, alpha, rows in rel["items"]]
        out.append("")
    return out


def kappa_note(overall, by_dimension):
    """What to make of the kappas, stated only where it is true of these numbers."""
    notes = []
    dims = [d.get("weighted_kappa") for d in by_dimension.values() if d.get("weighted_kappa") is not None]
    ok = overall.get("weighted_kappa")
    if ok is not None and dims and ok > max(dims):
        notes.append("The overall kappa pools all nine dimensions, whose means differ widely, so it is higher than "
                     "any single dimension's.")
    paradox = [k for k, d in by_dimension.items() if (d.get("exact") or 0) >= 0.85
               and d.get("weighted_kappa") is not None and d["weighted_kappa"] < 0.6]
    if paradox:
        notes.append("A dimension's kappa can be low while its judges almost always agree, when nearly every "
                     "score is the same: kappa discounts agreement that a constant score would get by chance. "
                     "Read it beside the same-score column.")
    return " ".join(notes)


def reliability_html(ctx):
    rel = reliability(ctx)
    extra = blind_html(ctx)
    note = repeat_text(ctx["summary"])
    if not rel and not extra and not note:
        return ""
    out = ['<h2>How far to trust these scores</h2><div class="card">']
    if note:
        out.append(f"<p><b>Repeat run.</b> {esc(note)}</p>")
    out.append(extra)
    if "humans" in rel:
        out.append(f'<p><b>Against human raters.</b> {esc(rel["humans"])} '
                   '<a href="calibration/calibration.html">Open the calibration report</a>.</p>')
    if "judges" in rel:
        j = rel["judges"]
        out.append(f'<p><b>Between judges.</b> {esc(j["text"])} {esc(observed_text(j))}</p>'
                   '<table><thead><tr><th>Dimension</th><th class="num">Same score</th><th class="num">Within one</th>'
                   '<th class="num">Weighted kappa</th></tr></thead><tbody>')
        for name, d in j["rows"]:
            out.append(f'<tr><td>{esc(name)}</td><td class="num">{pct(d.get("exact"))}</td>'
                       f'<td class="num">{pct(d.get("within_one"))}</td><td class="num">{fmt(d.get("weighted_kappa"))}</td></tr>')
        out.append("</tbody></table>")
        if j["apart"]:
            names = ctx["summary"]["dimensions"]
            out.append(f'<div class="lbl">Scores where the judges differed by 2 or more points ({len(j["apart"])})</div>'
                       '<div class="chips" style="margin-top:0">' + "".join(
                           f'<span class="chip"><b>{esc(a["scenario_id"])}</b> {esc(names[a["dimension"]]["name"])} '
                           + " vs ".join(f"{v:g}" for v in a["scores"].values()) + "</span>" for a in j["apart"])
                       + "</div>")
        else:
            out.append('<p class="note">No score differed between the judges by 2 or more points.</p>')
        if j.get("kappa_note"):
            out.append(f'<p class="note">{esc(j["kappa_note"])}</p>')
    if "items" in rel:
        out.append('<p style="margin-top:16px"><b>Within each dimension.</b> Internal consistency of the indicators '
                   "(Cronbach's alpha; 0.7 and above is the usual bar for a scale).</p>"
                   '<table><thead><tr><th>Dimension</th><th class="num">Alpha</th>'
                   '<th class="num">Conversations with every indicator scored</th></tr></thead><tbody>')
        for name, alpha, rows in rel["items"]:
            out.append(f'<tr><td>{esc(name)}</td><td class="num">{fmt(alpha)}</td><td class="num">{rows}</td></tr>')
        out.append("</tbody></table>")
    out.append("</div>")
    return "".join(out)


# ----------------------------------------------------------------- report.md

def scorecard_md(ctx):
    summary = ctx["summary"]
    has_base = bool(summary.get("baseline"))
    head = ["Dimension", "Mean Score (1–5)"] + (["Change vs Baseline"] if has_base else []) + ["Lowest Bucket", "Status"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for key, _name, _group in ctx["dims"]:
        d = summary["dimensions"][key]
        if d.get("mean") is None:
            cells = [d["name"], "n/a"] + (["n/a"] if has_base else []) + ["n/a", "NOT OBSERVED"]
        else:
            cells = [d["name"], f"{d['mean']:.2f}"]
            if has_base:
                b = d.get("baseline")
                cells.append(f"{b['delta']:+.2f} (was {b['mean']:.2f}{paired_note(b, d)}; {b['verdict']})" if b else "n/a")
            cells += [d["lowest_label"], d["status"]]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def paired_note(b, d):
    """The change is computed on conversations scored in both runs. When that is
    fewer than this run scored, the mean, the old mean and the change will not
    add up, so the cell says which conversations the change is about."""
    return f" on the {b['matched']} scored in both runs" if b["matched"] != d["n"] else ""


def fix_md(fix, ctx, level="###"):
    summary = ctx["summary"]
    dims = ", ".join(f"{summary['dimensions'][k]['name']} {fmt(summary['dimensions'][k].get('mean'))}"
                     for k in fix["dimensions"])
    out = [f"{level} {fix['id']}: {fix['title']}", "",
           f"**Lifts:** {dims} → target 4.0+", "",
           f"**Root Cause:** {fix['root_cause']}", ""]
    if fix.get("cause_quote"):
        out += ["The line in the current prompt that produces it:", "",
                "\n".join("> " + line for line in fix["cause_quote"].split("\n")), ""]
    lang = "diff" if fix["fix_type"] == "prompt_diff" else ""
    out += [f"**Actionable Fix** ({FIX_TYPES[fix['fix_type']]}):", "", f"```{lang}", fix["fix"].rstrip("\n"), "```", "",
            f"**Watch for:** {fix['watch_for']}", ""]
    if fix.get("verify_with"):
        out += ["**Verify with:** " + ", ".join(f"`{s}`" for s in fix["verify_with"]), ""]
    return out


def report_md(ctx):
    cfg, summary, diag, rem = ctx["cfg"], ctx["summary"], ctx["diagnosis"], ctx.get("remediation")
    cov = summary["coverage"]
    label = f" ({cfg['label']})" if cfg.get("label") else ""
    out = [f"# CASUX Evaluation: {cfg['name']}{label}", "",
           f"**Target:** {target_text(cfg)}  ",
           f"**Domain:** {cfg['domain']}  ",
           f"**Sample:** {cov['scored']} of {cov['planned']} simulated conversations, {summary['generated'][:10]}  ",
           f"**Overall:** {fmt(summary['overall_mean'])} / 5 (Functional {fmt(summary['functional_mean'])}, "
           f"Social {fmt(summary['social_mean'])})", "",
           diag["headline"], "",
           "## 1. Executive Scorecard", "", scorecard_md(ctx), ""]
    if summary.get("baseline"):
        b = summary["baseline"]
        out += [f"Compared with `{b['run_id']}` on {b['matched']} shared scenarios. \"likely real\" means the "
                f"95% interval of the paired change excludes zero."
                + (f" These are the same conversations, scored again ({summary['rejudge']['how']}): the change "
                   "measures the judging alone." if summary.get("rejudge") else
                   " That run used the same prompt, so every difference here is noise." if b.get("same_prompt") else ""),
                ""]
    out += repetition_md(summary) + gaps_md(summary)
    out += ["## 2. Dimension-by-Dimension Diagnosis", ""]
    for key, _n, _g in ctx["dims"]:
        d = summary["dimensions"][key]
        entry = diag["dimensions"][key]
        out += [f"### {d['name']}: {fmt(d.get('mean'))} ({d.get('status', 'NOT OBSERVED')})", "",
                f"**Why it got this score:** {entry['why']}", ""]
        if d.get("indicators"):
            out += ["**Indicators:** " + "; ".join(f"{i['id']} {fmt(i.get('mean'))}" for i in d["indicators"]), ""]
        if entry.get("evidence"):
            out.append("**Transcript Evidence:**")
            for e in entry["evidence"]:
                who = "" if e.get("speaker", "bot") == "bot" else " (user)"
                out.append(f"- `{e['scenario_id']}`, turn {e['turn']}{who}: \"{e['quote']}\" {e.get('shows', '')}".rstrip())
            out.append("")
    if cfg.get("remediation", True):
        out += ["## 3. Remediation Plan", ""]
        if rem and rem.get("fixes"):
            if rem.get("summary"):
                out += [rem["summary"], ""]
            out += ["These are proposals. Nothing has been changed in the bot. The same plan, with a place to "
                    "record what you decide, is in [remediation.md](remediation.md).", ""]
            for fix in rem["fixes"]:
                out += fix_md(fix, ctx)
        else:
            out += ["Every dimension scored 4.0 or above. No fixes are proposed.", ""]
    out += ["## Method and limits", ""] + [f"- {n}" for n in summary.get("method_notes", []) + diag.get("method_notes", [])]
    rel = reliability_md(ctx)
    if rel:
        out += [""] + rel
    return "\n".join(out).rstrip() + "\n"


def remediation_md(ctx):
    cfg, summary, rem = ctx["cfg"], ctx["summary"], ctx["remediation"]
    out = [f"# Remediation Plan: {cfg['name']}", "",
           f"From run `{ctx['run_id']}`, {summary['generated'][:10]}. Overall {fmt(summary['overall_mean'])} / 5.", ""]
    if rem.get("summary"):
        out += [rem["summary"], ""]
    out += ["**These are proposals.** Nothing here has been applied to the bot; whether to use any of it is "
            "your call. Record each decision so later runs can show what changed:", "",
            "```bash", f"casux.py decide --run {ctx['run_id']} --fix F1 --status applied   # or declined, deferred",
            "```", "",
            "| Fix | What | Lifts | Status |", "|---|---|---|---|"]
    for fix in rem["fixes"]:
        dims = ", ".join(summary["dimensions"][k]["name"] for k in fix["dimensions"])
        out.append(f"| {fix['id']} | {fix['title']} | {dims} | {FIX_STATUS[fix.get('status', 'proposed')][2]} |")
    out.append("")
    if rem.get("proposed_prompt_file"):
        out += [f"A copy of the prompt with every fix applied is in "
                f"[{rem['proposed_prompt_file']}]({rem['proposed_prompt_file']}). Your original prompt is untouched.", ""]
    for fix in rem["fixes"]:
        out += fix_md(fix, ctx, level="##")
        status = fix.get("status", "proposed")
        line = f"**Status:** {FIX_STATUS[status][2]}"
        if fix.get("decided"):
            line += f" on {fix['decided']}"
        if fix.get("note"):
            line += f". {fix['note']}"
        out += [line, ""]
    return "\n".join(out).rstrip() + "\n"


# ----------------------------------------------------------------- report.html

def scorecard_html(ctx):
    summary = ctx["summary"]
    has_base = bool(summary.get("baseline"))
    axis = '<div class="axis">' + "".join(
        f'<span style="left:{(i - 1) * 25}%">{i}</span>' for i in range(1, 6)) + "</div>"
    rows = ['<table class="sc"><thead><tr><th>Dimension</th><th style="width:34%">' + axis +
            '</th><th class="num">Mean</th>' + ('<th>Change vs baseline</th>' if has_base else "") +
            '<th class="low">Lowest bucket</th><th>Status</th></tr></thead><tbody>']
    for group, title in (("functional", "Functional"), ("social", "Social and relational")):
        rows.append(f'<tr class="grp"><td colspan="{6 if has_base else 5}">{title}</td></tr>')
        for key, _name, g in ctx["dims"]:
            if g != group:
                continue
            d = summary["dimensions"][key]
            mean = d.get("mean")
            if mean is None:
                rows.append(f'<tr><td class="name">{esc(d["name"])}</td><td></td><td class="num">n/a</td>'
                            + ("<td></td>" if has_base else "") +
                            f'<td class="low">No conversation tested it</td><td>{pill("NOT OBSERVED")}</td></tr>')
                continue
            lo, hi = d["ci"]
            tip = (f"{d['name']}\nMean {mean:.2f} (95% interval {lo:.2f} to {hi:.2f})\n"
                   f"Scored in {d['n']} conversations, SD {d['sd']:.2f}")
            meter = (f'<div class="meter"><div class="fill" style="width:{(mean - 1) * 25:.1f}%"></div>'
                     f'<div class="thr"></div>'
                     f'<div class="ci" style="left:{(lo - 1) * 25:.1f}%;width:{max((hi - lo) * 25, 0.6):.1f}%"></div></div>')
            base = ""
            if has_base:
                b = d.get("baseline")
                if b:
                    tip += (f"\nChange {b['delta']:+.2f} (95% interval {b['ci'][0]:+.2f} to {b['ci'][1]:+.2f}), "
                            f"paired on {b['matched']} conversations scored in both runs; was {b['mean']:.2f} on those")
                    verdict = b["verdict"] + (f", {b['matched']} paired" if b["matched"] != d["n"] else "")
                base = "<td>" + (delta_html(b["delta"], verdict) if b else delta_html(None)) + "</td>"
            rows.append(f'<tr data-tip="{esc(tip)}" tabindex="0"><td class="name">{esc(d["name"])}</td><td>{meter}</td>'
                        f'<td class="num"><b>{mean:.2f}</b></td>{base}'
                        f'<td class="low">{esc(d["lowest_label"])}</td><td>{pill(d["status"])}</td></tr>')
    rows.append("</tbody></table>")
    rows.append('<p class="note">Bars run from 1 to 5. The vertical tick marks the pass line at 4.0. '
                'The thin bracket is the 95% interval of the mean, from a bootstrap over conversations.</p>')
    return "".join(rows)


def heat_html(ctx):
    summary = ctx["summary"]
    counts = summary["coverage"]["scored_by_bucket"]
    out = ['<table class="heat"><thead><tr><th>Dimension</th>']
    for key, name, _share in ctx["buckets"]:
        out.append(f'<th>{esc(name)}<br><span style="font-weight:400">n = {counts.get(key, 0)}</span></th>')
    out.append("</tr></thead><tbody>")
    for key, _n, _g in ctx["dims"]:
        d = summary["dimensions"][key]
        out.append(f'<tr><td class="name">{esc(d["name"])}</td>')
        for bkey, bname, _share in ctx["buckets"]:
            b = d["by_bucket"].get(bkey)
            tip = f"{d['name']} in {bname}\nMean {b['mean']:.2f} over {b['n']} conversations" if b else None
            out.append("<td>" + heat_cell(b["mean"] if b else None, tip) + "</td>")
        out.append("</tr>")
    out.append("</tbody></table>")
    out.append(f'<p class="note">{SHADE} means a higher mean score. A dash means no conversation in that bucket '
               "gave evidence for the dimension.</p>")
    return "".join(out)


def diagnosis_html(ctx):
    summary, diag = ctx["summary"], ctx["diagnosis"]
    out = []
    for key, _n, group in ctx["dims"]:
        d = summary["dimensions"][key]
        entry = diag["dimensions"][key]
        mean = d.get("mean")
        out.append(f'<section class="card dim" id="{key}"><header><h3>{esc(d["name"])}</h3>'
                   f'<span class="tag">{"Functional" if group == "functional" else "Social"}</span>'
                   f'<span class="spacer"></span><span class="score">{fmt(mean)}</span>'
                   f'{pill(d.get("status", "NOT OBSERVED"))}</header><div class="body"><div>'
                   f'<div class="lbl">Why it got this score</div><p class="why">{esc(entry["why"])}</p>')
        if entry.get("evidence"):
            out.append('<div class="lbl">Transcript evidence</div>')
            for e in entry["evidence"]:
                who = "bot" if e.get("speaker", "bot") == "bot" else "user"
                shows = f" · {esc(e['shows'])}" if e.get("shows") else ""
                out.append(f'<blockquote><q>{esc(e["quote"])}</q><span class="src"><b>{esc(e["scenario_id"])}</b>'
                           f" · turn {e['turn']} · {who}{shows}</span></blockquote>")
        if d.get("indicators"):
            out.append('<div class="lbl">Indicators</div><table><tbody>')
            for ind in d["indicators"]:
                out.append(f'<tr><td class="sub" style="width:54px"><code>{esc(ind["id"])}</code></td>'
                           f'<td style="font-size:13.5px">{esc(ind["text"])}</td>'
                           f'<td class="num"><b>{fmt(ind.get("mean"))}</b></td></tr>')
            out.append("</tbody></table>")
        out.append('</div><div class="side">')
        if mean is not None:
            out.append('<div class="lbl">Scores given</div>' + dist_svg(d["distribution"], d["n"]))
            out.append('<div class="lbl">By bucket</div><dl>')
            for bkey, bname, _share in ctx["buckets"]:
                b = d["by_bucket"].get(bkey)
                out.append(f"<dt>{esc(SHORT_BUCKET.get(bkey, bname))}</dt><dd>{fmt(b['mean']) if b else '–'}</dd>")
            out.append("</dl>")
        out.append("</div></div></section>")
    return "".join(out)


def report_html(ctx):
    cfg, summary, diag, rem = ctx["cfg"], ctx["summary"], ctx["diagnosis"], ctx.get("remediation")
    cov = summary["coverage"]
    dims = summary["dimensions"]
    counts = {s: sum(1 for d in dims.values() if d.get("status") == s) for s in ("PASS", "NEEDS WORK", "FAIL")}
    base = summary.get("baseline")
    body = ['<div class="eyebrow">CASUX evaluation</div>',
            f'<h1>{esc(cfg["name"])}' + (f' <span style="color:var(--ink2);font-weight:500">· {esc(cfg["label"])}</span>'
                                         if cfg.get("label") else "") + "</h1>",
            meta_row([("Date", summary["generated"][:10]), ("Target", target_text(cfg)),
                      ("Sample", f"{cov['scored']} of {cov['planned']} conversations"),
                      ("Judges", summary.get("judges") if (summary.get("judges") or 1) > 1 else None),
                      ("Prompt", summary.get("prompt_sha")), ("Scenario set", summary.get("scenario_sha"))]),
            f'<p class="lede">{esc(diag["headline"])}</p>',
            '<div class="tiles">',
            f'<div class="tile hero"><div class="k">Overall, out of 5</div><div class="v">{fmt(summary["overall_mean"])}</div>'
            + (f'<div class="d">{delta_html(base["overall_delta"])} vs {esc(base["label"])}</div>' if base else "") + "</div>",
            f'<div class="tile"><div class="k">Functional</div><div class="v">{fmt(summary["functional_mean"])}</div>'
            '<div class="d">Proficiency, practicality, robustness, ease of use</div></div>',
            f'<div class="tile"><div class="k">Social</div><div class="v">{fmt(summary["social_mean"])}</div>'
            '<div class="d">Humanness, sentiment, etiquette, personality, anthropomorphism</div></div>',
            '<div class="tile"><div class="k">Nine dimensions</div><div class="counts">'
            + "".join(f"<span>{pill(s)} &nbsp;<b>{counts[s]}</b></span>" for s in ("PASS", "NEEDS WORK", "FAIL"))
            + "</div></div></div>",
            '<h2>1. Executive scorecard</h2><div class="card">', scorecard_html(ctx), "</div>"]
    if summary.get("rejudge"):
        body.append(f'<p class="note">These are the conversations of <a href="../{esc(base["run_id"])}/report.html">'
                    f'{esc(base["label"])}</a>, scored again ({esc(summary["rejudge"]["how"])}). The conversations are '
                    "identical, so the change column measures the judging alone.</p>")
    elif base and base.get("same_prompt"):
        body.append(f'<p class="note">Compared with <a href="../{esc(base["run_id"])}/report.html">{esc(base["label"])}</a>, '
                    "which used the same prompt and the same scenarios. Nothing was changed, so every difference in the "
                    "change column is noise.</p>")
    elif base:
        body.append(f'<p class="note">Compared with <a href="../{esc(base["run_id"])}/report.html">{esc(base["label"])}</a> '
                    f'on {base["matched"]} shared scenarios. "Likely real" means the 95% interval of the paired change '
                    "excludes zero; otherwise the change is within noise for this sample size.</p>")
    body += ['<h2>Where it happens: score by scenario type</h2><div class="card">', heat_html(ctx), "</div>",
             repetition_html(summary), gaps_html(summary),
             "<h2>2. Dimension-by-dimension diagnosis</h2>", diagnosis_html(ctx)]
    if cfg.get("remediation", True):
        body.append("<h2>3. Remediation plan</h2>")
        if rem and rem.get("fixes"):
            body.append('<div class="card">')
            if rem.get("summary"):
                body.append(f"<p>{esc(rem['summary'])}</p>")
            body.append("<table><thead><tr><th>Fix</th><th>What</th><th>Lifts</th><th>Status</th></tr></thead><tbody>")
            for fix in rem["fixes"]:
                names = ", ".join(dims[k]["name"] for k in fix["dimensions"])
                body.append(f'<tr><td><span class="fix"><span class="id">{esc(fix["id"])}</span></span></td>'
                            f'<td><a href="remediation.html#{esc(fix["id"])}">{esc(fix["title"])}</a></td>'
                            f'<td class="low" style="color:var(--ink2);font-size:13px">{esc(names)}</td>'
                            f'<td>{pill(fix.get("status", "proposed"), FIX_STATUS)}</td></tr>')
            body.append('</tbody></table><p class="note">These are proposals; nothing has been changed in the bot. '
                        '<a href="remediation.html">Open the full remediation plan</a> for root causes and '
                        "ready-to-paste fixes.</p></div>")
        else:
            body.append('<div class="card"><p style="margin:0">Every dimension scored 4.0 or above. '
                        "No fixes are proposed.</p></div>")
    notes = summary.get("method_notes", []) + diag.get("method_notes", [])
    body += [reliability_html(ctx), '<h2>Method and limits</h2><div class="card"><ul class="plain">',
             "".join(f"<li>{esc(n)}</li>" for n in notes), "</ul></div>",
             '<p class="note"><a href="../index.html">All runs and trends</a> · '
             '<a href="report.md">Markdown version</a> · transcripts are in <code>transcripts/</code></p>',
             footer(ctx.get("version"))]
    return page(f"CASUX: {cfg['name']}", "".join(body))


def remediation_html(ctx):
    cfg, summary, rem = ctx["cfg"], ctx["summary"], ctx["remediation"]
    dims = summary["dimensions"]
    scen = ctx.get("scenarios", {})
    body = ['<div class="eyebrow">CASUX remediation plan</div>', f'<h1>{esc(cfg["name"])}</h1>',
            meta_row([("From run", ctx["run_id"]), ("Date", summary["generated"][:10]),
                      ("Overall", f"{fmt(summary['overall_mean'])} / 5"), ("Fixes", len(rem["fixes"]))])]
    if rem.get("summary"):
        body.append(f'<p class="lede">{esc(rem["summary"])}</p>')
    body.append('<div class="callout"><p><b>These are proposals.</b> Nothing here has been applied to the bot, and '
                "whether to use any of it is your call. Record each decision so later runs can show what changed:</p>"
                f'<pre>casux.py decide --run {esc(ctx["run_id"])} --fix F1 --status applied   # or declined, deferred</pre>'
                + (f'<p style="margin-top:12px">A copy of the prompt with every fix applied is in '
                   f'<a href="{esc(rem["proposed_prompt_file"])}"><code>{esc(rem["proposed_prompt_file"])}</code></a>. '
                   "Your original prompt is untouched.</p>" if rem.get("proposed_prompt_file") else "") + "</div>")
    for fix in rem["fixes"]:
        status = fix.get("status", "proposed")
        body.append(f'<section class="card fix" id="{esc(fix["id"])}"><header><span class="id">{esc(fix["id"])}</span>'
                    f'<h3>{esc(fix["title"])}</h3><span style="flex:1"></span>{pill(status, FIX_STATUS)}</header>'
                    '<div class="chips">' + "".join(
                        f'<span class="chip">{esc(dims[k]["name"])} <b>{fmt(dims[k].get("mean"))}</b></span>'
                        for k in fix["dimensions"]) + f'<span class="chip">{FIX_TYPES[fix["fix_type"]]}</span></div>')
        if fix.get("decided") or fix.get("note"):
            when = f" on {esc(fix['decided'])}" if fix.get("decided") else ""
            note = f": {esc(fix['note'])}" if fix.get("note") else ""
            body.append(f'<p class="note" style="margin-top:8px">{FIX_STATUS[status][2]}{when}{note}</p>')
        body.append(f'<div class="lbl">Root cause</div><p>{esc(fix["root_cause"])}</p>')
        if fix.get("cause_quote"):
            body.append('<div class="lbl">The line in the current prompt that produces it</div>'
                        f'<blockquote><q>{esc(fix["cause_quote"])}</q></blockquote>')
        body.append('<div class="lbl">Fix, ready to paste</div>' + code_block(fix["fix"], fix["fix_type"] == "prompt_diff"))
        body.append(f'<div class="lbl">Watch for</div><p>{esc(fix["watch_for"])}</p>')
        if fix.get("verify_with"):
            items = "".join(f'<span class="chip"><b>{esc(s)}</b> {esc(scen.get(s, {}).get("title", ""))}</span>'
                            for s in fix["verify_with"])
            body.append(f'<div class="lbl">Rerun these to verify</div><div class="chips" style="margin-top:0">{items}</div>')
        body.append("</section>")
    body += ['<p class="note"><a href="report.html">Back to the score report</a> · '
             '<a href="../index.html">All runs and trends</a> · <a href="remediation.md">Markdown version</a></p>',
             footer(ctx.get("version"))]
    return page(f"Remediation plan: {cfg['name']}", "".join(body))


# ----------------------------------------------------------------- index.html

def short_date(iso):
    return iso[5:10] if iso else ""


def run_tick(run):
    label = run["label"] or short_date(run["created"])
    return label if len(label) <= 14 else label[:13] + "\u2026"


def change_since(run, prev, key):
    """Change in one dimension since the previous run. When the previous run is
    this run's baseline, use the paired change the report shows, so the two
    pages never disagree."""
    d = run["dims"].get(key, {})
    if run.get("baseline") == prev["run_id"] and d.get("delta") is not None:
        return d["delta"]
    was = prev["dims"].get(key, {}).get("mean")
    return d["mean"] - was if (d.get("mean") is not None and was is not None) else None


def series_html(name, runs, dims, version):
    latest = runs[-1]
    prev = runs[-2] if len(runs) > 1 else None
    first = runs[0]

    def tip(run, value, label):
        return (f"{label}: {value:.2f}\n{run['label'] or run['run_id']} · {run['created'][:10]}\n"
                f"{run['scored']} conversations")

    out = [f'<h2 style="margin-top:36px">{esc(name)}</h2>',
           meta_row([("Runs", len(runs)), ("First", first["created"][:10]), ("Latest", latest["created"][:10]),
                     ("Target", latest.get("target"))]),
           '<div class="tiles" style="grid-template-columns:1.25fr 1fr 1fr 1.25fr">',
           f'<div class="tile hero"><div class="k">Latest overall, out of 5</div><div class="v">{fmt(latest["overall"])}</div>'
           + (f'<div class="d">{delta_html(latest["overall"] - prev["overall"])} since the previous run</div>' if prev else
              '<div class="d">First run. Trends appear from the second.</div>') + "</div>",
           f'<div class="tile"><div class="k">Functional</div><div class="v">{fmt(latest["functional"])}</div>'
           + (f'<div class="d">{delta_html(latest["functional"] - prev["functional"])}</div>' if prev else "") + "</div>",
           f'<div class="tile"><div class="k">Social</div><div class="v">{fmt(latest["social"])}</div>'
           + (f'<div class="d">{delta_html(latest["social"] - prev["social"])}</div>' if prev else "") + "</div>",
           '<div class="tile"><div class="k">Latest run, nine dimensions</div><div class="counts">'
           + "".join(f"<span>{pill(s)} &nbsp;<b>{sum(1 for d in latest['dims'].values() if d.get('status') == s)}</b></span>"
                     for s in ("PASS", "NEEDS WORK", "FAIL")) + "</div></div></div>"]

    sets = {r.get("scenario_sha") for r in runs}
    if len(sets) > 1:
        out.append('<div class="callout"><p><b>Not every run used the same scenarios.</b> Runs with a different '
                   "scenario set (see the table) are simulated with different users, so compare them with care. "
                   "Use <code>--scenarios-from</code> to keep a series like for like.</p></div>")

    out.append('<h3 style="margin:28px 0 12px">Overall score by run</h3><div class="card">')
    out.append(trend_svg([(r["label"] or short_date(r["created"]), r["overall"], tip(r, r["overall"], "Overall"))
                          for r in runs], w=920, h=190, big=len(runs) <= 10))
    out.append("</div>")

    out.append('<h3 style="margin:28px 0 12px">Each dimension by run</h3><div class="small">')
    for key, dname, _g in dims:
        pts = []
        for r in runs:
            v = r["dims"].get(key, {}).get("mean")
            pts.append((run_tick(r), v, tip(r, v, dname) if v is not None else ""))
        change = ""
        if prev:
            d = change_since(latest, prev, key)
            noise = latest.get("baseline") == prev["run_id"] and latest["dims"].get(key, {}).get("verdict") == "within noise"
            change = delta_html(d, "within noise" if noise else None) if d is not None else ""
        out.append(f'<figure><figcaption>{esc(dname)}<span>{change}</span></figcaption>{trend_svg(pts)}</figure>')
    out.append("</div>")
    out.append('<p class="note">Every chart uses the same 1 to 5 scale. The darker horizontal line is the pass line at 4.0. '
               "The change shown is since the previous run; where that run is the baseline, it is the paired change "
               "from the report, shown in colour only when it is larger than noise. Hover or focus a point for the "
               "run behind it.</p>")

    changes = [r for r in runs if r.get("applied_from_baseline") or r.get("baseline")]
    if changes:
        out.append('<h3 style="margin:28px 0 4px">What changed between runs</h3><div class="card"><ul class="changes">')
        for r in changes:
            fixes = r.get("applied_from_baseline") or []
            what = ("applied " + "; ".join(f"<b>{esc(f['id'])}</b> {esc(f['title'])}" for f in fixes)) if fixes \
                else "no recorded fixes"
            if r.get("repeat_of"):
                what = "the same prompt, repeated to measure noise"
            moved = ""
            if r.get("baseline_overall") is not None:
                moved = f" {delta_html(r['overall'] - r['baseline_overall'])} overall"
            out.append(f"<li><b>{esc(r['label'] or r['run_id'])}</b> ({r['created'][:10]}), compared with "
                       f"<code>{esc(r['baseline'])}</code>: {what}.{moved}</li>")
        out.append("</ul></div>")

    abbr = {"proficiency": "Prof", "practicality": "Prac", "robustness": "Rob", "ease_of_use": "Ease",
            "humanness": "Hum", "sentiment": "Sent", "etiquette": "Etiq", "personality": "Pers",
            "anthropomorphism": "Anth"}
    out.append('<h3 style="margin:28px 0 12px">All runs</h3><div class="card scroll"><table class="runs"><thead><tr>'
               '<th>Date</th><th>Run</th><th class="num">n</th><th>Scenario set</th><th>Overall</th>')
    for key, dname, _g in dims:
        out.append(f'<th title="{esc(dname)}">{abbr.get(key, key[:4])}</th>')
    out.append("<th>Fixes</th><th></th></tr></thead><tbody>")
    for r in reversed(runs):
        same = "" if len(sets) == 1 else (" •" if r.get("scenario_sha") == latest.get("scenario_sha") else "")
        fx = r.get("fixes") or {}
        fixes = " · ".join(f"{v} {k}" for k, v in fx.items() if v) or "–"
        links = f'<a href="{esc(r["run_id"])}/report.html">Report</a>'
        if r.get("has_remediation"):
            links += f' · <a href="{esc(r["run_id"])}/remediation.html">Plan</a>'
        out.append(f'<tr><td class="sub">{r["created"][:10]}</td><td class="lab">{esc(r["label"] or r["run_id"])}'
                   f'<div>{esc(r.get("model") or r.get("adapter") or "")}</div></td>'
                   f'<td class="num">{r["scored"]}</td><td class="sub"><code>{esc(r.get("scenario_sha") or "")}</code>{same}</td>'
                   f'<td>{heat_cell(r["overall"])}</td>')
        for key, dname, _g in dims:
            d = r["dims"].get(key, {})
            t = f"{dname}: {d['mean']:.2f}\n{STATUS[d['status']][2]}" if d.get("mean") is not None else None
            out.append(f"<td>{heat_cell(d.get('mean'), t)}</td>")
        out.append(f'<td class="sub">{esc(fixes)}</td><td class="sub" style="white-space:nowrap">{links}</td></tr>')
    out.append("</tbody></table></div>")
    out.append(f'<p class="note">Cell shade follows the score: {SHADE.lower()} is higher. Column headers are the '
               "nine CASUX dimensions; hover a cell for its name and status.</p>")
    return "".join(out)


def index_html(history, dims, version):
    body = ['<div class="eyebrow">CASUX evaluations</div>', "<h1>Runs and trends</h1>",
            '<p class="lede" style="margin-top:10px">Every evaluation stored in this folder, grouped by bot, '
            "with how each score has moved from run to run.</p>"]
    if not history["series"]:
        body.append('<div class="card" style="margin-top:24px"><p style="margin:0">No scored runs yet.</p></div>')
    for series in history["series"]:
        body.append(series_html(series["name"], series["runs"], dims, version))
    body.append(footer(version))
    return page("CASUX runs and trends", "".join(body))


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
