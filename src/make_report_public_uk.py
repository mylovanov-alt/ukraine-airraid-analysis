#!/usr/bin/env python3
"""Public-facing Ukrainian report (report_public_uk.html). Plain language, general
audience, Tymofiy's voice. No statistical jargon; every figure gets a plain
"Що на картинці". Honest about scope (national 4-year vs raion recent)."""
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
def figure(num,cap,read):
    s=img(num)
    if not s: return ""
    return (f'<figure><img src="{s}"><figcaption>{cap}</figcaption></figure>'
            f'<p class="explain"><b>Що на картинці.</b> {read}</p>')

prof=J("profile_summary.json"); r2=J("pillar2_raion_summary.json"); sk=J("stockpile_summary.json")
fx=J("forecast_examples.json"); ex=fx.get("examples",{}); hev=ex.get("heavy",{}); mis=ex.get("miss",{}); typ=fx.get("avg_regions_typical",7.0)
rows=prof.get("rows_used",274967); rows_uk=f"{rows:,}".replace(",", " ")
now=datetime.datetime.now().strftime("%d.%m.%Y")
AUTHORS="Тимофій Миловано́в і Claude (Anthropic)"
near=int(r2.get("near_active_pct",95)); far=int(r2.get("far_active_pct",34)); Kd=int(sk.get("K_days",8))
def d_uk(s):
    try:
        y,mo,da=s.split("-"); mn=["січня","лютого","березня","квітня","травня","червня","липня","серпня","вересня","жовтня","листопада","грудня"][int(mo)-1]
        return f"{int(da)} {mn} {y}"
    except Exception: return s

CSS="""
:root{color-scheme:light}
body{font:17px/1.65 Georgia,serif;max-width:760px;margin:40px auto;padding:0 20px;color:#1b1b1b;background:#fff}
h1{font-size:30px;line-height:1.18;margin:.1em 0;font-family:-apple-system,Segoe UI,Roboto,Arial}
h2{font-size:22px;margin:1.8em 0 .3em;font-family:-apple-system,Segoe UI,Roboto,Arial}
.sub{color:#666;font-size:16px;font-family:-apple-system,Segoe UI,Roboto,Arial}
.byline{color:#444;font-size:15px;font-family:-apple-system,Segoe UI,Roboto,Arial;margin:.2em 0 1em}
.lead{font-size:19px;line-height:1.5}
figure{margin:20px 0 6px;text-align:center} img{max-width:100%;border:1px solid #eaeaea;border-radius:6px}
figcaption{color:#666;font-size:14px;margin-top:6px;font-family:-apple-system,Segoe UI,Roboto,Arial}
.explain{font-size:15.5px;color:#333;background:#f6f8fa;border-radius:8px;padding:8px 14px;margin:6px 0 18px}
.big{background:#fff5f5;border:1px solid #f1c9c9;border-radius:10px;padding:14px 18px;margin:16px 0;font-size:18px}
.src{background:#f7f7f5;border-left:3px solid #999;padding:12px 16px;font-size:15px;color:#444;margin:14px 0}
.method{background:#f7f7f5;border-left:3px solid #999;padding:12px 16px;font-size:15px;color:#444}
.foot{color:#888;font-size:13px;margin-top:40px;border-top:1px solid #eee;padding-top:10px;font-family:-apple-system,Segoe UI,Roboto,Arial}
b.hl{color:#c0392b}
"""

HTML=f"""<!doctype html><html lang=uk><head><meta charset=utf-8>
<title>Тиждень можна передбачити. Наліт — ні.</title><style>{CSS}</style></head><body>
{banner_html('uk')}

<h1>Тиждень можна передбачити. Наліт — ні.</h1>
<p class="sub">Що {rows_uk} повітряних тривог за 2022–2026 роки кажуть про те, де небезпечно, як змінилася
загроза і що з неї можна передбачити</p>
<p class="byline">Автори: {AUTHORS} · {now}</p>

<p class="lead">Ми зібрали всі офіційні повітряні тривоги за чотири роки й подивилися, що вони показують:
де в Україні небезпечніше, як змінилася загроза і — найголовніше — що з неї можна передбачити наперед,
а що ні.</p>

<div class="src"><b>Звідки дані.</b> Ми взяли відкритий набір усіх повітряних тривог —
<a href="https://github.com/Vadimkin/ukrainian-air-raid-sirens-dataset">github.com/Vadimkin/ukrainian-air-raid-sirens-dataset</a>.
Його збирають з офіційного телеграм-каналу повітряних тривог
<a href="https://t.me/air_alert_ua">@air_alert_ua</a>, який оголошує початок і відбій тривоги по областях
і районах. Ми окремо завантажили цей канал самі й звірили — дані збіглися майже повністю.</div>

<h2>1. Найнебезпечніше — біля фронту. І майже тільки це.</h2>
<p>Ми перевірили чотири можливі причини небезпеки: близькість до фронту, великі заводи й логістику,
кількість людей і густоту населення. Вирішує лише одне — <b class="hl">відстань до фронту</b>. Густота
населення не впливає зовсім: у щільно заселеному Києві тривог менше, ніж у прифронтових областях.
Кількість людей теж не визначає небезпеку. Це не випадковий збіг — ми перевірили це окремим тестом.</p>
{figure('11','Кожна точка — район; що далі від фронту, то менше годин під тривогою.',
        'Райони ліворуч (біля фронту) проводять під тривогою по 15 і більше годин на добу; за кількасот кілометрів від фронту це майже нуль. Чорна лінія — типовий район на кожній відстані.')}
<div class="big">Найнебезпечніші області: <b>Дніпропетровська, Донецька, Харківська, Сумська,
Запорізька</b>. Цей перелік не змінюється з 2022 року — змінюється лише розрив: він зростає.</div>

<h2>2. Загроза стала рівним фоном — але по-різному, залежно від місця.</h2>
<p>Спершу повітряна загроза йшла хвилями: сильний удар — потім затишшя. Тепер це майже безперервний
тиск. Але наскільки «постійний» — залежить від того, де ви.</p>
{figure('14','Ліворуч — у скільки відсотків днів у районі взагалі була тривога; праворуч — наскільки рвучко змінюється навантаження день у день. Усе проти відстані до фронту.',
        f'Біля фронту тривога буває майже щодня (близько <b>{near}%</b> днів) і тримається рівно. У глибокому тилу тривоги рідкі (близько <b>{far}%</b> днів), зате приходять раптовими сплесками. Тобто фронт живе під <b>постійним</b> тиском, а тил — <b>рідкими різкими</b> ударами.')}
<p>Саме тому загальна картина виглядає «постійною»: більшість усього часу під тривогою припадає на
прифронтові райони, де вона майже не стихає.</p>

<h2>3. Що можна передбачити, а що ні.</h2>
<p>Питання «чи буде тривога завтра» сенсу не має — десь вона є майже завжди. Але загальний рівень напруги
на завтра й на наступний тиждень оцінити можна: наша модель робить це точніше за прості підрахунки. Щоб
було наочно: у нинішній період будь-якої миті під тривогою перебуває в середньому близько <b>{typ}</b>
областей одночасно.</p>
<ul>
<li><b>{d_uk(hev.get('date',''))}</b> — модель передбачила близько <b>{hev.get('pred_regions','8')}</b>
областей під тривогою, і стільки й було. Звичайний напружений день вона вгадує добре.</li>
<li><b>{d_uk(mis.get('date',''))}</b> — стався раптовий масований удар, одночасно під тривогою було близько
<b>{mis.get('actual_regions','14')}</b> областей. Модель цього не передбачила (чекала ~{mis.get('pred_regions','7')}):
такі удари залежать від рішення ворога, а не від того, що було напередодні.</li>
</ul>
{figure('10','Темна лінія — як було насправді; червона — прогноз на тиждень уперед; сіра — проста оцінка.',
        'Червона лінія тримається близько до темної на спокійніших ділянках, але не дострибує до різких піків — саме тих раптових ударів, яких передбачити не можна.')}
<p>Ми навіть спробували передбачати не точний день, а чи буде раптовий удар <b>протягом тижня</b>. Не
виходить теж: раптовий масований наліт не можна вгадати ні на день, ні на тиждень наперед.</p>
<p><b>Що це означає на практиці.</b> Прогноз не замінить сирену й не скаже, коли саме прилетить у вашому
місті. Але він показує, чи найближчий тиждень буде приблизно як звичайно, чи напруженіший — і це вже
корисно, щоб планувати. За сигналом тривоги — завжди в укриття.</p>

<h2>4. Чи є ритм в ударах по тилу?</h2>
<p>Ми перевірили природне припущення: ворог накопичує ракети й дрони, а потім б'є по тилу. Якби це був
простий цикл «накопичив — вистрілив усе», справдилися б дві речі: чекав довше — вдарив сильніше; а після
великого удару — довша пауза на поповнення. За чотири роки ми знайшли близько сотні таких ударів по тилу,
типово приблизно за <b>{Kd} днів</b> один від одного.</p>
{figure('17','Навантаження в глибокому тилу за чотири роки; червоні точки — виявлені удари.',
        'Тил здебільшого тихий, із різкими окремими сплесками — кожна червона точка це один удар. Саме така «рідкість» дає змогу вивчати їхній ритм.')}
<p>{F['stockpile_summary_uk']}
<span style="color:#888">(Тут ми міряємо тривоги, а не самі ракети, тож це радше підказка для дальшого
дослідження, ніж остаточний висновок.)</span></p>

<h2>Що з цього випливає</h2>
<p class="lead">Небезпека — це відстань до фронту, а не кількість людей поряд. Війна в небі стала рівним
постійним тиском — найсильнішим біля фронту, а в тилу це рідкі різкі удари. Найближчі день-тиждень можна
планувати; раптовість лишається раптовістю.</p>

<div class="method">
<b>Як ми рахували.</b> Щоб порівнювати роки чесно (восени 2025 тривоги почали оголошувати дрібніше — по
районах, а не по областях), ми міряли не кількість тривог, а <b>скільки годин область чи район провели під
тривогою</b>. Детальні перевірки й формули — в окремому технічному звіті.
</div>

<p class="foot">Автори: {AUTHORS}. Згенеровано кодом. Технічний звіт із усіма перевірками — окремий файл.</p>
</body></html>"""

out=ROOT/"report_public_uk.html"; out.write_text(HTML, encoding="utf-8")
print("wrote", out, f"({len(HTML)//1024} KB)")
