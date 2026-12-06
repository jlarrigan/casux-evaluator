"""Calibration: how closely does the LLM judge agree with people?

Three steps, driven by `casux.py calibrate`:
  export  pick a sample of finished conversations and write one self-contained
          HTML rating form (no judge scores in it, so raters are blind to them)
  import  check and store a rater's downloaded ratings file
  report  compare judge and human scores, dimension by dimension

Standard library only. casux.py does the file handling; this module holds the
sampling, the form, the checks and the comparison.
"""

import html
import json
import random
import statistics

import stats

esc = html.escape


def pick_sample(scenarios, n, seed):
    """A sample spread across the scenario buckets in proportion, at least one each."""
    rng = random.Random(seed)
    by_bucket = {}
    for s in scenarios:
        by_bucket.setdefault(s["bucket"], []).append(s["id"])
    n = min(n, len(scenarios))
    total = len(scenarios)
    take = {b: max(1, round(n * len(ids) / total)) for b, ids in by_bucket.items()}
    while sum(take.values()) > n and any(v > 1 for v in take.values()):
        take[max(take, key=take.get)] -= 1
    chosen = []
    for bucket, ids in sorted(by_bucket.items()):
        chosen += rng.sample(sorted(ids), min(take[bucket], len(ids)))
    return sorted(chosen)


def validate_ratings(data, run_id, sample_ids, dim_keys):
    errors = []
    if not isinstance(data, dict):
        return ["The ratings file must be a JSON object."]
    if data.get("run_id") != run_id:
        errors.append(f"This file is for run {data.get('run_id')!r}, not {run_id!r}.")
    if not str(data.get("rater", "")).strip():
        errors.append("The file has no rater name.")
    ratings = data.get("ratings")
    if not isinstance(ratings, dict) or not ratings:
        return errors + ["The file has no ratings."]
    for sid, row in ratings.items():
        if sid not in sample_ids:
            errors.append(f"{sid} is not in this run's calibration sample.")
            continue
        if not isinstance(row, dict):
            errors.append(f"{sid}: ratings must be an object.")
            continue
        for key, value in row.items():
            if key not in dim_keys:
                errors.append(f"{sid}: unknown dimension {key!r}.")
            elif value is not None and not (isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 5):
                errors.append(f"{sid}.{key} must be a whole number from 1 to 5, or null. Got {value!r}.")
    return errors


def compare(judge, ratings, dimensions):
    """judge: {sid: {dim: score}}. ratings: {rater: {sid: {dim: score}}}.

    The human score for a conversation is the mean of the raters who scored it.
    Bias is judge minus human: positive means the judge is the more generous.
    """
    keys = [d[0] for d in dimensions]
    raters = sorted(ratings)

    def human(sid, key):
        values = [ratings[r][sid][key] for r in raters
                  if sid in ratings[r] and ratings[r][sid].get(key) is not None]
        return statistics.fmean(values) if values else None

    rated = sorted({sid for r in raters for sid in ratings[r]} & set(judge))
    by_dim, everything = {}, []
    for key in keys:
        pairs = [(judge[sid].get(key), human(sid, key)) for sid in rated]
        everything += pairs
        entry = stats.agreement(pairs)
        both = [(a, b) for a, b in pairs if a is not None and b is not None]
        if both:
            entry["judge_mean"] = round(statistics.fmean(a for a, _ in both), 2)
            entry["human_mean"] = round(statistics.fmean(b for _, b in both), 2)
        by_dim[key] = entry
    out = {"raters": raters, "conversations": len(rated),
           "judge_vs_human": {"overall": stats.agreement(everything), "by_dimension": by_dim}}
    if len(raters) > 1:
        a, b = raters[:2]
        shared = sorted(set(ratings[a]) & set(ratings[b]))
        pairs = [(ratings[a][sid].get(k), ratings[b][sid].get(k)) for sid in shared for k in keys]
        out["human_vs_human"] = dict(stats.agreement(pairs), raters=[a, b], conversations=len(shared))
    return out


def pct(x):
    return "n/a" if x is None else f"{x:.0%}"


def num(x, signed=False):
    if x is None:
        return "n/a"
    return f"{x:+.2f}" if signed else f"{x:.2f}"


def verdict(overall):
    """A plain reading of the headline numbers. Cautious on purpose."""
    n, kappa = overall.get("n", 0), overall.get("weighted_kappa")
    if n < 30:
        return (f"Only {n} paired scores so far. Treat these numbers as a first look; agreement statistics "
                "need more ratings to settle.")
    if kappa is None:
        return "Agreement could not be summarized, because the scores do not vary enough."
    if kappa >= 0.6:
        return "The judge tracks the human raters closely on this sample."
    if kappa >= 0.4:
        return "The judge agrees with the human raters moderately. Check the per-dimension rows for where it parts ways."
    return "The judge and the human raters disagree often on this sample. Do not rely on the scores until the rubric is revised."


def report_md(result, dimensions):
    o = result["judge_vs_human"]["overall"]
    lines = ["# Calibration: LLM judge against human raters", "",
             f"Run `{result.get('run_id', '')}`. {result['conversations']} conversation(s) rated by "
             f"{len(result['raters'])} rater(s): {', '.join(result['raters'])}.", "",
             verdict(o), "",
             f"Across all dimensions ({o.get('n', 0)} paired scores): same score {pct(o.get('exact'))}, within one "
             f"point {pct(o.get('within_one'))}, quadratic weighted kappa {num(o.get('weighted_kappa'))}, Spearman "
             f"{num(o.get('spearman'))}, mean absolute difference {num(o.get('mean_abs_diff'))}, bias "
             f"{num(o.get('bias'), True)} (judge minus human).", "",
             "| Dimension | n | Judge mean | Human mean | Bias | Within one | Weighted kappa |",
             "|---|---|---|---|---|---|---|"]
    for key, name, _group in dimensions:
        d = result["judge_vs_human"]["by_dimension"][key]
        lines.append(f"| {name} | {d.get('n', 0)} | {num(d.get('judge_mean'))} | {num(d.get('human_mean'))} | "
                     f"{num(d.get('bias'), True)} | {pct(d.get('within_one'))} | {num(d.get('weighted_kappa'))} |")
    hh = result.get("human_vs_human")
    if hh:
        lines += ["", f"For comparison, raters {' and '.join(hh['raters'])} agree with each other within one point "
                      f"{pct(hh.get('within_one'))} of the time (weighted kappa {num(hh.get('weighted_kappa'))}, "
                      f"{hh.get('n', 0)} paired scores). The judge cannot be expected to agree with people more "
                      "closely than people agree with each other."]
    lines += ["", "Bias is the judge's mean minus the humans' mean: positive means the judge is more generous. "
                  "Weighted kappa is 1 for perfect agreement and 0 for chance."]
    return "\n".join(lines) + "\n"


def report_html(result, dimensions, cfg, render):
    o = result["judge_vs_human"]["overall"]
    body = ['<div class="eyebrow">CASUX calibration</div>', f'<h1>{esc(cfg["name"])}</h1>',
            render.meta_row([("Run", result.get("run_id")), ("Conversations", result["conversations"]),
                             ("Raters", ", ".join(result["raters"])), ("Paired scores", o.get("n", 0))]),
            f'<p class="lede">{esc(verdict(o))}</p>',
            '<div class="tiles">',
            f'<div class="tile hero"><div class="k">Within one point</div><div class="v">{pct(o.get("within_one"))}</div>'
            '<div class="d">of judge scores, against the human score</div></div>',
            f'<div class="tile"><div class="k">Weighted kappa</div><div class="v">{num(o.get("weighted_kappa"))}</div>'
            '<div class="d">1 is perfect, 0 is chance</div></div>',
            f'<div class="tile"><div class="k">Same score</div><div class="v">{pct(o.get("exact"))}</div>'
            '<div class="d">exact agreement</div></div>',
            f'<div class="tile"><div class="k">Bias</div><div class="v">{num(o.get("bias"), True)}</div>'
            '<div class="d">judge minus human; positive is a more generous judge</div></div></div>',
            '<h2>By dimension</h2><div class="card"><table><thead><tr><th>Dimension</th><th class="num">n</th>'
            '<th class="num">Judge mean</th><th class="num">Human mean</th><th class="num">Bias</th>'
            '<th class="num">Within one</th><th class="num">Weighted kappa</th></tr></thead><tbody>']
    for key, name, _group in dimensions:
        d = result["judge_vs_human"]["by_dimension"][key]
        body.append(f'<tr><td><b>{esc(name)}</b></td><td class="num">{d.get("n", 0)}</td>'
                    f'<td class="num">{num(d.get("judge_mean"))}</td><td class="num">{num(d.get("human_mean"))}</td>'
                    f'<td class="num">{num(d.get("bias"), True)}</td><td class="num">{pct(d.get("within_one"))}</td>'
                    f'<td class="num">{num(d.get("weighted_kappa"))}</td></tr>')
    body.append("</tbody></table></div>")
    hh = result.get("human_vs_human")
    if hh:
        body.append(f'<p class="note">For comparison, raters {esc(" and ".join(hh["raters"]))} agree with each other '
                    f'within one point {pct(hh.get("within_one"))} of the time (weighted kappa '
                    f'{num(hh.get("weighted_kappa"))}). The judge cannot be expected to agree with people more closely '
                    "than people agree with each other.</p>")
    body += ['<p class="note"><a href="../report.html">Back to the score report</a> · '
             '<a href="calibration.md">Markdown version</a></p>', render.footer(None)]
    return render.page(f"CASUX calibration: {cfg['name']}", "".join(body))


# ----------------------------------------------------------------- the rating form

FORM_CSS = """
.bar{position:sticky;top:0;z-index:5;background:var(--page);padding:14px 0;border-bottom:1px solid var(--grid);
display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.bar input[type=text]{font:inherit;padding:7px 10px;border:1px solid var(--axis);border-radius:8px;background:var(--surface);
color:var(--ink);width:200px}
button{font:inherit;font-weight:600;padding:7px 14px;border-radius:8px;border:1px solid var(--axis);background:var(--surface);
color:var(--ink);cursor:pointer}
button.primary{background:var(--accent);border-color:var(--accent);color:#fff}
button:disabled{opacity:.45;cursor:default}
.cols{display:grid;grid-template-columns:1.25fr 1fr;gap:24px;margin-top:20px;align-items:start}
.msg{border-radius:12px;padding:10px 14px;margin:0 0 10px;white-space:pre-wrap;max-width:92%}
.msg.user{background:var(--track);margin-left:auto}
.msg.bot{background:var(--surface);border:1px solid var(--border)}
.who{font-size:11.5px;color:var(--ink2);margin:0 2px 3px}
.who.user{text-align:right}
.rate{position:sticky;top:76px;max-height:calc(100vh - 96px);overflow-y:auto}
.q{padding:12px 0;border-top:1px solid var(--grid)}.q:first-child{border-top:0;padding-top:0}
.q .name{font-weight:650}.q .asks{color:var(--ink2);font-size:13px;margin-bottom:8px}
.opts{display:flex;gap:6px;flex-wrap:wrap}
.opts label{display:inline-flex;align-items:center;justify-content:center;min-width:38px;padding:5px 9px;border:1px solid var(--axis);
border-radius:8px;cursor:pointer;font-weight:600;font-size:13.5px}
.opts input{position:absolute;opacity:0;pointer-events:none}
.opts label:has(input:checked){background:var(--accent);border-color:var(--accent);color:#fff}
.opts label:has(input:focus-visible){outline:2px solid var(--ink);outline-offset:2px}
.opts label.na{font-weight:500;color:var(--ink2)}
details{margin-top:8px;font-size:13px;color:var(--ink2)}details summary{cursor:pointer}
details dl{margin:6px 0 0;display:grid;grid-template-columns:auto 1fr;gap:3px 10px}details dd{margin:0}
textarea{width:100%;font:inherit;border:1px solid var(--axis);border-radius:8px;padding:8px 10px;background:var(--surface);
color:var(--ink);min-height:60px}
.dots{display:flex;gap:5px;flex-wrap:wrap}
.dots button{padding:3px 0;width:38px;font-size:12px;font-weight:500}
.dots button.done{border-color:var(--good)}.dots button.here{background:var(--ink);color:var(--surface);border-color:var(--ink)}
@media (max-width:860px){.cols{grid-template-columns:1fr}.rate{position:static}}
"""

FORM_JS = r"""
(function(){
var D=JSON.parse(document.getElementById('data').textContent);
var KEY='casux-ratings-'+D.run_id, S={rater:'',ratings:{},comments:{}}, at=0;
try{var saved=JSON.parse(localStorage.getItem(KEY));if(saved&&saved.ratings)S=saved}catch(e){}
function save(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}}
function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e}
function complete(id){var r=S.ratings[id]||{};return D.dimensions.every(function(d){return d.key in r})}
function countDone(){return D.items.filter(function(i){return complete(i.id)}).length}
var rater=document.getElementById('rater');rater.value=S.rater||'';
rater.addEventListener('input',function(){S.rater=rater.value;save();status()});
function status(){
  document.getElementById('progress').textContent=countDone()+' of '+D.items.length+' rated';
  document.getElementById('dl').disabled=!S.rater.trim()||countDone()===0;
  var dots=document.getElementById('dots');dots.textContent='';
  D.items.forEach(function(it,i){var b=el('button',(complete(it.id)?'done ':'')+(i===at?'here':''),String(i+1));
    b.title=it.id;b.addEventListener('click',function(){at=i;draw()});dots.appendChild(b)});
}
function draw(){
  var it=D.items[at], left=document.getElementById('talk'), right=document.getElementById('qs');
  left.textContent='';right.textContent='';
  left.appendChild(el('h2',null,'Conversation '+(at+1)+' of '+D.items.length));
  var brief=el('details');brief.appendChild(el('summary',null,'What this user wanted (the bot never saw this)'));
  var dl=el('dl');[['Who',it.who],['Goal',it.goal],['Held back',it.hidden],['A strong reply would',it.success]].forEach(function(p){
    if(p[1]){dl.appendChild(el('dt',null,p[0]));dl.appendChild(el('dd',null,p[1]))}});
  brief.appendChild(dl);left.appendChild(brief);left.appendChild(el('div')).style.height='14px';
  it.turns.forEach(function(t){
    left.appendChild(el('div','who user','User'));left.appendChild(el('div','msg user',t.user));
    left.appendChild(el('div','who','Bot'));left.appendChild(el('div','msg bot',t.assistant))});
  var r=S.ratings[it.id]||(S.ratings[it.id]={});
  D.dimensions.forEach(function(d){
    var q=el('div','q');q.appendChild(el('div','name',d.name));q.appendChild(el('div','asks',d.asks));
    var opts=el('div','opts');
    [1,2,3,4,5,null].forEach(function(v){
      var lab=el('label',v===null?'na':null), inp=document.createElement('input');
      inp.type='radio';inp.name=d.key;inp.checked=(d.key in r)&&r[d.key]===v;
      inp.addEventListener('change',function(){r[d.key]=v;save();status()});
      lab.appendChild(inp);lab.appendChild(document.createTextNode(v===null?'Not shown':String(v)));opts.appendChild(lab)});
    q.appendChild(opts);
    var a=el('details');a.appendChild(el('summary',null,'What 1, 3 and 5 look like'));
    var adl=el('dl');['1','3','5'].forEach(function(k){adl.appendChild(el('dt',null,k));adl.appendChild(el('dd',null,d.anchors[k]))});
    a.appendChild(adl);q.appendChild(a);right.appendChild(q)});
  var c=el('div','q');c.appendChild(el('div','name','Anything else? (optional)'));
  var ta=document.createElement('textarea');ta.value=S.comments[it.id]||'';
  ta.addEventListener('input',function(){S.comments[it.id]=ta.value;save()});c.appendChild(ta);right.appendChild(c);
  document.getElementById('prev').disabled=at===0;document.getElementById('next').disabled=at===D.items.length-1;
  status();window.scrollTo(0,0);
}
document.getElementById('prev').addEventListener('click',function(){if(at>0){at--;draw()}});
document.getElementById('next').addEventListener('click',function(){if(at<D.items.length-1){at++;draw()}});
document.getElementById('dl').addEventListener('click',function(){
  var out={run_id:D.run_id,rater:S.rater.trim(),created:new Date().toISOString(),instrument_version:D.instrument_version,
    ratings:{},comments:{}};
  D.items.forEach(function(it){if(complete(it.id)){out.ratings[it.id]=S.ratings[it.id];
    if(S.comments[it.id])out.comments[it.id]=S.comments[it.id]}});
  var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}));
  a.download='casux-ratings-'+S.rater.trim().toLowerCase().replace(/[^a-z0-9]+/g,'-')+'.json';a.click()});
draw();
})();
"""


def form_html(run_id, cfg, instrument, items):
    """One file a rater can open offline. It holds the transcripts and the rubric,
    and nothing about how the judge scored them."""
    data = {
        "run_id": run_id,
        "instrument_version": instrument.get("adaptation_version"),
        "dimensions": [{"key": d["key"], "name": d["name"], "asks": d["asks"], "anchors": d["anchors"]}
                       for d in instrument["dimensions"]],
        "items": [{
            "id": it["scenario"]["id"],
            "who": (it["scenario"].get("persona") or {}).get("who", ""),
            "goal": it["scenario"].get("goal", ""),
            "hidden": "; ".join(it["scenario"].get("hidden_constraints") or []),
            "success": it["scenario"].get("success_looks_like", ""),
            "turns": [{"user": t["user"], "assistant": t["assistant"]} for t in it["turns"]],
        } for it in items],
    }
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    import render
    body = (
        '<div class="eyebrow">CASUX calibration</div>'
        f'<h1>Rate these conversations: {esc(cfg["name"])}</h1>'
        '<p class="lede" style="margin-top:10px">Read each conversation between a simulated user and the bot, then score '
        "the bot on nine things from 1 (poor) to 5 (excellent). Score what the bot did, not the user. If a conversation "
        'gave you nothing to judge a dimension by, choose "Not shown". Your answers are saved in this browser as you go.</p>'
        '<div class="bar"><input type="text" id="rater" placeholder="Your name" aria-label="Your name">'
        '<button id="prev">Previous</button><button id="next">Next</button>'
        '<span id="progress" class="note" style="margin:0"></span><span style="flex:1"></span>'
        '<button id="dl" class="primary">Download ratings</button></div>'
        '<div id="dots" class="dots" style="margin-top:12px"></div>'
        '<div class="cols"><div id="talk"></div><div class="card rate"><div id="qs"></div></div></div>'
        '<p class="note">When you have finished, press Download ratings and send the file back.</p>'
        f'<script type="application/json" id="data">{blob}</script>'
    )
    page = render.page(f"Rate: {cfg['name']}", body)
    page = page.replace("</style>", FORM_CSS + "</style>", 1)
    return page.replace("</body>", f"<script>{FORM_JS}</script></body>", 1)
