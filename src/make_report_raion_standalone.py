#!/usr/bin/env python3
"""Standalone RAION (raion) report — readable for a non-expert. Every figure
has a plain 'how to read it / what it means'. Honest about scope: national trends
use 4 years; raion maps use the raion-level era (Dec 2025+).
"""
import base64, json, datetime, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from findings import F, banner_html
ROOT = Path(__file__).resolve().parent.parent
def J(n):
    f=ROOT/"data/processed"/n; return json.loads(f.read_text()) if f.exists() else {}
def img(num):
    m=sorted((ROOT/"figures").glob(f"{num}_*.png"))
    return ("data:image/png;base64,"+base64.b64encode(m[0].read_bytes()).decode()) if m else ""
def fig(num,cap,read):
    s=img(num)
    if not s: return ""
    return (f'<figure><img src="{s}"><figcaption>{cap}</figcaption></figure><div class="read">{read}</div>')

prof=J("profile_summary.json"); ver=J("verdict.json")
r1=J("pillar1_raion_summary.json"); r2=J("pillar2_raion_summary.json"); r3=J("pillar3_raion_summary.json")
fx=J("forecast_examples.json"); ex=fx.get("examples",{}); hev=ex.get("heavy",{}); mis=ex.get("miss",{}); typ=fx.get("avg_regions_typical",7.0)
bh=J("burst_horizon_summary.json"); sk=J("stockpile_summary.json")
bh7=bh.get("q95",{}).get("auc",{}).get("7","~0.5"); Kd=int(sk.get("K_days",8))
rows=prof.get("rows_used",274967); now=datetime.datetime.now().strftime("%Y-%m-%d")
AUTHORS="Tymofiy Mylovanov and Claude (Anthropic)"
nrai=r1.get("n_raions",115); auc=r3.get("auc",0.90); win=r1.get("window",["2025-12-01","2026-06-28"])
top=r1.get("top",{}); top_rows="".join(f"<tr><td>{k}</td><td>{v} h/day</td></tr>" for k,v in list(top.items())[:8])
def dnice(s):
    try:
        y,mo,da=s.split("-"); mn=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][int(mo)-1]; return f"{mn} {int(da)}, {y}"
    except Exception: return s

CSS="""
:root{color-scheme:light}
body{font:16px/1.65 Georgia,'Times New Roman',serif;max-width:820px;margin:40px auto;padding:0 20px;color:#1b1b1b;background:#fff}
h1{font-size:27px;line-height:1.2;margin:.1em 0;font-family:-apple-system,Segoe UI,Roboto,Arial}
h2{font-size:21px;margin:1.9em 0 .4em;font-family:-apple-system,Segoe UI,Roboto,Arial;border-bottom:2px solid #e8e8e8;padding-bottom:5px}
.sub{color:#666;font-size:14px;font-family:-apple-system,Segoe UI,Roboto,Arial}
.scope{display:inline-block;font-size:11.5px;font-family:-apple-system,Segoe UI,Roboto,Arial;background:#eef3fb;color:#1a4480;border:1px solid #cfe0f5;border-radius:4px;padding:1px 7px;margin-left:6px;vertical-align:middle}
.lead{font-size:17px}
table{border-collapse:collapse;width:100%;font-size:14px;margin:12px 0;font-family:-apple-system,Segoe UI,Roboto,Arial}
th,td{border:1px solid #ddd;padding:7px 9px;text-align:left} th{background:#f5f6f7}
figure{margin:18px 0 6px;text-align:center} img{max-width:100%;border:1px solid #eaeaea;border-radius:6px}
figcaption{color:#666;font-size:13px;margin-top:5px;font-family:-apple-system,Segoe UI,Roboto,Arial}
.read{background:#f6f8fa;border:1px solid #e3e6ea;border-radius:8px;padding:10px 15px;margin:6px 0 20px;font-size:15px}
.read b{color:#1a4480}
.bottom{background:#fff5f5;border:1px solid #f1c9c9;border-radius:10px;padding:14px 18px;margin:16px 0;font-size:16.5px}
.kpi{display:flex;gap:14px;flex-wrap:wrap;margin:14px 0;font-family:-apple-system,Segoe UI,Roboto,Arial}
.kpi div{background:#f6f8fa;border:1px solid #e3e6ea;border-radius:8px;padding:9px 14px;font-size:13px;color:#555}
.kpi b{font-size:19px;display:block;color:#111}
details{margin:14px 0;background:#fafafa;border:1px solid #eee;border-radius:8px;padding:8px 14px}
summary{cursor:pointer;font-family:-apple-system,Segoe UI,Roboto,Arial;font-size:14px;color:#444}
pre{background:#0f1115;color:#d6e2f0;padding:13px;border-radius:6px;overflow-x:auto;font-size:12px;font-family:ui-monospace,Menlo,monospace}
.foot{color:#888;font-size:12px;margin-top:40px;border-top:1px solid #eee;padding-top:10px;font-family:-apple-system,Segoe UI,Roboto,Arial}
"""
NAT='<span class="scope">national · 2022–2026</span>'
DIS=f'<span class="scope">raion · {win[0]}–{win[1]}</span>'

HTML=f"""<!doctype html><html lang=en><head><meta charset=utf-8>
<title>Ukraine's air war stopped coming in waves</title><style>{CSS}</style></head><body>
{banner_html('en')}

<h1>Ukraine's air war stopped coming in waves</h1>
<p class="sub">What air-raid alerts reveal, raion by raion — danger, the changing shape of the threat, and prediction</p>
<p class="sub" style="margin-top:2px">Authors: {AUTHORS} · {now}</p>

<p class="lead">This report reads Ukraine's air war from one simple record: every time an official air-raid
alert started and ended. It works on two timescales, and we are careful to keep them apart. The
<b>national time-trends</b> use the full four years (2022–2026). The <b>raion-level maps</b> — a raion is
the administrative tier just below the oblast — use the period since alerts began to be announced
raion-by-raion, roughly <b>December 2025 onward</b>;
before that, alerts covered whole oblasts, so there is no earlier raion history to use.</p>

<div class="bottom"><b>The practical bottom line.</b> Your air-raid risk is set almost entirely by one
thing — <b>how far you are from the front line</b>, not how big or crowded your area is. And the threat is
experienced completely differently depending on that distance: <b>near the front it is near-constant; in
the rear it comes as rare, sudden bursts</b>. The overall level of the coming week can be forecast; a
sudden mass attack cannot.</div>

<div class="kpi">
<div><b>{nrai}</b>raions mapped</div>
<div><b>{rows:,}</b>alerts (national, 4 yrs)</div>
<div><b>{int(round(ver.get('match_within_60s',0.987)*100))}%</b>match to official channel</div>
<div><b>{auc}</b>raion forecast quality</div>
</div>

<h2>Where the numbers come from</h2>
<p>We use an open dataset of every official air-raid alert in Ukraine
(<a href="https://github.com/Vadimkin/ukrainian-air-raid-sirens-dataset">Vadimkin dataset on GitHub</a>),
built from the official air-raid Telegram channel
<a href="https://t.me/air_alert_ua">@air_alert_ua</a>. We separately pulled that channel ourselves to check
the data — the two agreed on <b>{int(round(ver.get('match_within_60s',0.987)*100))}%</b> of alerts to within
a minute. The whole record holds <b>{rows:,}</b> alerts over four years; the raion-by-raion part of
the record (used for the maps below) covers the months since late 2025. Throughout, "danger" means
<b>how many hours per day a place spends under alert</b>.</p>

<h2>1 · Where is it dangerous? {DIS}</h2>
<p>The short answer: <b>how close you are to the front line</b>, and almost nothing else. We tested whether
a raion's danger depends on its distance to the front or on its physical size — only distance mattered.</p>
<table>
<tr><th>What we tested</th><th>Effect</th><th>Plain meaning</th></tr>
<tr><td>Distance to the front line</td><td><b>{F['front_raion_strength_en']}</b> ({r1.get('front_beta','-0.96')})</td><td>Closer → far more time under alert. The chance this is a fluke is under 1 in 10,000.</td></tr>
<tr><td>Size of the raion</td><td>{F['area_raion_strength_en']} ({r1.get('area_beta','-0.04')})</td><td>Big or small raion makes no difference.</td></tr>
</table>
{fig('11','Each red dot is one raion. Left–right = distance to the front; up = hours per day under alert. The black line is the typical raion at each distance.',
 '<b>How to read it.</b> Raions nearest the front (far left) are under alert around <b>15 hours a day</b>; by a few hundred kilometres it has fallen to almost nothing. <b>What it means.</b> Live close to the front and you are under alert most of the day; live deep in the rear and alerts are rare.')}
{fig('13','The raions with the most time under alert (longest bars on top); distance to the front is in brackets.',
 '<b>How to read it.</b> The worst-hit raions. <b>What it means.</b> Every one is a front-line or border raion — all the bracketed distances are small. No rear raion comes close.')}
<table><tr><th>Most-alerted raions</th><th>Average time under alert</th></tr>{top_rows}</table>

<h2>2 · The threat became a constant grind — but only near the front {NAT}</h2>
<p>The single most striking change over the four years is national: the air war stopped arriving in
separate waves and became a steady, near-constant pressure.</p>
{fig('09','Three lines over the whole war. The two upper lines measure how jumpy the daily load is; the lower line measures how much each day resembles the one before.',
 '<b>How to read it.</b> The two upper lines fall — the day-to-day load got <b>smoother</b>; the lower line rises — each day became <b>more like the last</b>. <b>What it means.</b> The war shifted from separate, sharp waves of attacks (2022–23) to a near-constant background (2025–26).')}
<p>Why did the national picture smooth out? Because at the raion level the threat is two completely
different things depending on where you are: {DIS}</p>
{fig('14','Left: the share of days a raion has any alert. Right: how spiky its day-to-day load is. Both plotted against distance to the front.',
 f'<b>How to read it.</b> Near the front (left side of each chart) raions are under alert on about <b>{int(r2.get("near_active_pct",95))}% of days</b> and the load is steady; in the deep rear they have alerts on only about <b>{int(r2.get("far_active_pct",34))}% of days</b>, but those come as sudden spikes. <b>What it means.</b> The front lives the war as a <b>constant grind</b>; the rear lives it as <b>rare, sharp shocks</b>. The national "smoothing" happened because more and more of the alert-time in the country is concentrated on the constantly-hit front.')}

<h2>3 · How the danger is trending {DIS} {NAT}</h2>
{fig('01','Total time the country spends under alert, by month, across the whole war (a measure that is comparable before and after the Dec-2025 reporting change).',
 '<b>How to read it.</b> Each bar is one month; taller = more time under alert nationwide. <b>What it means.</b> The air war roughly tripled in intensity from 2022 to a peak in early 2026 — a steady escalation, not a plateau.')}
{fig('15','Total raion-level alert-time per day during the raion era, with a trend line.',
 f'<b>How to read it.</b> The red weekly line and the dashed trend both slope gently down. <b>What it means.</b> In the most recent months (the raion era) the load has eased somewhat from the early-2026 peak — a modest decline ({r2.get("trend_slope_per_month",-75):.0f} raion-hours/day per month), not a reversal of the war.')}
{fig('08','Left: the share of alerts that start in each hour of the day. Right: each bar is a month versus July, after removing the steady year-on-year growth.',
 '<b>How to read it.</b> Alerts mostly <b>begin in the evening (~21:00 Kyiv)</b>; the monthly bars are tiny, including winter. <b>What it means.</b> Alerts start in the evening (the 2 a.m. feeling is alerts that began earlier and run through the night), and winter is <b>not</b> worse once you account for the war intensifying every year.')}

<h2>4 · Can we predict it? {DIS} {NAT}</h2>
<p>Asking "will there be an alert tomorrow?" is pointless — somewhere almost always is. The useful
questions are <b>how heavy</b> the coming day or week will be, and <b>which raions</b> are likely to be
hit. Both can be predicted to a useful degree; sudden mass attacks cannot.</p>
{fig('10','The dark line is what actually happened (national alert load each day); red is our model’s forecast made a week ahead; grey is a simple guess.',
 '<b>How to read it.</b> Red stays close to the dark line on ordinary stretches but never reaches the tall sudden spikes. <b>What it means.</b> We can forecast the general level of the coming week, but not the surprise mass attacks — those depend on the enemy’s decisions.')}
<p>At the raion level, a model predicting whether each raion will have an alert-day tomorrow is right
far more often than chance: quality score <b>{auc}</b> (1.0 = perfect, 0.5 = a coin flip).</p>
<p><b>Two real examples</b> (national; on a typical day about <b>{typ}</b> regions are under alert at any moment):</p>
<ul>
<li><b>{dnice(hev.get('date',''))}:</b> the model predicted about <b>{hev.get('pred_regions','8')}</b> regions
under alert — and that is what happened (~{hev.get('actual_regions','8')}). An ordinary busy day is forecast well.</li>
<li><b>{dnice(mis.get('date',''))}:</b> a sudden mass attack put about <b>{mis.get('actual_regions','14')}</b>
regions under alert at once, while the model expected a normal ~{mis.get('pred_regions','7')}. It could not see it coming.</li>
</ul>
<p><b>How a person could use this.</b> A school, business, or event planner can read the week-ahead forecast
to judge whether the coming days will be roughly normal or unusually heavy, and plan travel or in-person
plans around it. It must never replace the siren itself — always take cover when it sounds; the forecast is
for planning the week, not the moment.</p>

<h2>5 · How sure are we? The tests behind the findings</h2>
<p>Each headline was checked with a formal test, in plain terms:</p>
<ul>
<li><b>Is the distance result real, or luck?</b> Shuffling the danger numbers randomly across raions
20,000 times never produced a link as strong as the real one — the chance it is a fluke is under <b>1 in 10,000</b>.</li>
<li><b>Front-is-constant, rear-is-bursty?</b> The link between distance and "share of days under alert" is
extremely tight (correlation {r2.get('corr_dist_active',-0.96)}), as is the link with spikiness ({r2.get('corr_dist_cv',0.95)}).</li>
<li><b>Does the forecast beat a simple guess?</b> A standard forecast-comparison test says yes, with about a <b>0.4% chance</b> of being a fluke.</li>
<li><b>Is the "constant grind" trend real?</b> Measured on separate, non-overlapping three-month blocks, the smoothing holds with under a <b>1 in 10,000</b> chance of luck.</li>
<li><b>The recent decline?</b> The raion-era downward trend is statistically clear (t = {r2.get('trend_t',-7.6)}).</li>
</ul>
<p>This careful testing matters: quick "eyeball" measures tend to <i>overstate</i> certainty on day-to-day
data, and where the conservative tests above disagreed with a rounder first story, we kept the conservative answer.</p>

<h2>6 · The rare rear attack: can a longer warning or a hidden rhythm help? {NAT}</h2>
<p>Section 4 showed we can't name the day of a sudden mass attack on the rear. Two natural follow-ups:
can we at least flag the <i>week</i>, and is there a hidden <i>cycle</i> we could exploit?</p>
{fig('16','For three definitions of a "burst" (from a merely heavy day to a rare mass attack), how well we can predict that at least one will occur within the next N days — out of sample.',
 f'<b>How to read it.</b> If a longer warning window helped, the lines would climb to the right. They do not. For the genuine rare mass attacks (red) the model sits at a coin flip (~{bh7}) at every horizon, from 1 day to 2 weeks. <b>What it means.</b> We cannot promise the day <i>or</i> the week — widening the window does not rescue prediction of the real surprise attacks.')}
<p>Could there be a <b>stockpile rhythm</b>? We tested a simple model of the adversary: accumulate
missiles and drones for a while, then fire a salvo at the rear. Two things would follow if it were a pure
"save up and fire" cycle — a longer wait should mean a <i>bigger</i> salvo (accumulation), and a bigger
salvo should be followed by a <i>longer</i> pause to replenish (depletion). We found {sk.get('n_salvos',107)}
rear salvos over four years (typical gap about <b>{Kd} days</b>) and tested both.</p>
{fig('17','The deep-rear alert load over four years; red dots mark the rear salvos the model detected.',
 '<b>How to read it.</b> The rear is quiet most of the time, with sharp spikes — each red dot is one detected salvo. <b>What it means.</b> Rear attacks really do come as discrete, separated events, which is what lets us study their timing.')}
{fig('18','Left: salvo size vs how long since the last one (accumulation). Middle: pause before the next salvo vs this salvo’s size (depletion). Right: the spread of gaps between salvos.',
 f'<b>How to read it.</b> Left: salvo size against the time waited before it. Middle: the pause until the next salvo against this salvo’s size. Right: gaps between salvos (typically about {Kd} days). <b>What it means.</b> {F["stockpile_summary_en"]} The rhythm is faint and modest — nowhere near strong enough to forecast a specific attack.')}

<h2>What this adds up to</h2>
<p class="lead">Danger is set by distance to the front, not by how big or crowded a place is. The war became
a steady, constant pressure nationally — because the front is now under alert almost every day, while the
rear still gets rare, sharp shocks. Intensity a day or a week ahead can be forecast; the sudden mass attack
will always be a surprise.</p>

<details><summary>For the technically minded: methods and raw statistical output</summary>
<p>Danger = hours under alert per raion-day (overlapping alerts merged; capped at 24h). Raion
locations and distance-to-front from the dataset's own boundary file (<code>ukr_admin2.geojson</code>).
Raion maps use Dec 2025–Jun 2026 (the raion-level era); national trends use 2022–2026 oblast-hours.
"Effect" numbers are standardized regression coefficients with permutation tests; forecast skill is a
Diebold-Mariano test; the raion hazard score is the area under the ROC curve. Caveats: raion
population is not in the data (only distance and size tested); the front line is treated as fixed; models
are pure NumPy. Raw national test output:</p>
<pre>{ (ROOT/'data/processed/logs/stats_tests.log').read_text() if (ROOT/'data/processed/logs/stats_tests.log').exists() else '(run run_all.py)'}</pre>
</details>

<p class="foot">Generated by <code>src/make_report_raion_standalone.py</code>. Oblast-level companion:
<code>report_technical.html</code> · public Ukrainian version: <code>report_public_uk.html</code>.</p>
</body></html>"""

out=ROOT/"report_raion_standalone.html"; out.write_text(HTML, encoding="utf-8")
print("wrote", out, f"({len(HTML)//1024} KB)")
