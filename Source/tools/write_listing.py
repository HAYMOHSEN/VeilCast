"""Writes the Microsoft Store listing package (StoreListing/) - one plain-text file per Partner Center field,
plus a combined Markdown file per language. Run: python write_listing.py <StoreListing dir>"""
from __future__ import annotations

import sys
from pathlib import Path

EN = {
    "01_product-name.txt": "VeilCast",
    "01b_product-name-long-alternative.txt": "VeilCast – Screen Share Privacy",
    "02_short-title.txt": "VeilCast",
    "03_short-description.txt": (
        "Share your whole screen without exposing chats, mail, banking tabs or pop-up notifications. "
        "VeilCast covers private apps and sensitive text with live veils, and keeps its own controls hidden from your audience."
    ),
    "04_description.txt": """VeilCast lets you present with confidence. When you share your whole screen in a meeting, a class or a recording, every window you open and every notification that pops up is shown to everyone watching. VeilCast places live privacy veils over the apps, browser tabs and notifications you choose, so your audience sees a calm "Private" panel instead of your messages, inbox or bank balance.

Veils follow their windows in real time as you move, resize, minimise or bring them to the front. Smart overlap covers only the part of a protected window you can actually see, so the slides or document you are presenting stay visible even when a protected app sits behind them. Every veil is fully opaque, and a window's own title is never written on it, so nothing private leaks through the veil itself.

Sensitive text protection goes further. With it turned on, VeilCast reads the screen using the text recognition built into Windows and veils bank account numbers (IBAN, checked against official lengths and checksums), payment card numbers that pass the card checksum, email addresses, phone numbers in international and local formats including Arabic digits, passwords and access keys, and any private words you add such as client names or project code names. Arabic matching ignores diacritics and letter variants. Text veils follow their window as it moves; new or scrolled text is veiled at the next scan, so for anything that must never appear, protect the whole app.

You stay in control while presenting. The floating presenter bar, the main window and the audience view are hidden from screen capture on Windows 10 version 2004 and later, so only you see them. The audience view shows exactly what a full-screen share transmits. One keyboard shortcut drops a privacy curtain over every monitor with a message such as "We'll be right back", and another turns the shield on or off from any app. If you want to show one protected window on purpose, you can reveal it for the current session with a single click.

VeilCast can switch itself on when a meeting or recording app starts, or when a meeting opens in your browser, and switch off again when the meeting ends. If you turn it off during a meeting, it respects your choice. A built-in test window lets you see the shield work before your next call.

VeilCast works offline. It makes no internet connections, needs no account, and processes screen content only in memory; nothing you show is saved or sent anywhere. The interface is available in English and Arabic with full right-to-left layout, in light and dark themes.

Please note: veils protect whole-screen sharing. When you share a single window instead, only that window is sent anyway. Veils are also visible on your own screen, because that is how they reach your audience.""",
    "05_product-features.txt": "\n".join([
        "Live veils over the apps and windows you choose, following them as they move",
        "Protect browser tabs and web apps by words in the window title",
        "Smart overlap: only the visible part of a protected window is covered",
        "Notification corner veil hides pop-up messages while you share",
        "Sensitive text veils for IBANs, card numbers, emails, phones and passwords",
        "Your own private words, with Arabic matching that ignores diacritics",
        "Privacy curtain covers every monitor with one keyboard shortcut",
        "Presenter bar and controls hidden from screen capture (Windows 10 2004+)",
        "Audience view shows exactly what your full-screen share transmits",
        "Turns on automatically when a meeting or recording app starts",
        "Reveal one protected window on purpose, for the current session only",
        "Global keyboard shortcuts you can change, with conflict detection",
        "Built-in test window to check the shield before a call",
        "Four fully opaque veil styles and a custom veil label",
        "Window titles are never written on a veil",
        "Works offline: no account, no internet connection, nothing saved",
        "Today's activity: windows and text veiled, curtain uses, protected time",
        "English and Arabic interface with right-to-left layout",
        "Light and dark themes, keyboard navigation and screen-reader labels",
        "Export and import your settings",
    ]),
    "06_whats-new.txt": "First release.",
    "07_search-terms.txt": "\n".join([
        "screen share privacy", "hide windows", "hide notifications", "presentation privacy",
        "privacy screen", "meeting privacy", "redact screen",
    ]),
    "08_screenshot-captions.txt": "\n".join([
        "01  Private apps and notifications are veiled live while you present",
        "02  Turn the shield on with one click or one shortcut",
        "03  Sensitive text such as IBANs, cards, emails and phones is veiled on its own",
        "04  A privacy curtain covers every screen in a moment",
        "05  Choose apps to protect, or words in the window title for browser tabs",
        "06  Pick what sensitive text to look for and add your own private words",
        "07  Switch on automatically for meetings, with shortcuts that work anywhere",
        "08  Fully opaque veil styles, a curtain message and light or dark theme",
        "09  A short welcome tour gets you protected in a minute",
    ]),
    "09_system-requirements.txt": (
        "Windows 10 version 1809 or later, 64-bit. Hiding VeilCast's own windows from screen capture needs Windows 10 "
        "version 2004 or later (on earlier versions they appear as black boxes in the share). Sensitive text protection "
        "uses the text recognition built into Windows for the languages installed on your PC; to recognise Arabic text, "
        "add Arabic in Settings > Time & language. Veils protect whole-screen sharing."
    ),
    "10_copyright.txt": "Copyright © 2026 Jotech. All rights reserved.",
    "11_developed-by.txt": "Jotech",
    "12_promotional-text.txt": "Share your screen, not your secrets. Live privacy veils for presentations, meetings and recordings.",
}

AR = {
    "01_product-name.txt": "VeilCast",
    "01b_product-name-long-alternative.txt": "سِتر كاست – خصوصية مشاركة الشاشة",
    "02_short-title.txt": "VeilCast",
    "03_short-description.txt": (
        "شارك شاشتك كاملة دون أن تكشف محادثاتك أو بريدك أو صفحات البنك أو الإشعارات المنبثقة. "
        "يغطي سِتر كاست التطبيقات الخاصة والنصوص الحساسة بستائر حيّة، ويُخفي أدوات التحكم الخاصة به عن جمهورك."
    ),
    "04_description.txt": """يمنحك سِتر كاست الثقة أثناء العرض. عندما تشارك شاشتك كاملة في اجتماع أو محاضرة أو تسجيل، يرى الجميع كل نافذة تفتحها وكل إشعار يظهر. يضع سِتر كاست ستائر خصوصية حيّة فوق التطبيقات وتبويبات المتصفح والإشعارات التي تختارها، فيرى جمهورك لوحة هادئة مكتوباً عليها «خاص» بدلاً من رسائلك أو بريدك أو رصيد حسابك.

تتبع الستائر نوافذها لحظة بلحظة عند تحريكها أو تغيير حجمها أو تصغيرها أو إحضارها إلى المقدمة. ويغطي التداخل الذكي الجزء الظاهر فقط من النافذة المحمية، فتبقى الشرائح أو المستند الذي تعرضه ظاهراً حتى لو كان خلفه تطبيق محمي. كل ستار معتم تماماً، ولا يُكتب عليه عنوان النافذة الأصلي أبداً، فلا يتسرب شيء خاص عبر الستار نفسه.

وتذهب حماية النصوص الحساسة أبعد من ذلك. عند تفعيلها يقرأ سِتر كاست الشاشة باستخدام التعرّف على النصوص المدمج في ويندوز، ويحجب أرقام الحسابات البنكية (الآيبان، بعد مطابقتها مع الأطوال الرسمية وأرقام التحقق)، وأرقام بطاقات الدفع التي تجتاز رقم التحقق، وعناوين البريد الإلكتروني، وأرقام الهواتف بالصيغ الدولية والمحلية بما فيها الأرقام العربية، وكلمات المرور ومفاتيح الوصول، وأي كلمات خاصة تضيفها مثل أسماء العملاء أو الأسماء الرمزية للمشاريع. المطابقة العربية تتجاهل التشكيل واختلاف أشكال الحروف. تتبع ستائر النصوص نافذتها عند تحريكها، أما النص الجديد أو الذي تم تمريره فيُحجب في الفحص التالي؛ لذا احمِ التطبيق كاملاً لكل ما يجب ألا يظهر أبداً.

وتبقى المتحكم أثناء العرض. شريط المقدِّم العائم والنافذة الرئيسية وعرض الجمهور مخفية عن التقاط الشاشة في ويندوز 10 الإصدار 2004 وما بعده، فلا يراها سواك. ويُظهر لك عرض الجمهور بالضبط ما تنقله مشاركة الشاشة كاملة. باختصار واحد من لوحة المفاتيح تُسدل ستارة خصوصية على كل الشاشات مع رسالة مثل «سنعود بعد قليل»، وباختصار آخر تشغّل الدرع أو توقفه من أي تطبيق. وإذا أردت إظهار نافذة محمية عن قصد، يمكنك كشفها للجلسة الحالية بنقرة واحدة.

يمكن لسِتر كاست أن يعمل تلقائياً عند بدء تطبيق اجتماعات أو تسجيل، أو عند فتح اجتماع في المتصفح، وأن يتوقف مجدداً عند انتهاء الاجتماع. وإذا أوقفته أثناء الاجتماع فإنه يحترم قرارك. ونافذة الاختبار المدمجة تتيح لك رؤية الدرع وهو يعمل قبل مكالمتك القادمة.

يعمل سِتر كاست دون إنترنت؛ فهو لا يتصل بالشبكة ولا يحتاج إلى حساب، ويعالج محتوى الشاشة في الذاكرة فقط، فلا يُحفظ شيء مما تعرضه ولا يُرسل إلى أي مكان. الواجهة متاحة بالعربية والإنجليزية مع تخطيط كامل من اليمين إلى اليسار، وبسمتين فاتحة وداكنة.

يرجى الانتباه: تحمي الستائر مشاركة الشاشة كاملة، أما عند مشاركة نافذة واحدة فلا تُرسل إلا تلك النافذة أصلاً. كما تظهر الستائر على شاشتك أنت أيضاً، فبهذه الطريقة تصل إلى جمهورك.""",
    "05_product-features.txt": "\n".join([
        "ستائر حيّة فوق التطبيقات والنوافذ التي تختارها، تتبعها أثناء تحريكها",
        "حماية تبويبات المتصفح وتطبيقات الويب بكلمات في عنوان النافذة",
        "تداخل ذكي: يُغطّى الجزء الظاهر فقط من النافذة المحمية",
        "ستار زاوية الإشعارات يُخفي الرسائل المنبثقة أثناء المشاركة",
        "ستائر للنصوص الحساسة: الآيبان والبطاقات والبريد والهواتف وكلمات المرور",
        "كلماتك الخاصة، مع مطابقة عربية تتجاهل التشكيل",
        "ستارة خصوصية تغطي كل الشاشات باختصار واحد",
        "شريط المقدِّم وأدوات التحكم مخفية عن التقاط الشاشة (ويندوز 10 الإصدار 2004 فما بعد)",
        "عرض الجمهور يُظهر بالضبط ما تنقله مشاركة الشاشة كاملة",
        "يعمل تلقائياً عند بدء تطبيق اجتماعات أو تسجيل",
        "كشف نافذة محمية عن قصد للجلسة الحالية فقط",
        "اختصارات عامة قابلة للتغيير مع اكتشاف التعارض",
        "نافذة اختبار مدمجة لتجربة الدرع قبل المكالمة",
        "أربعة أنماط ستائر معتمة تماماً وعنوان ستار قابل للتخصيص",
        "لا يُكتب عنوان النافذة على الستار أبداً",
        "يعمل دون إنترنت: بلا حساب ولا اتصال ولا حفظ لمحتوى الشاشة",
        "نشاط اليوم: النوافذ والنصوص المحجوبة ومرات الستارة ومدة الحماية",
        "واجهة عربية وإنجليزية بتخطيط من اليمين إلى اليسار",
        "سمتان فاتحة وداكنة، وتنقّل كامل بلوحة المفاتيح وتسميات لقارئ الشاشة",
        "تصدير الإعدادات واستيرادها",
    ]),
    "06_whats-new.txt": "الإصدار الأول.",
    "07_search-terms.txt": "\n".join([
        "خصوصية مشاركة الشاشة", "إخفاء النوافذ", "إخفاء الإشعارات", "خصوصية العرض",
        "حجب الشاشة", "خصوصية الاجتماعات", "سِتر كاست",
    ]),
    "08_screenshot-captions.txt": "\n".join([
        "01  تُحجب التطبيقات الخاصة والإشعارات مباشرة أثناء العرض",
        "02  فعّل الدرع بنقرة واحدة أو باختصار واحد",
        "03  تُحجب النصوص الحساسة مثل الآيبان والبطاقات والبريد والهواتف كلٌّ على حدة",
        "04  ستارة خصوصية تغطي كل الشاشات في لحظة",
        "05  اختر التطبيقات المحمية، أو كلمات في عنوان النافذة لتبويبات المتصفح",
        "06  حدّد النصوص الحساسة المطلوبة وأضف كلماتك الخاصة",
        "07  تشغيل تلقائي للاجتماعات، واختصارات تعمل في كل مكان",
        "08  أنماط ستائر معتمة تماماً ورسالة للستارة وسمة فاتحة أو داكنة",
        "09  جولة ترحيبية قصيرة تحميك خلال دقيقة",
    ]),
    "09_system-requirements.txt": (
        "ويندوز 10 الإصدار 1809 أو أحدث، 64 بت. يتطلب إخفاء نوافذ سِتر كاست عن التقاط الشاشة ويندوز 10 الإصدار 2004 "
        "أو أحدث (في الإصدارات الأقدم تظهر كمربعات سوداء في المشاركة). تستخدم حماية النصوص الحساسة التعرّف على النصوص "
        "المدمج في ويندوز للغات المثبتة على جهازك؛ وللتعرّف على النص العربي أضف اللغة العربية من الإعدادات ‹ الوقت واللغة. "
        "تحمي الستائر مشاركة الشاشة كاملة."
    ),
    "10_copyright.txt": "حقوق النشر © 2026 Jotech. جميع الحقوق محفوظة.",
    "11_developed-by.txt": "Jotech",
    "12_promotional-text.txt": "شارك شاشتك لا أسرارك. ستائر خصوصية حيّة للعروض والاجتماعات والتسجيلات.",
}

TITLES = {
    "01_product-name.txt": "Product name (reserved name)",
    "01b_product-name-long-alternative.txt": "Optional longer name (only if you reserve it too)",
    "02_short-title.txt": "Short title",
    "03_short-description.txt": "Short description",
    "04_description.txt": "Description (prose only)",
    "05_product-features.txt": "Product features (one per box)",
    "06_whats-new.txt": "What's new in this version (leave empty for the first submission)",
    "07_search-terms.txt": "Search terms (7)",
    "08_screenshot-captions.txt": "Screenshot captions (drop the leading number)",
    "09_system-requirements.txt": "Additional system requirements",
    "10_copyright.txt": "Copyright and trademark info",
    "11_developed-by.txt": "Developed by",
    "12_promotional-text.txt": "Promotional text (website / social)",
}

BRANDS = ["zoom", "teams", "whatsapp", "telegram", "slack", "discord", "outlook", "gmail", "google", "skype",
          "webex", "obs", "signal", "keepass", "1password", "bitwarden", "chrome", "edge", "firefox", "android",
          "iphone", "apple", "meet ", "واتساب", "تيليجرام", "زووم", "تيمز", "جوجل"]


def check(texts: dict, lang: str) -> list:
    problems = []
    for name, t in texts.items():
        low = t.lower()
        for b in BRANDS:
            if b in low:
                problems.append(f"{lang}/{name}: brand word '{b.strip()}'")
    feats = texts["05_product-features.txt"].splitlines()
    if len(feats) > 20 or any(len(f) > 200 for f in feats):
        problems.append(f"{lang}: features over limit")
    terms = texts["07_search-terms.txt"].splitlines()
    if len(terms) > 7 or any(len(x) > 30 for x in terms):
        problems.append(f"{lang}: search terms over limit")
    if len(texts["04_description.txt"]) > 10000:
        problems.append(f"{lang}: description too long")
    if len(texts["03_short-description.txt"]) > 1000:
        problems.append(f"{lang}: short description too long")
    for c in texts["08_screenshot-captions.txt"].splitlines():
        if len(c) > 200:
            problems.append(f"{lang}: caption too long")
    return problems


def main(out: Path) -> int:
    problems = check(EN, "en") + check(AR, "ar")
    for lang, texts in (("en", EN), ("ar", AR)):
        d = out / lang
        d.mkdir(parents=True, exist_ok=True)
        md = [f"# VeilCast — Store listing ({'English (United States)' if lang == 'en' else 'Arabic'})\n"]
        for name, text in texts.items():
            (d / name).write_text(text + "\n", encoding="utf-8")
            md.append(f"## {TITLES[name]}\n\n`{lang}/{name}` · {len(text)} characters\n\n```\n{text}\n```\n")
        (out / f"Listing_{lang}.md").write_text("\n".join(md), encoding="utf-8")
    for p in problems:
        print("PROBLEM:", p)
    print("listing written; checks:", "OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
