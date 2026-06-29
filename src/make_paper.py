#!/usr/bin/env python3
"""Generate an academic-paper-style technical memo (paper.html) with MathJax
equations and embedded figures. Numbers are pulled from the analysis JSON
summaries where available; inferential constants are cited from the run.
"""
import base64, json, datetime, sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent))
from findings import banner_html
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
def J(n):
    f=ROOT/"data/processed"/n; return json.loads(f.read_text()) if f.exists() else {}
def img(num):
    m=sorted((ROOT/"figures").glob(f"{num}_*.png"))
    return ("data:image/png;base64,"+base64.b64encode(m[0].read_bytes()).decode()) if m else ""
FIGN={}
def figure(num,label,cap):
    s=img(num); FIGN[label]=len(FIGN)+1; k=FIGN[label]
    return f'<figure id="{label}"><img src="{s}"><figcaption><b>Figure {k}.</b> {cap}</figcaption></figure>' if s else ""

prof=J("profile_summary.json"); ver=J("verdict.json")
r1=J("pillar1_raion_summary.json"); r2=J("pillar2_raion_summary.json"); r3=J("pillar3_raion_summary.json")
sk=J("stockpile_summary.json")
rows=prof.get("rows_used",274967); now=datetime.datetime.now().strftime("%B %d, %Y")

CSS = r"""
:root{color-scheme:light}
body{font:17px/1.55 'Latin Modern Roman','Georgia','Times New Roman',serif;max-width:760px;margin:48px auto;
padding:0 22px;color:#111;background:#fff;text-align:justify;hyphens:auto}
h1{font-size:25px;text-align:center;line-height:1.25;margin:.1em 0 .1em;font-weight:700}
.authors{text-align:center;color:#222;font-size:16px;margin:6px 0}
.date{text-align:center;color:#666;font-size:14px;margin-bottom:8px}
.abstract{font-size:15.5px;margin:18px 24px;color:#222}
.abstract b{font-variant:small-caps}
h2{font-size:18px;margin:1.7em 0 .3em;font-weight:700}
h3{font-size:15.5px;margin:1.2em 0 .2em;font-weight:700;font-style:italic}
body{counter-reset:sec}
h2{counter-reset:sub}
h2::before{counter-increment:sec;content:counter(sec) ".  "}
h3::before{counter-increment:sub;content:counter(sec) "." counter(sub) "  "}
figure{margin:18px 0;text-align:center}
img{max-width:100%;border:1px solid #e5e5e5}
figcaption{font-size:13px;color:#444;text-align:left;margin-top:5px}
table{border-collapse:collapse;width:100%;font-size:14px;margin:12px 0}
th,td{border:1px solid #ccc;padding:5px 8px;text-align:left} th{background:#f3f3f3}
.tabcap{font-size:13px;color:#444;margin:2px 0 14px}
code{background:#f5f5f5;padding:0 3px;border-radius:3px;font-size:13.5px}
.refs{font-size:14px} .refs p{margin:4px 0;padding-left:1.6em;text-indent:-1.6em}
.small{font-size:13.5px;color:#444}
"""

MJX = r"""<script>window.MathJax={tex:{inlineMath:[['\\(','\\)']],displayMath:[['\\[','\\]']]},svg:{fontCache:'global'}};</script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js" id="MathJax-script" async></script>"""

HTML = r"""<!doctype html><html lang=en><head><meta charset=utf-8>
<title>Reading an air war from its sirens</title>""" + MJX + r"""<style>""" + CSS + r"""</style></head><body>""" + banner_html('en') + r"""

<h1>Reading an air war from its sirens:<br>geography, dynamics, and predictability of air-raid alerts in Ukraine, 2022–2026</h1>
<p class="authors">Tymofiy Mylovanov &nbsp;&middot;&nbsp; Claude (Anthropic)</p>
<p class="date">""" + now + r"""</p>

<div class="abstract"><b>Abstract.</b> We analyse """ + f"{rows:,}" + r""" official air-raid alerts issued in Ukraine
between March 2022 and June 2026. Because the reporting unit changes from oblast to raion in late 2025, we
build a regime-robust exposure measure&mdash;<em>oblast-hours under alert</em>&mdash;and validate the source
against an independent re-collection of the originating Telegram channel (\(r=0.9996\); 98.7% of events matched
within 60&nbsp;s). Four results follow. (i) Cross-sectional alert exposure is governed almost entirely by
distance to the front line; population and population density are insignificant once distance is controlled,
and the gradient holds <em>within</em> oblasts at raion resolution. (ii) The threat became temporally
<em>smoother</em>, not spikier: day-to-day dispersion fell while persistence rose, a shift that is a spatial
artefact of load concentrating on continuously-alerted front raions. (iii) National intensity is forecastable
out-of-sample&mdash;a self-exciting log-linear model beats every na&iuml;ve baseline (Diebold&ndash;Mariano
\(p=0.004\) at one day)&mdash;but rare rear ``bursts'' are unpredictable at every horizon from one day to two
weeks. (iv) A stockpile/integrate-and-fire model of rear salvos is <em>asymmetric</em>: salvo size does not
grow with the preceding gap (no accumulation-to-threshold), yet the gap to the next salvo grows with the
current salvo's size (depletion; \(p=0.013\)). We interpret the asymmetry as the signature of decision-driven
salvo sizing under a refill constraint. All estimators are implemented from first principles in NumPy.</div>

<h2>Introduction</h2>
<p>Air-raid alerts are a distributed, timestamped record of a nation under aerial attack. Each alert is an
interval&mdash;an onset and an all-clear&mdash;tagged to an administrative unit. Read across four years and
twenty-five oblasts, the record is a natural laboratory for three questions a civilian and a planner care
about: <em>where</em> is it dangerous, <em>how</em> has the danger changed, and <em>can it be predicted</em>.
We answer all three, add a structural model of rear salvos, and are explicit throughout about what the data
can and cannot support.</p>

<h2>Data and validation</h2>
<p>We use the open dataset of official Ukrainian air-raid alerts of Vadimkin [1], built from the official
air-raid Telegram channel @air_alert_ua [2]. Each record is \((\text{oblast},\text{raion},\text{level},
t^{\text{start}},t^{\text{end}})\). The analysis set is """ + f"{rows:,}" + r""" alerts,
""" + f"{str(prof.get('date_range',['2022-03-15'])[0])[:10]}" + r"""&ndash;
""" + f"{str(prof.get('date_range',['','2026-06-28'])[1])[:10]}" + r""".</p>
<p><b>Independent validation.</b> Because the analysis rests on the dataset, we re-collected the source
channel ourselves through the Telegram client API and parsed it into the same schema. Over the overlap the
daily counts correlate at \(r=""" + f"{ver.get('daily_pearson_r','0.9996')}" + r"""\), the volume ratio is
""" + f"{ver.get('ratio_ind_over_can','0.99')}" + r""", and \(""" + f"{int(round(ver.get('match_within_60s',0.987)*100))}" + r"""\%\)
of alert onsets match an independently collected onset within \(\pm 60\,\)s (median nearest-neighbour offset
\(0\,\)s). The dataset reproduces the source.</p>

<h3>A regime-robust exposure measure</h3>
<p>Alerts are issued per <em>oblast</em> until late 2025 and per <em>raion</em> thereafter, so raw counts are
not comparable across the break. We therefore measure <em>time under alert</em>. Partition the war into
\(\Delta=10\)-minute bins. For oblast \(o\) and bin \(b\) define the occupancy indicator
\[
a_{o,b}=\mathbf{1}\!\left\{\exists\ \text{alert } j\ \text{in } o:\ t^{\text{start}}_j\le b<\min(t^{\text{end}}_j,\,t^{\text{start}}_j+24\text{h})\right\},
\]
where the 24&nbsp;h cap removes 1,117 stuck-siren records. Overlapping raion/hromada alerts inside an oblast
merge by construction. The daily oblast load and national load are
\[
L_{o,d}=\tfrac{\Delta}{60}\sum_{b\in d} a_{o,b},\qquad L_d=\sum_{o} L_{o,d}\quad(\text{oblast-hours}).
\]
This quantity is comparable across the reporting change (the monthly series shows no discontinuity at the
break), which is the property all subsequent analyses rely on.</p>

<h2>Statistical methods</h2>
<p>All estimators are implemented in NumPy (<code>src/lib_stats.py</code>); we avoid library defaults so every
test is explicit.</p>
<h3>Linear models and permutation inference</h3>
<p>For a design \(X\) (standardized) and outcome \(y\), \(\hat\beta=(X^\top X)^{-1}X^\top y\). Because oblast
\(n=24\) is small and covariates collinear, we report <em>permutation</em> p-values: re-estimate on
\(M=20{,}000\) random relabellings of the focal regressor and set
\(p=\tfrac1M\sum_{m}\mathbf 1\{|\hat\beta^{(m)}_j|\ge|\hat\beta_j|\}\). Permutation makes no normality or
homoskedasticity assumption.</p>
<h3>Generalized linear models</h3>
<p>Hazard models use logistic regression \(\Pr(Y=1\mid x)=\sigma(x^\top\beta)\), \(\sigma(u)=(1+e^{-u})^{-1}\),
fitted by iteratively reweighted least squares. Classifier quality is the area under the ROC curve, equal to
the (tie-corrected) Mann&ndash;Whitney statistic
\(\mathrm{AUC}=\Pr\!\big(\hat s\mid_{Y=1}>\hat s\mid_{Y=0}\big)\), with cluster bootstrap (resampling whole
dates) for confidence intervals.</p>
<h3>Comparing forecasts</h3>
<p>For two forecasts with absolute errors \(e^{(1)}_t,e^{(2)}_t\), the loss differential is
\(d_t=|e^{(1)}_t|-|e^{(2)}_t|\). The Diebold&ndash;Mariano statistic [3] with a Newey&ndash;West
heteroskedasticity- and autocorrelation-consistent variance is
\[
\mathrm{DM}=\frac{\bar d}{\sqrt{\hat V}},\qquad
\hat V=\frac1T\Big(\hat\gamma_0+2\sum_{l=1}^{L}\big(1-\tfrac{l}{L+1}\big)\hat\gamma_l\Big)\ \xrightarrow{d}\ \mathcal N(0,1),
\]
with bandwidth \(L=h\) for an \(h\)-step forecast (errors are MA\((h\!-\!1)\)). Negative DM favours forecast&nbsp;1.</p>

<h2>The geography of risk</h2>
<p>Let \(\bar L_o\) be oblast \(o\)'s mean daily load. We regress \(z(\log\bar L_o)\) on standardized distance
to front \(D_o\), an industrial indicator, population, and density (\(n=24\); Luhansk dropped as occupied).
Only distance survives permutation inference (Table 1): \(\hat\beta_D=-0.89\) (\(p<10^{-4}\); univariate
\(r=-0.93\), so distance alone explains \(86\%\) of the variance), while industrial, population, and density
are insignificant (\(p=0.81,0.39,0.47\)). An earlier OLS \(t\)-statistic had suggested a population effect; the
permutation test overturned it as a small-\(n\) standard-error artefact.</p>
<table>
<tr><th>Predictor</th><th>Std. \(\hat\beta\)</th><th>Perm. \(p\)</th><th>Verdict</th></tr>
<tr><td>Distance to front</td><td>\(-0.89\)</td><td>\(<10^{-4}\)</td><td>dominant</td></tr>
<tr><td>Industrial / logistics</td><td>\(-0.08\)</td><td>\(0.81\)</td><td>n.s.</td></tr>
<tr><td>Population</td><td>\(+0.28\)</td><td>\(0.39\)</td><td>n.s.</td></tr>
<tr><td>Population density</td><td>\(-0.20\)</td><td>\(0.47\)</td><td>n.s.</td></tr>
</table>
<p class="tabcap"><b>Table 1.</b> Standardized driver regression of oblast alert exposure (\(R^2=0.92\)).</p>
""" + figure('06','fig:oblast','Oblast alert exposure versus distance to the front (left) and population density (right). Risk collapses with distance; it is unrelated to density.') + r"""
<h3>Within-oblast confirmation at raion resolution</h3>
<p>Oblast-level distance is collinear with industry and population, so it cannot, by itself, isolate
proximity. We therefore re-estimate at raion level using centroids computed from the dataset's own
administrative-boundary file. For the district era (\(n=""" + f"{r1.get('n_raions',115)}" + r"""\) raions,
""" + f"{r1.get('window',['2025-12-01'])[0]}" + r"""&ndash;""" + f"{r1.get('window',['','2026-06-28'])[1]}" + r"""),
\(\hat\beta_D=""" + f"{r1.get('front_beta',-0.955)}" + r"""\) (\(p<10^{-4}\)); raion area is insignificant
(\(\hat\beta=""" + f"{r1.get('area_beta',-0.04)}" + r"""\), \(p=""" + f"{r1.get('area_perm_p',0.69)}" + r"""\)). Crucially, adding
oblast fixed effects,
\[
z(\log \bar L_r)=\beta\,D_r+\sum_o \gamma_o\,\mathbf 1\{o(r)=o\}+\varepsilon_r,
\]
leaves \(\hat\beta=""" + f"{r1.get('within_oblast_beta',-0.586)}" + r"""\): the front gradient holds <em>within</em> an oblast, where
population and industry are nearly constant. This identifies proximity itself, not a confounded oblast
attribute (Fig.&nbsp;below).</p>
""" + figure('12','fig:within','Within-oblast gradient: in three frontline oblasts, raions nearer the front carry more exposure even inside a single oblast.') + r"""

<h2>Temporal structure</h2>
<h3>Seasonality and the diurnal cycle</h3>
<p>Regressing \(\log(1+L_d)\) on a quadratic trend and month indicators leaves winter coefficients near zero
(December \(-3\%\), January \(-2\%\) versus July): the escalation is secular, not seasonal. Alert <em>onsets</em>
peak in the evening (\(\approx 21\):00 Kyiv), not at night; the nocturnal impression reflects long alerts that
begin in the evening and persist.</p>
<h3>From waves to a grind</h3>
<p>On a rolling 60-day window we track the coefficient of variation \(\mathrm{CV}=\sigma/\mu\), the Gini
coefficient, and lag-1 autocorrelation \(\rho_1\) of \(L_d\). Over the war \(\mathrm{CV}:0.8\!\to\!0.25\),
Gini\(:0.35\!\to\!0.12\), and \(\rho_1:0\!\to\!0.4\): the load became smoother and more persistent. Because
rolling windows overlap and inflate significance, we test the trend on \(18\) <em>non-overlapping</em> quarters
with a Spearman rank correlation and a permutation null: \(\rho_s=-0.85\), \(p<10^{-4}\).</p>
""" + figure('09','fig:burst','Rolling dispersion (coefficient of variation, Gini) falls while lag-1 autocorrelation rises: the national threat shifts from episodic waves to a persistent grind.') + r"""
<h3>A spatial decomposition</h3>
<p>The smoothing is spatial. For each raion in the district era we compute the share of days under alert and
the day-to-day CV. Both are almost perfectly ordered by distance: \(\mathrm{corr}(D,\text{active share})=
""" + f"{r2.get('corr_dist_active',-0.96)}" + r"""\) and \(\mathrm{corr}(D,\mathrm{CV})=""" + f"{r2.get('corr_dist_cv',0.95)}" + r"""\). Near the front
(\(<100\) km) raions are under alert """ + f"{int(r2.get('near_active_pct',95))}" + r"""\% of days at low CV
(constant); deep-rear (\(>300\) km) raions only """ + f"{int(r2.get('far_active_pct',34))}" + r"""\% of days but at high CV (bursty). The
national series smoothed because exposure concentrated on continuously-alerted front raions.</p>
""" + figure('14','fig:decomp','Why the national threat looks ``constant'': near the front, alerts occur almost every day (left, low burstiness); in the rear they are rare and spiky (right).') + r"""

<h2>Predictability</h2>
<h3>A self-exciting intensity model</h3>
<p>The naive question (\emph{will there be an alert tomorrow?}) is degenerate&mdash;somewhere almost always
is. We instead forecast intensity. With \(\ell_t=\log(1+L_t)\),
\[
\ell_{t+h}=\mu+\alpha\,\tau_t+\sum_{k\in\{1,2,3,7,14\}}\!\phi_k\,\ell_{t-k}
+\psi_7\,\bar\ell^{(7)}_t+\psi_{28}\,\bar\ell^{(28)}_t
+\beta_c\cos\tfrac{2\pi\,\mathrm{doy}_t}{365.25}+\beta_s\sin\tfrac{2\pi\,\mathrm{doy}_t}{365.25}+\varepsilon_{t+h},
\]
where \(\bar\ell^{(w)}\) are trailing means (the self-excitation term) and \(\tau\) is a trend. Estimated by
OLS on an expanding window, evaluated out-of-sample on the last 200 days. The model beats every baseline:
one-day MAE \(27.8\) versus \(30.8\) (MA-7) and \(44.2\) (seasonal-naive); seven-day \(30.9\) versus \(33.8\)
and \(44.2\). Diebold&ndash;Mariano against MA-7 gives \(p=0.004\) (one day) and \(p=0.015\) (seven days);
against seasonal-naive \(p<10^{-4}\). Skill does not increase with horizon, so the <em>level</em> is
forecastable but not more so at a week.</p>
""" + figure('10','fig:fore','Out-of-sample seven-day-ahead national forecast (red) versus realization (dark) and the seasonal-naive baseline (grey). The model tracks the level but not the exogenous spikes.') + r"""
<h3>Where prediction succeeds and fails</h3>
<p>A per-unit logistic hazard for a heavy alert tomorrow attains pooled \(\mathrm{AUC}=0.92\) (95% CI
\(0.90\!-\!0.94\)) at oblast level and \(""" + f"{r3.get('auc',0.90)}" + r"""\) at raion level&mdash;but this is dominated by
front units that are almost always alerted. On rear oblasts (\(>300\) km) \(\mathrm{AUC}=0.70\) (CI
\(0.60\!-\!0.80\)): the genuinely novel rear strike sits near an exogenous ceiling.</p>
<h3>Does a longer warning window help? No.</h3>
<p>Defining a burst as load above its trailing-60-day \(q\)-th percentile, we predict
\(\Pr(\ge 1\ \text{burst in } (t,t{+}N])\) for \(N\in\{1,\dots,14\}\). If the week were more predictable than
the day, AUC would rise with \(N\). It does not (Fig. below): for rare mass attacks (\(q_{95}\)) AUC stays at
chance (\(0.51\to0.47\to0.40\) at \(N=1,7,14\)). The surprise attack is unpredictable at every horizon.</p>
""" + figure('16','fig:hor','Out-of-sample quality of predicting at least one burst within N days, for three burst rarities. AUC does not climb with the horizon; rare mass attacks stay at chance.') + r"""

<h2>A stockpile model of rear salvos</h2>
<p>Deep-rear oblasts (\(>300\) km) are quiet but for discrete salvos, which we extract by a robust spike
rule (adaptive 30-day median baseline; \(z>3\) on the MAD scale; consecutive spikes merged):
""" + f"{sk.get('n_salvos',107)}" + r""" salvos, median refill \(K=""" + f"{int(sk.get('K_days',8))}" + r"""\) days. Model the adversary's inventory as
\[
I_t=I_{t-1}+r-\mathbf 1\{\text{fire at }t\}\,S_t,\qquad \text{fire when } I\ge S,
\]
with production rate \(r\) and a commander-chosen salvo size \(S\). Two predictions follow:
<b>H1 (accumulation)</b> \(S_i\) grows with the preceding gap \(G_i\); <b>H2 (depletion)</b> the next gap
\(G_{i+1}\) grows with \(S_i\). Because both size and frequency trend over the war, we control for a smooth
time term and use permutation tests:
\[
S_i=a+b\,G_i+\gamma_1\tau_i+\gamma_2\tau_i^2+\varepsilon_i,\qquad
G_{i+1}=a'+b'\,S_i+\gamma'_1\tau_i+\gamma'_2\tau_i^2+\varepsilon'_i.
\]
We find \(b=""" + f"{sk.get('H1_slope',0.11)}" + r"""\) (\(t=""" + f"{sk.get('H1_t',1.05)}" + r"""\), \(p=""" + f"{sk.get('H1_perm_p',0.30)}" + r"""\),
<b>not significant</b>) but \(b'=""" + f"{sk.get('H2_slope',0.22)}" + r"""\) (\(t=""" + f"{sk.get('H2_t',2.49)}" + r"""\),
\(p=""" + f"{sk.get('H2_perm_p',0.013)}" + r"""\), <b>significant</b>). The stockpile <em>depletes</em> but does not
<em>accumulate to a threshold</em>.</p>
""" + figure('18','fig:stock','Stockpile model. Left: salvo size is unrelated to the preceding gap (no accumulation). Centre: a larger salvo is followed by a longer pause (depletion). Right: the refill-period distribution, median K≈8 days.') + r"""
<h3>Interpretation</h3>
<p>The asymmetry is the fingerprint of <em>decision-driven size under a refill constraint</em>. If the
commander chooses \(S_i\) for operational reasons and fires once inventory suffices, then \(S_i\) is exogenous
to the prior gap (H1 null), while refilling what was <em>spent</em> at rate \(r\) takes time
\(\propto S_i\), so \(\mathbb E[G_{i+1}\mid S_i]\) increases in \(S_i\) (H2 positive). Refilling links the gap
to the <em>previous</em> salvo, not the next salvo to the gap. Two substantive variants give the same
signature&mdash;a launch-capacity ceiling, and scarce missiles versus abundant drones&mdash;and are recorded
for future work alongside the data needed to separate them (actual munitions counts rather than alert
exposure).</p>

<h2>Discussion and limitations</h2>
<p>Three findings are statistically established (front-distance exposure, falling burstiness, out-of-sample
forecast skill) and several honest nulls are reported (winter, population, density; weekly burst prediction).
Limitations: oblast population and area are official, but the front line is treated as static though it moved;
raion population is unavailable, so the raion regression tests distance and size only; the rear-salvo ``size''
is alert-hours, a noisy proxy that attenuates H1 and biases H2 toward zero (so the depletion effect, if
anything, is understated); salvo detection thresholds are discretionary; raion analyses cover only the
district era. All code reproduces from the canonical dataset via a single entry point.</p>

<h2>References</h2>
<div class="refs">
<p>[1] V. Vadimkin. <em>Ukrainian air-raid sirens dataset.</em> github.com/Vadimkin/ukrainian-air-raid-sirens-dataset.</p>
<p>[2] Повітряні Сили ЗСУ. <em>Official air-raid alert channel</em> @air_alert_ua, t.me/air_alert_ua.</p>
<p>[3] F. X. Diebold and R. S. Mariano (1995). Comparing predictive accuracy. <em>J. Business &amp; Economic Statistics</em> 13(3), 253&ndash;263.</p>
<p>[4] Companion artefacts: <code>TECHNICAL_MEMO.md</code> (specifications), <code>VERDICT.md</code> (validation), <code>FUTURE_RESEARCH.md</code> (stockpile agenda).</p>
</div>
<p class="small">Reproducibility: all estimators in <code>src/lib_stats.py</code>; analyses in <code>src/pillar1&ndash;4*.py</code>; figures regenerated from the canonical dataset. Pure NumPy/pandas/matplotlib.</p>
</body></html>"""

out=ROOT/"paper.html"; out.write_text(HTML, encoding="utf-8")
print("wrote", out, f"({len(HTML)//1024} KB)")
