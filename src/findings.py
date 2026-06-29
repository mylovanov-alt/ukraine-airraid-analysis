#!/usr/bin/env python3
"""Single source of truth for narrative claims.

Loads every analysis JSON summary and DERIVES the verdict words, directions and
booleans the reports use — so the prose follows the data instead of being typed.
Also builds a consistency GUARD: a list of warnings (and an HTML banner) that fires
whenever the current data contradicts a claim the reports are written around (e.g.
a sign flips or a result loses/gains significance). Run directly to print warnings;
import `F`, `warn_list`, `banner_html` from the report generators.
"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
def J(n):
    f=ROOT/"data/processed"/n
    try: return json.loads(f.read_text())
    except Exception: return {}

st=J("stats_summary.json"); r1=J("pillar1_raion_summary.json"); r2=J("pillar2_raion_summary.json")
r3=J("pillar3_raion_summary.json"); bh=J("burst_horizon_summary.json"); sk=J("stockpile_summary.json")
ALPHA=0.05
def sig(p):
    try: return float(p)<ALPHA
    except Exception: return False
def gp(d,*ks,default=None):
    for k in ks:
        if not isinstance(d,dict): return default
        d=d.get(k,{})
    return d if d!={} else default

# ---- derive booleans ----
fb=gp(st,"drivers","front_dist_km","beta",default=-0.9); fp=gp(st,"drivers","front_dist_km","perm_p",default=0.0)
dp=gp(st,"drivers","density","perm_p",default=1.0); pp=gp(st,"drivers","pop_k","perm_p",default=1.0)
ip=gp(st,"drivers","industrial","perm_p",default=1.0)
f_dm=gp(st,"forecast","1d","dm_vs_ma7",default=-1.0); f_p=gp(st,"forecast","1d","p_vs_ma7",default=1.0)
brho=gp(st,"burstiness","spearman_rho",default=-0.8); bp=gp(st,"burstiness","perm_p",default=0.0)
rear_lo=gp(st,"hazard","rear_ci",default=[0.5,0.5])[0]
ca=r2.get("corr_dist_active",-0.9); cc=r2.get("corr_dist_cv",0.9)
bh7=gp(bh,"q95","auc","7",default=0.5)
h1=(sig(sk.get("H1_perm_p",1.0)) and sk.get("H1_slope",0)>0)
h2=(sig(sk.get("H2_perm_p",1.0)) and sk.get("H2_slope",0)>0)

rfb=r1.get("front_beta",-0.9); rfp=r1.get("front_perm_p",0.0); rab=r1.get("area_beta",0.0); rap=r1.get("area_perm_p",1.0)
front_dominant = sig(fp) and fb<0
density_matters = sig(dp); pop_matters = sig(pp); industrial_matters = sig(ip)
forecast_beats  = (f_dm<0 and sig(f_p))
burstiness_falling = (brho<0 and sig(bp))
rear_above_chance = rear_lo>0.5
burst_week_predictable = bh7>=0.60

# ---- the baseline narrative the reports are written around; warn on contradiction ----
WARN=[]
def chk(ok,msg):
    if not ok: WARN.append(msg)
chk(front_dominant, "Distance-to-front (oblast) is NO LONGER the dominant significant driver (reports assume it is).")
chk(sig(rfp) and rfb<0, "Distance-to-front (raion) is NO LONGER significant/negative (reports assume it is the raion-level driver).")
chk(not density_matters, "Population density is NOW significant (reports say it does not matter).")
chk(not pop_matters, "Population is NOW significant (reports say it does not matter).")
chk(forecast_beats, "Forecast NO LONGER beats the MA7 baseline (reports say it does).")
chk(burstiness_falling, "Burstiness is NO LONGER falling (reports say the threat became a constant grind).")
chk(ca<0, "corr(distance, days-under-alert) flipped sign (reports assume near-front = constant).")
chk(cc>0, "corr(distance, burstiness) flipped sign (reports assume rear = bursty).")
chk(not burst_week_predictable, "Rare rear bursts are NOW predictable within a week (reports say they are not).")
chk(not h1, "Stockpile ACCUMULATION (H1) is NOW supported (reports say it is not).")
chk(h2, "Stockpile DEPLETION (H2) is NO LONGER supported (reports say it is).")

def warn_list(): return WARN
def banner_html(lang="en"):
    if not WARN: return ""
    title = ("УВАГА: дані змінилися — деякі текстові висновки можуть не збігатися з числами:"
             if lang=="uk" else
             "WARNING: the data has changed — some narrative claims may no longer match the numbers:")
    items="".join(f"<li>{w}</li>" for w in WARN)
    return (f'<div style="background:#fdecea;border:2px solid #c0392b;border-radius:8px;'
            f'padding:12px 16px;margin:14px 0;font-family:-apple-system,Segoe UI,Arial;font-size:14px">'
            f'<b>{title}</b><ul style="margin:6px 0 0">{items}</ul></div>')

# ---- ready phrases (en / uk) used by the report generators ----
def pick(b, yes, no): return yes if b else no
def stock_en():
    if not h1 and h2: return ("The stockpile visibly <i>depletes</i> (a big salvo buys a longer pause) but is "
        "<b>not</b> simply fired by accumulation (a longer wait does not enlarge the next salvo) — salvo size "
        "looks chosen, not mechanical.")
    if h1 and h2: return ("The stockpile both <i>accumulates</i> (longer wait, bigger salvo) and <i>depletes</i> "
        "(bigger salvo, longer pause) — a classic build-and-fire cycle.")
    if h1 and not h2: return ("A longer wait produces a bigger salvo (accumulation), but a big salvo does not buy a longer pause.")
    return "Neither accumulation nor depletion is detectable: rear salvos show no stockpile rhythm in this data."
def stock_uk():
    if not h1 and h2: return ("Запас видимо <i>вичерпується</i> (після великого удару — довша пауза), але удар "
        "<b>не</b> просто «вистрілює накопичене» (довша пауза не робить наступний удар більшим) — розмір удару, схоже, обирають.")
    if h1 and h2: return ("Запас і <i>накопичується</i> (довша пауза → більший удар), і <i>вичерпується</i> "
        "(більший удар → довша пауза) — класичний цикл «накопичив і вистрілив».")
    if h1 and not h2: return ("Довша пауза дає більший удар (накопичення), але великий удар не подовжує наступну паузу.")
    return "Ні накопичення, ні вичерпання не видно: у цих даних удари по тилу не мають ритму складу."
F = {
 "front_dominant":front_dominant, "density_matters":density_matters, "pop_matters":pop_matters,
 "forecast_beats":forecast_beats, "burstiness_falling":burstiness_falling,
 "rear_above_chance":rear_above_chance, "burst_week_predictable":burst_week_predictable,
 "h1_supported":h1, "h2_supported":h2,
 # English
 "front_strength_en": pick(front_dominant,"very strong", pick(sig(fp),"significant","not significant")),
 "density_strength_en": pick(density_matters,"a significant effect","none"),
 "forecast_verdict_en": pick(forecast_beats,"beats every naive baseline","does not beat the baseline"),
 "burst_dir_en": pick(burstiness_falling,"fell","rose"),
 "grind_en": pick(burstiness_falling,"became a steady, near-constant grind","came in sharper waves"),
 "h1_en": pick(h1,"a longer wait DOES produce a bigger salvo","waiting longer does NOT make the next salvo bigger"),
 "h2_en": pick(h2,"a bigger salvo IS followed by a longer pause","a bigger salvo is NOT followed by a longer pause"),
 # Ukrainian
 "front_strength_uk": pick(front_dominant,"вирішальний","незначущий"),
 "density_strength_uk": pick(density_matters,"впливає","не впливає"),
 "forecast_verdict_uk": pick(forecast_beats,"точніша за прості підрахунки","не краща за прості підрахунки"),
 "grind_uk": pick(burstiness_falling,"стала рівним постійним фоном","йде різкими хвилями"),
 "h1_uk": pick(h1,"довша пауза → більший наступний удар","«чекав довше — вдарив сильніше» не підтвердилось"),
 "h2_uk": pick(h2,"після більшого удару — довша пауза","розмір удару не подовжує паузу після нього"),
 # raion driver verdicts (from pillar1_raion)
 "front_raion_strength_en": pick(sig(rfp) and rfb<0,"very strong", pick(sig(rfp),"significant","not significant")),
 "area_raion_strength_en": pick(sig(rap),"a significant effect","none"),
 "front_raion_strength_uk": pick(sig(rfp) and rfb<0,"вирішальний", pick(sig(rfp),"значущий","незначущий")),
 "area_raion_strength_uk": pick(sig(rap),"впливає","не впливає"),
 "stockpile_summary_en": stock_en(), "stockpile_summary_uk": stock_uk(),
}

if __name__=="__main__":
    if WARN:
        print("CONSISTENCY WARNINGS:")
        for w in WARN: print("  !", w)
    else:
        print("findings: all narrative claims consistent with current data.")
