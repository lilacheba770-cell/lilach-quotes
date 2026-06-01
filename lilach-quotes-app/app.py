#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
מחולל הצעות מחיר – לילך בן אהרון
Flask server + WeasyPrint PDF generation
"""
from flask import Flask, request, send_file, jsonify
from flask_cors import CORS
import json, os, tempfile, base64
from weasyprint import HTML
from weasyprint.text.fonts import FontConfiguration

app = Flask(__name__)
CORS(app)  # מאפשר בקשות מהדפדפן

# ── Colors ──────────────────────────────────────────────
NAVY   = '#1a2340'
NAVY2  = '#22305a'
MINT   = '#4db89e'
MINT_L = '#e2f5ef'
WARM   = '#f3f1ec'
GRAY   = '#6b7280'
LGRAY  = '#f5f5f3'

# ── Load logo SVG ────────────────────────────────────────
LOGO_PATH = os.path.join(os.path.dirname(__file__), 'logo.svg')
if os.path.exists(LOGO_PATH):
    with open(LOGO_PATH, 'rb') as f:
        LOGO_B64 = 'data:image/svg+xml;base64,' + base64.b64encode(f.read()).decode()
else:
    LOGO_B64 = ''

# ── Load fonts ───────────────────────────────────────────
def load_font_b64(path):
    if os.path.exists(path):
        with open(path, 'rb') as f:
            return base64.b64encode(f.read()).decode()
    return ''

FONT_DIR = os.path.join(os.path.dirname(__file__), 'fonts')

FONT_CSS = ''
font_files = {
    100: 'Talent_FS-Thin.woff',
    400: 'Talent_FS-Regular.woff',
    600: 'Talent_FS-Demibold.woff2',
    900: 'Talent_FS-Black.woff2',
}
for weight, fname in font_files.items():
    fpath = os.path.join(FONT_DIR, fname)
    if os.path.exists(fpath):
        fmt = 'woff2' if fname.endswith('.woff2') else 'woff'
        mime = 'font/woff2' if fmt == 'woff2' else 'font/woff'
        b64 = load_font_b64(fpath)
        FONT_CSS += f"""@font-face {{
  font-family: 'TalentFS';
  src: url('data:{mime};base64,{b64}') format('{fmt}');
  font-weight: {weight};
}}\n"""

# ── Helpers ──────────────────────────────────────────────
def fmt(v):
    try: return '₪{:,}'.format(int(float(v or 0)))
    except: return str(v) if v else '—'

def final_price(price, discount, vat=False):
    try:
        p = float(price or 0)
        d = float(discount or 0)
        f = max(0, p - d)
        return f * 1.18 if vat else f
    except: return 0

# ── PDF HTML builder ─────────────────────────────────────
def build_html(D):
    vat      = D.get('vat', False)
    is_dual  = D.get('type') == 'dual'
    cat_name = {'web':'אתרים','brand':'מיתוג ועיצוב','mktg':'שיווק וקמפיינים'}.get(D.get('cat',''),'')
    type_name= 'הצעת מחיר דו-אלטרנטיבית' if is_dual else 'הצעת מחיר'
    vat_note = '(כולל מע"מ)' if vat else '(לפני מע"מ)'

    b_final = final_price(D.get('b_price'), D.get('b_discount'), vat)
    a_final = final_price(D.get('a_price'), D.get('a_discount'), vat)
    s_final = final_price(D.get('s_price'), D.get('s_discount'), vat)

    # Options table
    if is_dual:
        options_html = f'''
        <div class="sec-label">השוואת המסלולים</div>
        <table class="opt-table">
          <thead><tr>
            <th class="th-lbl"></th>
            <th class="th-b">אפשרות ב׳ · מומלצת ⭐</th>
            <th class="th-a">אפשרות א׳ · בסיסי</th>
          </tr></thead>
          <tbody>
            <tr><td class="td-lbl">מה כלול</td><td class="td-b">{D.get("b_desc","—")}</td><td class="td-a">{D.get("a_desc","—")}</td></tr>
            <tr><td class="td-lbl">לוח זמנים</td><td class="td-b">{D.get("b_time","—")}</td><td class="td-a">{D.get("a_time","—")}</td></tr>
            <tr><td class="td-lbl">תיקונים</td><td class="td-b">{D.get("b_revisions","—")}</td><td class="td-a">{D.get("a_revisions","—")}</td></tr>
            <tr><td class="td-lbl">מחיר רגיל</td><td class="td-b">{fmt(D.get("b_price"))}</td><td class="td-a">{fmt(D.get("a_price"))}</td></tr>
            <tr><td class="td-lbl">הנחה</td>
              <td class="td-b" style="color:{MINT};font-weight:600">{"✓ "+fmt(D.get("b_discount")) if D.get("b_discount") else "—"}</td>
              <td class="td-a" style="color:#bbb">{"✓ "+fmt(D.get("a_discount")) if D.get("a_discount") else "—"}</td></tr>
            <tr><td class="td-lbl">בונוס</td>
              <td class="td-b" style="color:{MINT};font-weight:600">{D.get("b_bonus") or "—"}</td>
              <td class="td-a" style="color:#bbb">{D.get("a_bonus") or "—"}</td></tr>
            <tr class="tr-total">
              <td class="td-tot-lbl">סה"כ לתשלום {vat_note}</td>
              <td class="td-tot-b">₪{int(b_final):,}</td>
              <td class="td-tot-a">₪{int(a_final):,}</td>
            </tr>
          </tbody>
        </table>
        <div class="choice-row">
          <div class="choice-b">☐ &nbsp; אפשרות ב׳ – מומלצת &nbsp;·&nbsp; ₪{int(b_final):,}</div>
          <div class="choice-a">☐ &nbsp; אפשרות א׳ – בסיסי &nbsp;·&nbsp; ₪{int(a_final):,}</div>
        </div>'''
    else:
        options_html = f'''
        <div class="sec-label">פירוט השירות</div>
        <table class="opt-table">
          <thead><tr><th class="th-lbl">פרט</th><th class="th-b" colspan="2">פירוט</th></tr></thead>
          <tbody>
            <tr><td class="td-lbl">מה כלול</td><td class="td-b" colspan="2">{D.get("s_desc","—")}</td></tr>
            <tr><td class="td-lbl">לוח זמנים</td><td class="td-b" colspan="2">{D.get("s_time","—")}</td></tr>
            <tr><td class="td-lbl">תיקונים</td><td class="td-b" colspan="2">{D.get("s_revisions","—")}</td></tr>
            <tr class="tr-total">
              <td class="td-tot-lbl">סה"כ {vat_note}</td>
              <td class="td-tot-b" colspan="2">₪{int(s_final):,}</td>
            </tr>
          </tbody>
        </table>'''

    note_html = f'<div class="client-note">{D["note"]}</div>' if D.get("note") else ""

    process_steps = [
        'הגשת הסכם זה והצעת מחיר ואישורה ע"י הלקוח ותשלום מקדמה של 50%',
        'פגישת אפיון פרונטלית או בזום להבנת ודיוק הצרכים של העסק',
        'אפיון האתר – בניית מפת האתר הראשונית, צבעי מיתוג, סיווג האתר',
        'עיצוב דף הבית ואישורו ע"י הלקוח',
        'עיצוב ופיתוח האתר בפלטפורמת וורדפרס',
        'העברת יתרת התשלום ועלייה לאוויר של האתר',
        'הדרכה מפורטת ללקוח לגבי האתר ודרכי הפעולה הבאים',
    ]
    timeline = [
        'אפיון ועיצוב דף הבית – 10 ימי עבודה',
        'התקנת תשתית של דומיין ואחסון ותוספים, עיצוב ופיתוח דף הבית – 10 ימי עבודה',
        'עיצוב ופיתוח כל שאר עמודי האתר – 10 ימי עבודה',
        'באתרי חנות: הקמת אתר חנות והוספת המוצרים – 10 ימי עבודה נוספים',
        'הלו"ז יהיה בכפוף להעברת כל החומרים ע"י הלקוח לפני תחילת העבודה',
        'כל עיכוב מצד הלקוח יגרור עיכובים נוספים בלו"ז הפרויקט',
    ]
    required = [
        'פרטי גישה לאחסון',
        'קובצי מיתוג מלאים',
        'גישה למאגר תמונות / סרטונים / טקסטים של המותג',
        'באתר חנות: טבלת מוצרים עם קטגוריות וקבצי מדיה',
    ]
    rules = [
        'סטודיו לילך בן אהרון יבצע את העבודה על הצד הטוב ביותר על פי שיקול דעת מקצועי, ויעשה כמיטב יכולתו כדי למקסם את הפוטנציאל מהפרויקט.',
        'זמני המענה במשרד בימים א\'–ה\' בין השעות 9:00 עד 15:00.',
        'כל תוספי הפרימיום בתשלום שהאתר כולל ונרכשו ע"י לילך בן אהרון, רשומים ברישיון ע"ש סטודיו לילך בן אהרון.',
        'הפרויקט כולל עיצוב ופיתוח במסגרת יכולות וורדפרס + אלמנטור. מערכות מיוחדות יתומחרו בנפרד.',
        'לסטודיו לילך בן אהרון שמורה הזכות המלאה להציג את הפרויקט בפורטפוליו באתר הסטודיו.',
        'בכל דף בתחתית האתר יופיע בקטן הלוגו של לילך בן אהרון עם קישור לאתר הסטודיו.',
        'שיתוף פעולה מצד הלקוח – הלקוח יהיה שותף מלא וזמין בעת הצורך.',
        '"סבב תיקונים" – לעיצוב בפיגמה 2 סבבי תיקונים, בפיתוח 2 סבבי תיקונים. כל סבב נוסף: 150 ₪.',
        'הפסקת העבודה תחייב את המזמין בתשלום בגין חלקה היחסי של העבודה שבוצעה.',
        'תוספות ושינויים לאחר אישור העיצוב יגרמו לשינוי לוח הזמנים ולתוספת במחיר.',
        'הלקוח יודע ומבין שאין הסטודיו אחראי לתחזוקת האתר לאחר סיומו.',
        'העבודה תחל רק לאחר קבלת מסמך זה חתום והעברת סכום המקדמה.',
        'העלאת האתר לאוויר תתבצע רק לאחר העברת התשלום המלא.',
        'הצעת המחיר הינה בש"ח לפני מע"מ, ותקפה ל-8 ימי עסקים מיום שליחתה.',
        'הלקוח מתחייב להשתמש בתוצרי הפרויקט באופן חוקי בלבד, בכפוף לחוקי הנגישות.',
        'על האתר יותקן תוסף נגישות בסיסי. דרישות נגישות מעבר לתוסף לא כלולות במחיר.',
        'במסגרת הקמת האתר יתווסף עמוד "הצהרת נגישות" (חובת הבדיקה – על הלקוח).',
        'במסגרת הקמת אתר חנות יתווסף עמוד "מדיניות הפרטיות" (חובת הבדיקה – על הלקוח).',
        'אישור הצעת מחיר זו במייל על ידי הלקוח, מהווה אישור רשמי בעל תוקף חוקי משפטי.',
    ]

    def nl(items, start=1):
        return ''.join(f'<li><span class="n">{i+start}.</span>{item}</li>' for i,item in enumerate(items))

    return f'''<!DOCTYPE html>
<html lang="he" dir="rtl"><head><meta charset="UTF-8">
<style>
{FONT_CSS}
@page {{ size: A4; margin: 0; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: 'TalentFS', sans-serif; direction: rtl; color: {NAVY}; font-size: 10pt; line-height: 1.5; }}

.cover {{ background:{NAVY}; width:210mm; height:297mm; display:flex; flex-direction:column; align-items:center; justify-content:center; page-break-after:always; position:relative; }}
.cover img {{ width:220px; margin-bottom:22px; }}
.cover-tag {{ font-size:13pt; font-weight:100; color:white; margin-bottom:36px; }}
.cover-div {{ width:50px; height:2px; background:{MINT}; margin-bottom:36px; }}
.cover-to {{ font-size:12pt; color:white; margin-bottom:6px; }}
.cover-client {{ font-size:15pt; font-weight:700; color:white; margin-bottom:8px; }}
.cover-proj {{ font-size:13pt; color:white; font-weight:400; margin-bottom:5px; }}
.cover-date {{ font-size:11pt; color:{MINT}; }}
.cover-foot {{ position:absolute; bottom:0; width:100%; padding:10px 28px; text-align:center; }}
.cover-foot p {{ font-size:7.5pt; color:rgba(255,255,255,0.4); }}
.mint-bar {{ position:absolute; bottom:0; width:100%; height:4px; background:{MINT}; }}

.page {{ width:210mm; min-height:297mm; padding:14mm 18mm 26mm; page-break-after:always; position:relative; }}
.page-last {{ page-break-after:avoid; }}
.top-bar {{ position:absolute; top:0; left:0; right:0; height:3px; background:{MINT}; }}

.ph {{ display:flex; justify-content:space-between; align-items:center; padding-bottom:10px; margin-bottom:14px; border-bottom:2px solid {MINT}; }}
.ph img {{ width:95px; }}
.ph-contact {{ font-size:7.5pt; color:{GRAY}; text-align:left; line-height:1.8; }}

.meta {{ background:{WARM}; padding:10px 14px; display:flex; margin-bottom:16px; border-radius:6px; }}
.mi {{ flex:1; padding:0 10px; border-right:1px solid rgba(26,35,64,0.1); }}
.mi:last-child {{ border-right:none; }}
.ml {{ font-size:7pt; letter-spacing:1.5px; text-transform:uppercase; color:{GRAY}; margin-bottom:2px; }}
.mv {{ font-size:9.5pt; color:{NAVY}; font-weight:500; }}

.sec-label {{ font-size:7.5pt; letter-spacing:2.5px; text-transform:uppercase; color:{MINT}; font-weight:600; margin:12px 0 7px; }}

.opt-table {{ width:100%; border-collapse:collapse; margin-bottom:14px; direction:rtl; }}
.opt-table th {{ padding:10px 11px; font-size:8.5pt; font-weight:600; }}
.th-lbl {{ background:{NAVY}; color:rgba(255,255,255,0.55); text-align:right; width:22%; }}
.th-b {{ background:{MINT}; color:white; text-align:center; width:39%; }}
.th-a {{ background:{NAVY2}; color:rgba(255,255,255,0.7); text-align:center; width:39%; }}
.opt-table td {{ padding:8px 11px; font-size:9pt; border-bottom:1px solid #eee; }}
.td-lbl {{ background:{LGRAY}; font-weight:600; text-align:right; }}
.td-b {{ text-align:center; background:#fafffe; }}
.td-a {{ text-align:center; background:white; }}
.tr-total td {{ padding:11px; }}
.td-tot-lbl {{ background:{NAVY}; color:white; font-weight:600; text-align:right; }}
.td-tot-b {{ background:{MINT}; color:white; text-align:center; font-size:13pt; font-weight:700; }}
.td-tot-a {{ background:{NAVY2}; color:white; text-align:center; font-size:13pt; font-weight:500; }}

.choice-row {{ display:flex; gap:12px; margin-bottom:14px; }}
.choice-b, .choice-a {{ flex:1; border:1.5px solid #e0e0e0; border-radius:6px; padding:9px 12px; text-align:center; font-size:9.5pt; }}
.choice-b {{ border-color:{MINT}; background:{MINT_L}; }}

.terms-box {{ background:{WARM}; border-radius:6px; padding:12px 14px; margin-bottom:14px; }}
.terms-title {{ font-size:7.5pt; letter-spacing:2px; text-transform:uppercase; color:{MINT}; margin-bottom:8px; font-weight:600; }}
.terms-grid {{ display:flex; flex-wrap:wrap; }}
.term {{ width:50%; font-size:8.5pt; color:{GRAY}; line-height:1.7; padding-left:6px; }}
.term strong {{ color:{NAVY}; font-weight:600; }}

.client-note {{ border-right:3px solid {MINT}; padding:8px 12px; margin-bottom:12px; font-size:9.5pt; color:{GRAY}; font-style:italic; }}

.sig-area {{ display:flex; gap:18px; margin-top:8px; }}
.sig-col {{ flex:1; text-align:center; }}
.sig-line {{ border-bottom:1px solid #ccc; height:30px; margin-bottom:5px; }}
.sig-name {{ font-size:8pt; color:#aaa; }}

.ct {{ font-size:11pt; font-weight:700; color:{NAVY}; margin-bottom:9px; padding-bottom:7px; border-bottom:1px solid #eee; }}
.nl {{ list-style:none; padding:0; }}
.nl li {{ display:flex; gap:7px; font-size:9pt; line-height:1.65; margin-bottom:4px; }}
.n {{ color:{MINT}; font-weight:600; flex-shrink:0; min-width:18px; }}

.pf {{ position:absolute; bottom:0; left:0; right:0; background:{NAVY}; padding:8px 18mm; display:flex; justify-content:space-between; align-items:center; }}
.pf p {{ font-size:7pt; color:rgba(255,255,255,0.4); }}
.pf a {{ color:{MINT}; text-decoration:none; font-size:7pt; }}

.intro-wrap {{ padding-top:30px; text-align:center; }}
.ib {{ font-size:11pt; font-weight:700; color:{NAVY}; line-height:1.9; margin-bottom:12px; }}
.in {{ font-size:10.5pt; font-weight:300; color:#444; line-height:1.9; margin-bottom:12px; }}

.bank-wrap {{ text-align:center; padding-top:50px; }}
.bank-title {{ font-size:14pt; font-weight:600; color:{MINT}; margin-bottom:18px; }}
.bank-d {{ font-size:12pt; color:{NAVY}; line-height:2.2; }}
.bank-n {{ font-size:13pt; font-weight:700; color:{NAVY}; margin-top:10px; }}
</style>
</head><body>

<!-- COVER -->
<div class="cover">
  <img src="{LOGO_B64}" alt="לילך בן אהרון">
  <div class="cover-tag">מומחית ביצירת תדמית חדשנית</div>
  <div class="cover-div"></div>
  <div class="cover-to">לכבוד :</div>
  <div class="cover-client">{D.get("client_name","")}</div>
  <div class="cover-proj">הסכם והצעת מחיר</div>
  <div class="cover-proj">{D.get("project_name","")}</div>
  <div class="cover-date">{D.get("date","")}</div>
  <div class="cover-foot"><p>לילך בן אהרון · מעצבת גרפית · מיתוג עסקי ובניית אתרים · 050-212-4238 · LILACHB.CO.IL</p></div>
  <div class="mint-bar"></div>
</div>

<!-- PAGE 2: INTRO -->
<div class="page">
  <div class="top-bar"></div>
  <div class="ph"><img src="{LOGO_B64}" alt="לילך בן אהרון"><div class="ph-contact">050-212-4238 · lilachb.co.il · באר שבע</div></div>
  <div class="intro-wrap">
    <p class="ib">נעים להכיר, לילך בן אהרון, מומחית בבניית תדמית חדשנית ומיצוב מדויק של המותג שלכם.</p>
    <p class="in">על ידי שילוב של מיתוג ועיצוב חדשניים ושימוש בכלים מתקדמים, אני יוצרת אתר חווייתי ומדויק – כזה שמשאיר חותם.</p>
    <p class="ib">אני יודעת ומאמינה שתדמית מנצחת משלבת ידע שיווקי, נראות מתקדמת וכלים חדשניים.</p>
    <p class="in">אני כאן להוביל אתכם, שלב אחר שלב, ולבנות עבורכם תדמית חדשנית ומדויקת שתספר לעולם מי אתם!</p>
  </div>
  <div class="pf"><p>לילך בן אהרון · מעצבת גרפית · 050-212-4238 · LILACHB.CO.IL</p><a href="https://lilachb.co.il">lilachb.co.il</a></div>
</div>

<!-- PAGE 3: QUOTE -->
<div class="page">
  <div class="top-bar"></div>
  <div class="ph"><img src="{LOGO_B64}" alt="לילך בן אהרון"><div class="ph-contact">050-212-4238 · lilachb.co.il</div></div>
  <div class="meta">
    <div class="mi"><div class="ml">ללקוח</div><div class="mv">{D.get("client_name","—")}</div></div>
    <div class="mi"><div class="ml">פרויקט</div><div class="mv">{D.get("project_name","—")}</div></div>
    <div class="mi"><div class="ml">תאריך</div><div class="mv">{D.get("date","—")}</div></div>
    <div class="mi"><div class="ml">תוקף</div><div class="mv">{D.get("validity","30 יום")}</div></div>
  </div>
  {note_html}
  {options_html}
  <div class="terms-box">
    <div class="terms-title">תנאים כלליים</div>
    <div class="terms-grid">
      <div class="term"><strong>תשלום:</strong> {D.get("payment","50% מקדמה, 50% במסירה")}</div>
      <div class="term"><strong>תוקף:</strong> {D.get("validity_terms","30 יום מהנפקה")}</div>
      <div class="term"><strong>זכויות יוצרים:</strong> {D.get("rights","עוברות ללקוח לאחר תשלום מלא")}</div>
      <div class="term"><strong>תיקונים:</strong> {D.get("revisions_terms","כמצוין בכל מסלול")}</div>
      <div class="term"><strong>לוח זמנים:</strong> {D.get("timeline","בהתאם לתגובות הלקוח")}</div>
      <div class="term"><strong>ביטול:</strong> {D.get("cancel","הודעה 14 יום מראש")}</div>
    </div>
  </div>
  <div class="sec-label">אישור ההצעה</div>
  <div class="sig-area">
    <div class="sig-col"><div class="sig-line"></div><div class="sig-name">לילך בן אהרון</div></div>
    <div class="sig-col"><div class="sig-line"></div><div class="sig-name">חתימת הלקוח</div></div>
    <div class="sig-col"><div class="sig-line"></div><div class="sig-name">תאריך</div></div>
  </div>
  <div class="pf"><p>לילך בן אהרון · מעצבת גרפית · 050-212-4238 · LILACHB.CO.IL</p><a href="https://lilachb.co.il">lilachb.co.il</a></div>
</div>

<!-- PAGE 4: CONTRACT -->
<div class="page">
  <div class="top-bar"></div>
  <div class="ph"><img src="{LOGO_B64}" alt="לילך בן אהרון"><div class="ph-contact">050-212-4238 · lilachb.co.il</div></div>
  <h2 style="font-size:16pt;font-weight:700;text-align:center;margin-bottom:14px;">פרטי ההסכם</h2>
  <div style="margin-bottom:14px;"><div class="ct">שלבי התהליך:</div><ul class="nl">{nl(process_steps)}</ul></div>
  <div style="margin-bottom:14px;"><div class="ct">לו"ז הפרויקט:</div><ul class="nl">{nl(timeline)}</ul></div>
  <div style="margin-bottom:14px;"><div class="ct">רשימת תכנים נדרשת:</div><ul class="nl">{nl(required)}</ul></div>
  <div><div class="ct">כללים ונהלי העבודה בסטודיו:</div><ul class="nl">{nl(rules[:10])}</ul></div>
  <div class="pf"><p>לילך בן אהרון · מעצבת גרפית · 050-212-4238 · LILACHB.CO.IL</p><a href="https://lilachb.co.il">lilachb.co.il</a></div>
</div>

<!-- PAGE 5: MORE TERMS + SIG -->
<div class="page">
  <div class="top-bar"></div>
  <div class="ph"><img src="{LOGO_B64}" alt="לילך בן אהרון"><div class="ph-contact">050-212-4238 · lilachb.co.il</div></div>
  <div style="margin-bottom:16px;"><div class="ct">כללים ונהלי העבודה (המשך):</div><ul class="nl">{nl(rules[10:], start=11)}</ul></div>
  <div style="margin-top:20px;padding-top:14px;border-top:1px solid #e0e0e0;text-align:center;">
    <h3 style="font-size:12pt;font-weight:700;margin-bottom:14px;">אישור הצעת המחיר</h3>
    <p style="font-size:9pt;color:{GRAY};text-align:right;margin-bottom:18px;">.2 &nbsp; רק מורשה חתימה מטעם החברה רשאי לחתום על הסכם זה</p>
    <div style="display:flex;gap:28px;margin-bottom:6px;">
      <div style="flex:1;border-bottom:1px solid #ccc;height:36px;"></div>
      <div style="flex:1;border-bottom:1px solid #ccc;height:36px;font-size:9pt;color:{GRAY};display:flex;align-items:flex-end;padding-bottom:4px;">.1 &nbsp; שם: _______________</div>
    </div>
    <div style="display:flex;gap:28px;margin-bottom:20px;">
      <div style="flex:1;text-align:center;font-size:8pt;color:#aaa;">חתימה</div>
      <div style="flex:1;"></div>
    </div>
    <p style="font-size:10pt;color:{GRAY};">לכל שאלה ובירור אשמח לענות</p>
    <p style="font-size:12pt;font-weight:700;margin-top:4px;">לילך בן אהרון</p>
  </div>
  <div class="pf"><p>לילך בן אהרון · מעצבת גרפית · 050-212-4238 · LILACHB.CO.IL</p><a href="https://lilachb.co.il">lilachb.co.il</a></div>
</div>

<!-- PAGE 6: BANK -->
<div class="page page-last">
  <div class="top-bar"></div>
  <div class="ph"><img src="{LOGO_B64}" alt="לילך בן אהרון"><div class="ph-contact">050-212-4238 · lilachb.co.il</div></div>
  <div class="bank-wrap">
    <div class="bank-title">פרטי חשבון בנק להעברת תשלום:</div>
    <div class="bank-d">בנק: הפועלים – 12 &nbsp;|&nbsp; סניף: 668 &nbsp;|&nbsp; מספר חשבון: 685100</div>
    <div class="bank-n">ע"ש: לילך בן אהרון</div>
    <div style="margin-top:16px;font-size:11pt;color:{GRAY};">מומחית ביצירת תדמית חדשנית</div>
  </div>
  <div class="pf"><p>לילך בן אהרון · מעצבת גרפית · 050-212-4238 · LILACHB.CO.IL</p><a href="https://lilachb.co.il">lilachb.co.il</a></div>
</div>

</body></html>'''


# ── ROUTES ───────────────────────────────────────────────
@app.route('/')
def index():
    return send_file('index.html')

@app.route('/generate-pdf', methods=['POST'])
def generate_pdf():
    try:
        data = request.json
        html = build_html(data)
        font_config = FontConfiguration()
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            tmp_path = f.name
        HTML(string=html, base_url='/').write_pdf(tmp_path, font_config=font_config)
        client = (data.get('client_name') or 'לקוח').replace(' ', '_')
        filename = f'הצעת_מחיר_{client}.pdf'
        return send_file(tmp_path, as_attachment=True,
                         download_name=filename,
                         mimetype='application/pdf')
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'service': 'Lilach Quote Generator'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
