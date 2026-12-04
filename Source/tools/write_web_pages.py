"""Writes the privacy-policy and support pages (self-contained HTML, English + Arabic, no external requests).
usage: python write_web_pages.py <out_dir> <logo_png>"""
from __future__ import annotations

import base64
import sys
from pathlib import Path

CSS = """
:root{--bg:#F6F7FB;--card:#FFFFFF;--text:#141824;--muted:#4F5669;--line:#E1E4EC;--accent:#5B4BF0}
@media (prefers-color-scheme:dark){:root{--bg:#0E1016;--card:#171A24;--text:#ECEEF5;--muted:#A9AFC2;--line:#2A2F40;--accent:#9085FF}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.65 "Segoe UI",system-ui,-apple-system,"Noto Sans Arabic",sans-serif}
main{max-width:820px;margin:0 auto;padding:40px 22px 64px}
header{display:flex;align-items:center;gap:14px;margin-bottom:8px}header img{width:56px;height:56px}
h1{font-size:28px;margin:0}h2{font-size:19px;margin:30px 0 8px}p,li{color:var(--muted)}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px 26px;margin-top:22px}
.switch{display:flex;gap:8px;margin:14px 0 4px}.switch a{padding:6px 14px;border:1px solid var(--line);border-radius:20px;color:var(--text);text-decoration:none;font-size:14px}
.switch a.on{background:var(--accent);border-color:var(--accent);color:#fff}
a{color:var(--accent)}small{color:var(--muted)}
[lang=ar]{direction:rtl;text-align:right}
section[hidden]{display:none}
"""

JS = """
function show(l){document.querySelectorAll('section[lang]').forEach(s=>s.hidden=(s.lang!==l));
document.querySelectorAll('.switch a').forEach(a=>a.classList.toggle('on',a.dataset.l===l));
document.documentElement.lang=l;document.documentElement.dir=(l==='ar'?'rtl':'ltr');}
window.addEventListener('hashchange',()=>show(location.hash==='#ar'?'ar':'en'));
show(location.hash==='#ar'?'ar':'en');
"""

PRIVACY_EN = """
<h1>VeilCast privacy policy</h1>
<p><small>Effective 30 November 2026 · Applies to VeilCast for Windows, version 1.0 and later · Publisher: Jotech</small></p>
<div class="card">
<p><strong>In short:</strong> VeilCast works entirely on your PC. It has no account, makes no internet connections, shows no ads,
and does not collect, sell or share your data. Screen content it looks at is processed in memory and never saved or sent.</p>
</div>
<h2>What VeilCast looks at on your PC</h2>
<ul>
<li><strong>Open windows.</strong> While the shield is on, VeilCast reads the position, size, title and program name of the windows on
your screen, several times per second, to decide which ones to cover. Titles are compared with the words you chose and are not
stored.</li>
<li><strong>Meeting detection.</strong> Every few seconds, also while the shield is off, VeilCast compares the names of running
programs and the titles of open windows with your list of meeting apps and meeting titles. It uses the result only to show
the meeting status on the Home page and, if you turned on automatic switching, to turn the shield on or off. Nothing is
stored.</li>
<li><strong>Screen content (only if you turn on Sensitive text).</strong> VeilCast captures the pixels of the visible windows and reads
them with the text recognition built into Windows, on your PC, to find account numbers, card numbers, email addresses, phone
numbers, passwords and the private words you added. The images and recognised text exist only in memory for the moment of the scan
and are discarded; only the positions of the boxes to cover are kept while the shield is on.</li>
</ul>
<h2>What VeilCast stores on your PC</h2>
<ul>
<li><strong>Settings</strong> you choose, including the app names, title words, private words and "never veil" values you type. Keep in
mind these may themselves be private (for example client names); they are stored in plain text in your Windows user profile
(<code>%LOCALAPPDATA%\\VeilCast</code>, which Windows keeps inside the app's private storage for the Store version).</li>
<li><strong>Activity counts</strong> for the Home page: numbers only (windows and text items veiled, curtain uses, protected time).</li>
<li><strong>A technical log</strong> of events and errors to help with support. It never contains window titles, screen text or your
words, and it is limited to about 4 MB.</li>
</ul>
<h2>What VeilCast does not do</h2>
<ul>
<li>It does not connect to the internet, upload anything, or use analytics, advertising or tracking.</li>
<li>It does not record your screen, and it does not save screenshots or recognised text.</li>
<li>It does not require or create an account.</li>
</ul>
<p>Links in the app (this policy, the support site) open in your browser or email app only when you click them.</p>
<h2>Third parties</h2>
<p>VeilCast shares no data with anyone. The Microsoft Store handles purchase, installation and updates under Microsoft's own privacy
statement. The text recognition engine is part of Windows and runs on your device.</p>
<h2>Your choices and control</h2>
<ul>
<li>Turn the shield or Sensitive text on and off at any time; nothing is scanned while they are off.</li>
<li>Settings › Your data lets you export or import settings, clear the activity counts and reset everything.</li>
<li>Uninstalling the Store version removes all of VeilCast's stored data. For the portable version, delete the folder
<code>%LOCALAPPDATA%\\VeilCast</code>.</li>
</ul>
<h2>Children</h2>
<p>VeilCast is a general productivity tool and is not directed at children. It collects no personal information from anyone.</p>
<h2>Changes</h2>
<p>If this policy changes, the new version will be published at this address with a new effective date.</p>
<h2>Contact</h2>
<p>Questions about privacy: <a href="https://github.com/HAYMOHSEN/VeilCast">https://github.com/HAYMOHSEN/VeilCast</a></p>
"""

PRIVACY_AR = """
<h1>سياسة الخصوصية لتطبيق سِتر كاست</h1>
<p><small>سارية من 30 نوفمبر 2026 · تنطبق على سِتر كاست لويندوز، الإصدار 1.0 وما بعده · الناشر: Jotech</small></p>
<div class="card">
<p><strong>باختصار:</strong> يعمل سِتر كاست بالكامل على جهازك. لا يحتاج إلى حساب، ولا يتصل بالإنترنت، ولا يعرض إعلانات،
ولا يجمع بياناتك أو يبيعها أو يشاركها. ويعالج محتوى الشاشة الذي يطّلع عليه في الذاكرة فقط، ولا يحفظه ولا يرسله.</p>
</div>
<h2>ما الذي يطّلع عليه سِتر كاست في جهازك</h2>
<ul>
<li><strong>النوافذ المفتوحة.</strong> أثناء تفعيل الدرع يقرأ سِتر كاست موضع النوافذ على شاشتك وحجمها وعنوانها واسم برنامجها عدة مرات
في الثانية ليقرر ما يجب تغطيته. تُقارن العناوين بالكلمات التي اخترتها ولا تُحفظ.</li>
<li><strong>اكتشاف الاجتماعات.</strong> كل بضع ثوانٍ، حتى أثناء إيقاف الدرع، يقارن سِتر كاست أسماء البرامج العاملة وعناوين النوافذ
المفتوحة بقائمة تطبيقات الاجتماعات وعناوينها لديك. ولا يستخدم النتيجة إلا لعرض حالة الاجتماع في الصفحة الرئيسية، ولتشغيل الدرع
أو إيقافه إذا فعّلت التشغيل التلقائي. ولا يُحفظ شيء من ذلك.</li>
<li><strong>محتوى الشاشة (فقط إذا فعّلت النصوص الحساسة).</strong> يلتقط سِتر كاست بكسلات النوافذ الظاهرة ويقرؤها بالتعرّف على النصوص
المدمج في ويندوز، على جهازك، ليعثر على أرقام الحسابات والبطاقات وعناوين البريد وأرقام الهواتف وكلمات المرور والكلمات الخاصة
التي أضفتها. تبقى الصور والنصوص المقروءة في الذاكرة لحظة الفحص فقط ثم تُحذف، ولا يُحتفظ إلا بمواضع المربعات المطلوب تغطيتها
طالما الدرع مفعّل.</li>
</ul>
<h2>ما الذي يحفظه سِتر كاست في جهازك</h2>
<ul>
<li><strong>الإعدادات</strong> التي تختارها، بما فيها أسماء التطبيقات وكلمات العناوين والكلمات الخاصة وقيم «لا تحجب أبداً» التي تكتبها.
تذكّر أنها قد تكون خاصة بحد ذاتها (كأسماء العملاء)؛ وهي محفوظة كنص عادي في ملفك الشخصي في ويندوز
(<code>%LOCALAPPDATA%\\VeilCast</code>، ويحتفظ بها ويندوز داخل التخزين الخاص بالتطبيق في نسخة المتجر).</li>
<li><strong>إحصاءات النشاط</strong> للصفحة الرئيسية: أرقام فقط (النوافذ والنصوص المحجوبة، ومرات الستارة، ومدة الحماية).</li>
<li><strong>سجل تقني</strong> للأحداث والأخطاء للمساعدة في الدعم. لا يحتوي أبداً على عناوين النوافذ أو نصوص الشاشة أو كلماتك،
وحجمه محدود بنحو 4 ميغابايت.</li>
</ul>
<h2>ما الذي لا يفعله سِتر كاست</h2>
<ul>
<li>لا يتصل بالإنترنت، ولا يرفع أي شيء، ولا يستخدم التحليلات أو الإعلانات أو التتبع.</li>
<li>لا يسجّل شاشتك، ولا يحفظ لقطات الشاشة أو النصوص المقروءة.</li>
<li>لا يتطلب حساباً ولا ينشئ حساباً.</li>
</ul>
<p>الروابط داخل التطبيق (هذه السياسة وموقع الدعم) تُفتح في متصفحك أو تطبيق البريد فقط عند النقر عليها.</p>
<h2>الأطراف الثالثة</h2>
<p>لا يشارك سِتر كاست أي بيانات مع أحد. يتولى متجر مايكروسوفت الشراء والتثبيت والتحديثات وفق بيان الخصوصية الخاص بمايكروسوفت.
ومحرك التعرّف على النصوص جزء من ويندوز ويعمل على جهازك.</p>
<h2>خياراتك وتحكّمك</h2>
<ul>
<li>شغّل الدرع أو النصوص الحساسة أو أوقفهما في أي وقت؛ ولا يُفحص شيء أثناء إيقافهما.</li>
<li>من الإعدادات ‹ بياناتك يمكنك تصدير الإعدادات أو استيرادها ومسح الإحصاءات واستعادة كل شيء إلى الوضع الافتراضي.</li>
<li>إلغاء تثبيت نسخة المتجر يحذف كل بيانات سِتر كاست المحفوظة. وفي النسخة المحمولة احذف المجلد
<code>%LOCALAPPDATA%\\VeilCast</code>.</li>
</ul>
<h2>الأطفال</h2>
<p>سِتر كاست أداة إنتاجية عامة وليست موجهة للأطفال، ولا يجمع معلومات شخصية من أي أحد.</p>
<h2>التغييرات</h2>
<p>إذا تغيّرت هذه السياسة فستُنشر النسخة الجديدة على هذا العنوان مع تاريخ سريان جديد.</p>
<h2>التواصل</h2>
<p>للأسئلة المتعلقة بالخصوصية: <a href="https://github.com/HAYMOHSEN/VeilCast">https://github.com/HAYMOHSEN/VeilCast</a></p>
"""

SUPPORT_EN = """
<h1>VeilCast support</h1>
<p>Contact Jotech at <a href="https://github.com/HAYMOHSEN/VeilCast">https://github.com/HAYMOHSEN/VeilCast</a>. In VeilCast, open
Settings › Help › <em>Copy diagnostic info</em> and paste it into your message (it contains no window titles or screen text).</p>
<h2>Quick start</h2>
<ol><li>Open VeilCast and follow the short welcome tour.</li><li>Click <em>Test the shield</em> on the Home page, then turn the shield on:
the test window is covered.</li><li>Before a meeting, share your whole screen and turn the shield on (Ctrl+Alt+Shift+V), or let it switch on
automatically when your meeting app starts.</li></ol>
<h2>Common questions</h2>
<p><strong>My audience sees the presenter bar or VeilCast's window.</strong> Hiding from capture needs Windows 10 version 2004 or later and
<em>Settings › Hide VeilCast from screen sharing</em> turned on. On older versions the windows appear as black boxes.</p>
<p><strong>A window is not covered.</strong> Add its program on <em>Apps &amp; windows</em> (use <em>Pick from open windows…</em>) or add a word
from its title. Browsers show only the active tab's title.</p>
<p><strong>Veils only appear when I share my whole screen.</strong> That is expected: when you share a single window, only that window is sent.</p>
<p><strong>Arabic text is not detected.</strong> Add Arabic in Windows Settings › Time &amp; language › Language &amp; region, including its
optical character recognition feature, then restart VeilCast.</p>
<p><strong>A keyboard shortcut does nothing.</strong> Another app may use it. Choose a different one on the <em>Automation</em> page; VeilCast tells
you if a shortcut is taken.</p>
"""

SUPPORT_AR = """
<h1>دعم سِتر كاست</h1>
<p>راسلنا على <a href="https://github.com/HAYMOHSEN/VeilCast">https://github.com/HAYMOHSEN/VeilCast</a>. في سِتر كاست افتح
الإعدادات ‹ المساعدة ‹ <em>نسخ معلومات التشخيص</em> والصقها في رسالتك (لا تحتوي على عناوين النوافذ أو نصوص الشاشة).</p>
<h2>البداية السريعة</h2>
<ol><li>افتح سِتر كاست واتبع الجولة الترحيبية القصيرة.</li><li>انقر <em>اختبر الدرع</em> في الصفحة الرئيسية ثم فعّل الدرع: ستُغطّى نافذة الاختبار.</li>
<li>قبل الاجتماع شارك شاشتك كاملة وفعّل الدرع (Ctrl+Alt+Shift+V)، أو دعه يعمل تلقائياً عند بدء تطبيق الاجتماعات.</li></ol>
<h2>أسئلة شائعة</h2>
<p><strong>يرى جمهوري شريط المقدِّم أو نافذة سِتر كاست.</strong> يتطلب الإخفاء عن الالتقاط ويندوز 10 الإصدار 2004 أو أحدث مع تفعيل
<em>الإعدادات ‹ أخفِ سِتر كاست عن مشاركة الشاشة</em>. في الإصدارات الأقدم تظهر النوافذ كمربعات سوداء.</p>
<p><strong>نافذة لا تُغطّى.</strong> أضف برنامجها من صفحة <em>التطبيقات والنوافذ</em> (استخدم <em>اختر من النوافذ المفتوحة…</em>) أو أضف كلمة من عنوانها.
تعرض المتصفحات عنوان التبويب النشط فقط.</p>
<p><strong>لا تظهر الستائر إلا عند مشاركة الشاشة كاملة.</strong> هذا متوقع: عند مشاركة نافذة واحدة لا تُرسل إلا تلك النافذة.</p>
<p><strong>لا يُكتشف النص العربي.</strong> أضف العربية من إعدادات ويندوز ‹ الوقت واللغة ‹ اللغة والمنطقة مع ميزة التعرّف الضوئي على الحروف،
ثم أعد تشغيل سِتر كاست.</p>
<p><strong>اختصار لوحة المفاتيح لا يعمل.</strong> قد يستخدمه تطبيق آخر. اختر غيره من صفحة <em>التشغيل التلقائي</em>؛ وسيخبرك سِتر كاست إن كان الاختصار مستخدماً.</p>
"""


def page(title: str, en: str, ar: str, logo_b64: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>{CSS}</style></head><body><main>
<header><img alt="" src="data:image/png;base64,{logo_b64}"><div><strong>VeilCast</strong><br><small>Jotech</small></div></header>
<nav class="switch"><a href="#en" data-l="en">English</a><a href="#ar" data-l="ar">العربية</a></nav>
<section lang="en">{en}</section>
<section lang="ar" hidden>{ar}</section>
</main><script>{JS}</script></body></html>
"""


def main(out: Path, logo: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    b64 = base64.b64encode(logo.read_bytes()).decode()
    (out / "privacy.html").write_text(page("VeilCast – Privacy policy", PRIVACY_EN, PRIVACY_AR, b64), encoding="utf-8")
    (out / "support.html").write_text(page("VeilCast – Support", SUPPORT_EN, SUPPORT_AR, b64), encoding="utf-8")
    print("pages written to", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))

