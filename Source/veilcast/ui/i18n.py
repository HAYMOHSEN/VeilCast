"""User-interface text in English and Arabic."""
from __future__ import annotations

import locale
from typing import Dict, Tuple

_lang = "en"

S: Dict[str, Tuple[str, str]] = {
    # app
    "app.name": ("VeilCast", "سِتر كاست"),
    "app.tagline": ("Live privacy veils for screen sharing", "ستائر خصوصية حيّة أثناء مشاركة الشاشة"),
    # navigation
    "nav.home": ("Home", "الرئيسية"),
    "nav.protection": ("Apps & windows", "التطبيقات والنوافذ"),
    "nav.text": ("Sensitive text", "النصوص الحساسة"),
    "nav.automation": ("Automation", "التشغيل التلقائي"),
    "nav.appearance": ("Appearance", "المظهر"),
    "nav.settings": ("Settings", "الإعدادات"),
    # status
    "status.on": ("Shield on", "الدرع مفعّل"),
    "status.off": ("Shield off", "الدرع متوقف"),
    "status.curtain": ("Curtain up", "الستارة مُسدلة"),
    # home
    "home.subtitle": ("Turn the shield on before you share your screen.", "فعّل الدرع قبل أن تشارك شاشتك."),
    "home.on_title": ("Your screen is protected", "شاشتك محمية"),
    "home.off_title": ("Your screen is not protected", "شاشتك غير محمية"),
    "home.curtain_title": ("The privacy curtain is up", "ستارة الخصوصية مُسدلة"),
    "home.on_body": (
        "Protected apps, the notification corner and sensitive text are veiled for everyone watching your shared screen.",
        "التطبيقات المحمية وزاوية الإشعارات والنصوص الحساسة محجوبة عن كل من يشاهد شاشتك المشتركة.",
    ),
    "home.off_body": (
        "Turn the shield on before you share your whole screen. VeilCast's own windows stay hidden from the share.",
        "فعّل الدرع قبل مشاركة شاشتك كاملة. نوافذ سِتر كاست نفسها تبقى مخفية عن المشاركة.",
    ),
    "home.curtain_body": (
        "Every screen is covered. Your audience sees only the curtain.",
        "كل الشاشات مغطاة، ولا يرى جمهورك سوى الستارة.",
    ),
    "home.btn_on": ("Turn on shield", "تفعيل الدرع"),
    "home.btn_off": ("Turn off shield", "إيقاف الدرع"),
    "home.btn_curtain_off": ("Lift the curtain", "رفع الستارة"),
    "home.meeting_none": ("No meeting app running", "لا يعمل أي تطبيق اجتماعات"),
    "home.meeting_found": ("Meeting app running: {names}", "تطبيق اجتماعات يعمل: {names}"),
    "home.shortcut": ("Shortcut {key}", "الاختصار {key}"),
    "home.actions": ("Quick actions", "إجراءات سريعة"),
    "act.curtain": ("Privacy curtain", "ستارة الخصوصية"),
    "act.curtain_desc": ("Cover every screen at once", "غطِّ كل الشاشات دفعة واحدة"),
    "act.hud": ("Presenter bar", "شريط المقدِّم"),
    "act.hud_desc": ("Floating controls only you can see", "أزرار عائمة تراها أنت فقط"),
    "act.preview": ("Audience view", "ما يراه الجمهور"),
    "act.preview_desc": ("See exactly what your audience sees", "شاهد ما يراه جمهورك بالضبط"),
    "act.test": ("Test the shield", "اختبر الدرع"),
    "act.test_desc": ("Open a sample private window", "افتح نافذة خاصة تجريبية"),
    "home.veiled": ("Veiled right now", "المحجوب الآن"),
    "home.veiled_off": ("Turn the shield on to see what is being veiled.", "فعّل الدرع لترى ما يتم حجبه."),
    "home.veiled_none": (
        "Nothing to veil right now. Protected apps are covered as soon as they appear on screen.",
        "لا شيء يحتاج إلى حجب الآن. تُغطّى التطبيقات المحمية فور ظهورها على الشاشة.",
    ),
    "home.show": ("Show to audience", "إظهار للجمهور"),
    "home.veil_again": ("Veil again", "إعادة الحجب"),
    "home.shown_note": ("Visible to your audience until the shield turns off", "ظاهرة لجمهورك حتى يتوقف الدرع"),
    "home.text_items": ("{n} text items", "{n} من النصوص"),
    "home.today": ("Today", "اليوم"),
    "stats.windows": ("Windows veiled", "نوافذ محجوبة"),
    "stats.text": ("Text items veiled", "نصوص محجوبة"),
    "stats.curtain": ("Curtain uses", "مرات إسدال الستارة"),
    "stats.time": ("Protected time", "مدة الحماية"),
    "stats.minutes": ("{n} min", "{n} د"),
    "stats.hours": ("{h} h {m} min", "{h} س {m} د"),
    "cap.excluded": ("VeilCast's windows are hidden from screen capture", "نوافذ سِتر كاست مخفية عن التقاط الشاشة"),
    "cap.black": (
        "This version of Windows shows VeilCast's windows as black boxes in the share. Windows 10 version 2004 or later hides them completely.",
        "هذا الإصدار من ويندوز يُظهر نوافذ سِتر كاست كمربعات سوداء في المشاركة. ويندوز 10 الإصدار 2004 أو أحدث يخفيها تماماً.",
    ),
    "cap.off": (
        "VeilCast's windows are visible in the share (turned off in Settings).",
        "نوافذ سِتر كاست ظاهرة في المشاركة (أوقفت ذلك من الإعدادات).",
    ),
    "cap.unsupported": ("Hiding from capture is not available on this system.", "الإخفاء عن الالتقاط غير متاح على هذا النظام."),
    # protection
    "prot.subtitle": ("Choose what gets veiled when the shield is on.", "اختر ما يُحجب عند تفعيل الدرع."),
    "prot.apps": ("Protected apps", "التطبيقات المحمية"),
    "prot.apps_desc": ("Every window of these programs is veiled.", "تُحجب كل نوافذ هذه البرامج."),
    "prot.apps_ph": ("Program file, e.g. chat.exe", "اسم ملف البرنامج، مثل chat.exe"),
    "prot.pick": ("Pick from open windows…", "اختر من النوافذ المفتوحة…"),
    "prot.titles": ("Window title words", "كلمات في عنوان النافذة"),
    "prot.titles_desc": (
        "Veil any window whose title contains one of these words — useful for web mail, banking sites and chats in a browser.",
        "احجب أي نافذة يحتوي عنوانها على إحدى هذه الكلمات — مفيد للبريد ومواقع البنوك والمحادثات داخل المتصفح.",
    ),
    "prot.titles_ph": ("Word or phrase, e.g. Inbox", "كلمة أو عبارة، مثل البريد الوارد"),
    "prot.browser_note": (
        "Browsers show only the current tab's title, so a title word protects a tab while it is the active one.",
        "تعرض المتصفحات عنوان التبويب الحالي فقط، لذا تحمي كلمة العنوان التبويب عندما يكون هو النشط.",
    ),
    "prot.presets": ("Add a ready-made set", "أضف مجموعة جاهزة"),
    "preset.chat": ("Chat apps", "تطبيقات المحادثة"),
    "preset.mail": ("Email", "البريد الإلكتروني"),
    "preset.passwords": ("Password managers", "مديرو كلمات المرور"),
    "preset.finance": ("Banking & payroll", "البنوك والرواتب"),
    "preset.added": ("Added {n} rules.", "أُضيفت {n} من القواعد."),
    "preset.none": ("Everything in this set is already in your lists.", "كل ما في هذه المجموعة موجود في قوائمك."),
    "prot.notif": ("Notification corner", "زاوية الإشعارات"),
    "prot.notif_desc": (
        "Covers the corner of your main screen where Windows shows notifications, so pop-up messages can't be read.",
        "تغطي زاوية شاشتك الرئيسية التي يعرض فيها ويندوز الإشعارات، فلا يمكن قراءة الرسائل المنبثقة.",
    ),
    "prot.size": ("Size", "الحجم"),
    "size.compact": ("Small — one notification", "صغير — إشعار واحد"),
    "size.standard": ("Medium — two notifications", "متوسط — إشعاران"),
    "size.tall": ("Large — three notifications", "كبير — ثلاثة إشعارات"),
    "prot.smart": ("Smart overlap", "التداخل الذكي"),
    "prot.smart_desc": (
        "Veil only the part of a protected window you can actually see, so windows in front of it stay visible.",
        "احجب فقط الجزء الظاهر من النافذة المحمية، لتبقى النوافذ التي أمامها ظاهرة.",
    ),
    "list.empty": ("Nothing here yet.", "لا يوجد شيء بعد."),
    "list.add": ("Add", "إضافة"),
    "list.remove": ("Remove", "حذف"),
    "list.duplicate": ("That's already in the list.", "هذا موجود في القائمة."),
    "list.invalid": ("Enter at least two characters.", "أدخل حرفين على الأقل."),
    "list.count": ("{n} items", "{n} عنصر"),
    "picker.title": ("Pick a window", "اختر نافذة"),
    "picker.desc": (
        "Choose a window to protect its program, or protect just windows with this title.",
        "اختر نافذة لحماية برنامجها، أو احمِ النوافذ التي تحمل هذا العنوان فقط.",
    ),
    "picker.empty": ("No other windows are open.", "لا توجد نوافذ أخرى مفتوحة."),
    "picker.add_app": ("Protect this program", "احمِ هذا البرنامج"),
    "picker.add_title": ("Protect this title", "احمِ هذا العنوان"),
    "picker.refresh": ("Refresh", "تحديث"),
    "picker.protected": ("already protected", "محمي مسبقاً"),
    # sensitive text
    "text.subtitle": (
        "Find and veil account numbers, cards, contacts and secrets anywhere on screen.",
        "اكتشف أرقام الحسابات والبطاقات وبيانات الاتصال والأسرار واحجبها أينما ظهرت على الشاشة.",
    ),
    "text.enable": ("Scan the screen for sensitive text", "افحص الشاشة بحثاً عن النصوص الحساسة"),
    "text.enable_desc": (
        "Uses the text recognition built into Windows. Everything stays on this PC — nothing is saved or sent.",
        "يستخدم التعرّف على النصوص المدمج في ويندوز. كل شيء يبقى على هذا الجهاز — لا يُحفظ شيء ولا يُرسل.",
    ),
    "text.engine_ready": ("Text recognition ready: {langs}", "التعرّف على النصوص جاهز: {langs}"),
    "text.engine_noarabic": (
        "Arabic text recognition is not installed. To add it, open Windows Settings › Time & language › Language & region, add Arabic and include its optical character recognition feature.",
        "التعرّف على النص العربي غير مثبّت. لإضافته افتح إعدادات ويندوز ‹ الوقت واللغة ‹ اللغة والمنطقة، وأضف العربية مع ميزة التعرّف الضوئي على الحروف.",
    ),
    "text.engine_missing": (
        "Text recognition is not available on this PC. Add a language with its optical character recognition feature in Windows Settings › Time & language, then restart VeilCast.",
        "التعرّف على النصوص غير متاح على هذا الجهاز. أضف لغة مع ميزة التعرّف الضوئي على الحروف من إعدادات ويندوز ‹ الوقت واللغة، ثم أعد تشغيل سِتر كاست.",
    ),
    "text.kinds": ("What to look for", "ما الذي يُبحث عنه"),
    "kind.iban": ("Bank account numbers (IBAN)", "أرقام الحسابات البنكية (IBAN)"),
    "kind.iban_desc": ("Checked against official IBAN lengths and checksums", "تُطابق مع أطوال الآيبان الرسمية وأرقام التحقق"),
    "kind.cards": ("Payment card numbers", "أرقام بطاقات الدفع"),
    "kind.cards_desc": ("Only numbers that pass the card checksum", "فقط الأرقام التي تجتاز رقم التحقق الخاص بالبطاقات"),
    "kind.emails": ("Email addresses", "عناوين البريد الإلكتروني"),
    "kind.emails_desc": ("Any email address", "أي عنوان بريد إلكتروني"),
    "kind.phones": ("Phone numbers", "أرقام الهواتف"),
    "kind.phones_desc": ("International and local formats, including Arabic digits", "الصيغ الدولية والمحلية، بما فيها الأرقام العربية"),
    "kind.secrets": ("Passwords, PINs and access keys", "كلمات المرور والأرقام السرية ومفاتيح الوصول"),
    "kind.secrets_desc": (
        "Values after labels such as Password: and common access-key formats",
        "القيم بعد عناوين مثل «كلمة المرور:» وصيغ مفاتيح الوصول الشائعة",
    ),
    "text.words": ("Your private words", "كلماتك الخاصة"),
    "text.words_desc": (
        "Client names, project code names or any phrase. Arabic matching ignores diacritics and letter variants.",
        "أسماء العملاء أو الأسماء الرمزية للمشاريع أو أي عبارة. المطابقة العربية تتجاهل التشكيل واختلاف أشكال الحروف.",
    ),
    "text.words_ph": ("Word or phrase", "كلمة أو عبارة"),
    "text.ignore": ("Never veil", "لا تحجب أبداً"),
    "text.ignore_desc": ("Values you are happy to show, such as your public support email.", "قيم لا مانع من ظهورها، مثل بريد الدعم العام الخاص بك."),
    "text.ignore_ph": ("Exact value", "القيمة كما هي"),
    "text.speed": ("Scan speed", "سرعة الفحص"),
    "speed.fast": ("Fast — every second (more CPU)", "سريع — كل ثانية (استهلاك أعلى للمعالج)"),
    "speed.balanced": ("Balanced — every 2 seconds", "متوازن — كل ثانيتين"),
    "speed.light": ("Light — every 4 seconds", "خفيف — كل 4 ثوانٍ"),
    "text.limit": (
        "Text veils follow their window as it moves. New or scrolled text is veiled at the next scan, so it can be visible for a moment — use protected apps for anything that must never appear.",
        "تتبع ستائر النصوص نافذتها عند تحريكها. يُحجب النص الجديد أو الذي تم تمريره في الفحص التالي، لذا قد يظهر للحظة — استخدم التطبيقات المحمية لما يجب ألا يظهر أبداً.",
    ),
    # automation
    "auto.subtitle": ("Let VeilCast switch itself on when you present.", "دع سِتر كاست يعمل تلقائياً عندما تقدّم."),
    "auto.arm": ("Turn the shield on when a meeting or recording app starts", "فعّل الدرع عند بدء تطبيق اجتماعات أو تسجيل"),
    "auto.arm_desc": ("If you turn it off during the meeting, VeilCast leaves it off.", "إذا أوقفته أثناء الاجتماع، يتركه سِتر كاست متوقفاً."),
    "auto.disarm": ("Turn it off again when the meeting ends", "أوقفه مجدداً عند انتهاء الاجتماع"),
    "auto.disarm_desc": ("Only when VeilCast turned it on.", "فقط إذا كان سِتر كاست هو من فعّله."),
    "auto.apps": ("Meeting and recording apps", "تطبيقات الاجتماعات والتسجيل"),
    "auto.apps_ph": ("Program file, e.g. meeting.exe", "اسم ملف البرنامج، مثل meeting.exe"),
    "auto.titles": ("Meeting window titles", "عناوين نوافذ الاجتماعات"),
    "auto.titles_desc": (
        "For meetings in a browser: a window title containing one of these counts as a meeting.",
        "للاجتماعات داخل المتصفح: أي نافذة يحتوي عنوانها على إحدى هذه العبارات تُعدّ اجتماعاً.",
    ),
    "auto.titles_ph": ("Part of a window title", "جزء من عنوان النافذة"),
    "auto.hotkeys": ("Keyboard shortcuts", "اختصارات لوحة المفاتيح"),
    "auto.hotkeys_desc": ("They work everywhere, even while another app is in front.", "تعمل في كل مكان، حتى عندما يكون تطبيق آخر في المقدمة."),
    "hk.shield": ("Shield on/off", "تشغيل/إيقاف الدرع"),
    "hk.curtain": ("Privacy curtain", "ستارة الخصوصية"),
    "hk.change": ("Change", "تغيير"),
    "hk.clear": ("Clear", "مسح"),
    "hk.press": ("Press the new shortcut… (Esc to cancel)", "اضغط الاختصار الجديد… (Esc للإلغاء)"),
    "hk.taken": ("{key} is already used by another app. Choose a different shortcut.", "الاختصار {key} يستخدمه تطبيق آخر. اختر اختصاراً مختلفاً."),
    "hk.invalid": ("Use Ctrl, Alt or Win together with a letter, number or function key.", "استخدم Ctrl أو Alt أو Win مع حرف أو رقم أو مفتاح وظيفي."),
    "hk.same": ("That shortcut is already used for the other action.", "هذا الاختصار مستخدم للإجراء الآخر."),
    "hk.none": ("Not set", "غير محدد"),
    "auto.startup": ("Start VeilCast when I sign in to Windows", "شغّل سِتر كاست عند تسجيل الدخول إلى ويندوز"),
    "auto.startup_desc": ("Starts quietly in the notification area.", "يبدأ بهدوء في منطقة الإشعارات."),
    "auto.startup_blocked": (
        "Startup is turned off in Windows Settings › Apps › Startup. Turn it on there first.",
        "التشغيل عند البدء متوقف من إعدادات ويندوز ‹ التطبيقات ‹ بدء التشغيل. فعّله من هناك أولاً.",
    ),
    "auto.startup_unsupported": ("Not available in this version.", "غير متاح في هذا الإصدار."),
    # appearance
    "look.subtitle": ("How veils, the curtain and VeilCast itself look.", "شكل الستائر والستارة وسِتر كاست نفسه."),
    "look.style": ("Veil style", "نمط الستار"),
    "style.graphite": ("Graphite", "رمادي فحمي"),
    "style.midnight": ("Midnight", "منتصف الليل"),
    "style.stripes": ("Hazard stripes", "خطوط تحذيرية"),
    "style.brand": ("VeilCast violet", "بنفسجي سِتر كاست"),
    "look.style_desc": ("Every style is fully opaque — nothing shows through.", "كل الأنماط معتمة تماماً — لا يظهر ما خلفها."),
    "look.label": ("Veil label", "عنوان الستار"),
    "look.label_desc": (
        "Your audience sees this label. A window's own title is never shown.",
        "يرى جمهورك هذا العنوان. لا يُعرض عنوان النافذة الأصلي أبداً.",
    ),
    "label.generic": ("Generic label", "عنوان عام"),
    "label.app": ("App name", "اسم التطبيق"),
    "label.none": ("No label", "بلا عنوان"),
    "label.text": ("Label text", "نص العنوان"),
    "label.default": ("Private", "خاص"),
    "look.curtain": ("Privacy curtain", "ستارة الخصوصية"),
    "curtain.msg": ("Message", "الرسالة"),
    "curtain.default": ("We'll be right back", "سنعود بعد قليل"),
    "curtain.clock": ("Show the time", "عرض الوقت"),
    "look.theme": ("Theme", "السمة"),
    "theme.system": ("Same as Windows", "مثل ويندوز"),
    "theme.light": ("Light", "فاتح"),
    "theme.dark": ("Dark", "داكن"),
    "look.language": ("Language", "اللغة"),
    "lang.auto": ("Same as Windows", "مثل ويندوز"),
    "lang.en": ("English", "English"),
    "lang.ar": ("العربية", "العربية"),
    "look.hud": ("Show the presenter bar when the shield turns on", "أظهر شريط المقدِّم عند تفعيل الدرع"),
    "look.preview": ("Preview", "معاينة"),
    # settings
    "set.subtitle": ("Privacy, behaviour and help.", "الخصوصية والسلوك والمساعدة."),
    "set.hide": ("Hide VeilCast from screen sharing", "أخفِ سِتر كاست عن مشاركة الشاشة"),
    "set.hide_desc": (
        "VeilCast's window, the presenter bar and the audience view stay invisible to your audience.",
        "نافذة سِتر كاست وشريط المقدِّم وعرض الجمهور تبقى غير مرئية لجمهورك.",
    ),
    "set.tray": ("Keep running in the notification area when I close the window", "استمر بالعمل في منطقة الإشعارات عند إغلاق النافذة"),
    "set.data": ("Your data", "بياناتك"),
    "set.data_desc": (
        "VeilCast works offline. Settings and daily counts are stored only on this PC. Screen content is processed in memory and never saved.",
        "يعمل سِتر كاست دون إنترنت. تُحفظ الإعدادات والإحصاءات اليومية على هذا الجهاز فقط. تتم معالجة محتوى الشاشة في الذاكرة ولا يُحفظ أبداً.",
    ),
    "set.export": ("Export settings…", "تصدير الإعدادات…"),
    "set.import": ("Import settings…", "استيراد الإعدادات…"),
    "set.reset": ("Reset to defaults…", "استعادة الإعدادات الافتراضية…"),
    "set.reset_stats": ("Clear activity counts", "مسح الإحصاءات"),
    "set.help": ("Help", "المساعدة"),
    "set.logs": ("Open log folder", "فتح مجلد السجلات"),
    "set.diag": ("Copy diagnostic info", "نسخ معلومات التشخيص"),
    "set.diag_copied": ("Diagnostic info copied — paste it into your email to support.", "نُسخت معلومات التشخيص — الصقها في رسالتك إلى الدعم."),
    "set.onboarding": ("Show the welcome tour again", "اعرض الجولة التعريفية مجدداً"),
    "set.limits": ("Good to know", "معلومات مهمة"),
    "limit.1": (
        "Veils protect full-screen sharing. When you share a single window, only that window is sent anyway.",
        "تحمي الستائر مشاركة الشاشة كاملة. عند مشاركة نافذة واحدة، تُرسل تلك النافذة فقط على أي حال.",
    ),
    "limit.2": ("Veils appear on your own screen too — that is how they reach your audience.", "تظهر الستائر على شاشتك أيضاً — وبهذه الطريقة تصل إلى جمهورك."),
    "limit.3": ("If VeilCast is closed, the veils disappear with it.", "إذا أُغلق سِتر كاست تختفي الستائر معه."),
    "set.about": ("About", "حول التطبيق"),
    "about.version": ("Version {v}", "الإصدار {v}"),
    "about.privacy": ("Privacy policy", "سياسة الخصوصية"),
    "about.support": ("Contact support", "التواصل مع الدعم"),
    "about.website": ("Website", "الموقع"),
    "about.copyright": ("© 2026 Jotech. All rights reserved.", "© 2026 Jotech. جميع الحقوق محفوظة."),
    # messages
    "msg.import_ok": ("Settings imported.", "تم استيراد الإعدادات."),
    "msg.import_fail": ("That file isn't a VeilCast settings file.", "هذا الملف ليس ملف إعدادات سِتر كاست."),
    "msg.export_ok": ("Settings exported.", "تم تصدير الإعدادات."),
    "msg.export_fail": ("Couldn't save the file there. Choose another folder.", "تعذّر حفظ الملف هناك. اختر مجلداً آخر."),
    "msg.reset_confirm": (
        "Reset all settings to their defaults? Your rules, words and shortcuts will be replaced.",
        "استعادة كل الإعدادات الافتراضية؟ سيتم استبدال قواعدك وكلماتك واختصاراتك.",
    ),
    "msg.reset_done": ("Settings reset to defaults.", "تمت استعادة الإعدادات الافتراضية."),
    "msg.stats_cleared": ("Activity counts cleared.", "تم مسح الإحصاءات."),
    "msg.recovered": (
        "Your settings file was damaged, so VeilCast restored the last good copy.",
        "كان ملف الإعدادات تالفاً، فاستعاد سِتر كاست آخر نسخة سليمة.",
    ),
    "msg.reset_corrupt": (
        "Your settings file was damaged and no backup was available, so VeilCast started with default settings.",
        "كان ملف الإعدادات تالفاً ولا توجد نسخة احتياطية، فبدأ سِتر كاست بالإعدادات الافتراضية.",
    ),
    "msg.save_failed": ("Couldn't save your settings. Check that the disk isn't full.", "تعذّر حفظ إعداداتك. تأكد من وجود مساحة كافية على القرص."),
    "tray.running": (
        "VeilCast is still running. Click the icon here to open it, or right-click for quick controls.",
        "سِتر كاست ما زال يعمل. انقر الأيقونة هنا لفتحه، أو انقر بزر الفأرة الأيمن للتحكم السريع.",
    ),
    "tray.auto_on": ("Shield turned on — a meeting app is running.", "تم تفعيل الدرع — يعمل تطبيق اجتماعات."),
    "tray.auto_off": ("The meeting ended, so the shield was turned off.", "انتهى الاجتماع، فتم إيقاف الدرع."),
    "tray.hotkey_fail": ("Shortcut {key} couldn't be registered. Choose another in Automation.", "تعذّر تسجيل الاختصار {key}. اختر غيره من صفحة التشغيل التلقائي."),
    "tray.shield_on": ("Turn shield on", "تفعيل الدرع"),
    "tray.shield_off": ("Turn shield off", "إيقاف الدرع"),
    "tray.open": ("Open VeilCast", "فتح سِتر كاست"),
    "tray.quit": ("Quit", "خروج"),
    "quit.confirm": ("The shield is on. Quit VeilCast and remove all veils?", "الدرع مفعّل. هل تريد الخروج من سِتر كاست وإزالة كل الستائر؟"),
    "common.ok": ("OK", "حسناً"),
    "common.cancel": ("Cancel", "إلغاء"),
    "common.close": ("Close", "إغلاق"),
    "common.yes_quit": ("Quit", "خروج"),
    "common.reset": ("Reset", "استعادة"),
    # presenter bar
    "hud.count": ("{n} veiled", "{n} محجوب"),
    "hud.tip_shield": ("Shield on/off ({key})", "تشغيل/إيقاف الدرع ({key})"),
    "hud.tip_curtain": ("Privacy curtain ({key})", "ستارة الخصوصية ({key})"),
    "hud.tip_preview": ("Audience view", "ما يراه الجمهور"),
    "hud.tip_open": ("Open VeilCast", "فتح سِتر كاست"),
    "hud.tip_hide": ("Hide this bar", "إخفاء هذا الشريط"),
    "hud.only_you": ("Only you can see this bar", "أنت فقط ترى هذا الشريط"),
    "hud.curtain_hint": ("Double-click the curtain or press {key} to lift it", "انقر الستارة نقراً مزدوجاً أو اضغط {key} لرفعها"),
    # audience view
    "preview.note": (
        "What a full-screen share shows. VeilCast's own windows are not visible to your audience.",
        "هذا ما تعرضه مشاركة الشاشة كاملة. نوافذ سِتر كاست غير مرئية لجمهورك.",
    ),
    "preview.screen": ("Screen {n}", "الشاشة {n}"),
    "preview.na": ("Preview isn't available on this system.", "المعاينة غير متاحة على هذا النظام."),
    "preview.shield_off": ("Shield is off — nothing is veiled.", "الدرع متوقف — لا شيء محجوب."),
    # test window
    "test.title": ("VeilCast test — private window", "اختبار سِتر كاست — نافذة خاصة"),
    "test.heading": ("This is a private test window", "هذه نافذة خاصة للاختبار"),
    "test.body": (
        "With the shield on, this window is veiled for your audience. Open Audience view to check what they see.",
        "عند تفعيل الدرع تُحجب هذه النافذة عن جمهورك. افتح «ما يراه الجمهور» لتتحقق مما يرونه.",
    ),
    "test.sample": ("Sample data (not real)", "بيانات تجريبية (غير حقيقية)"),
    "test.whole": ("Veil this whole window", "احجب هذه النافذة كاملة"),
    "test.whole_desc": (
        "Untick to test Sensitive text instead: each item below is then veiled on its own.",
        "ألغِ التحديد لاختبار النصوص الحساسة: عندها يُحجب كل عنصر أدناه بمفرده.",
    ),
    "test.name": ("Client", "العميل"),
    "test.client": ("Horizon Trading (sample)", "شركة الأفق للتجارة (تجريبي)"),
    # onboarding
    "ob.s1_title": ("Share your screen, not your secrets", "شارك شاشتك لا أسرارك"),
    "ob.s1_body": (
        "VeilCast puts live veils over private apps, notifications and sensitive text while you present. Its own controls stay hidden from your audience.",
        "يضع سِتر كاست ستائر حيّة فوق التطبيقات الخاصة والإشعارات والنصوص الحساسة أثناء العرض، وتبقى أدوات التحكم الخاصة به مخفية عن جمهورك.",
    ),
    "ob.p1": ("Veils follow windows as they move", "تتبع الستائر النوافذ أثناء تحريكها"),
    "ob.p2": ("A privacy curtain covers every screen with one shortcut", "ستارة خصوصية تغطي كل الشاشات باختصار واحد"),
    "ob.p3": ("Works offline — nothing leaves your PC", "يعمل دون إنترنت — لا يغادر شيء جهازك"),
    "ob.s2_title": ("What should VeilCast protect?", "ما الذي يحميه سِتر كاست؟"),
    "ob.s2_body": ("You can change this any time.", "يمكنك تغيير ذلك في أي وقت."),
    "ob.text": ("Also scan for sensitive text (account numbers, cards, emails…)", "افحص أيضاً النصوص الحساسة (أرقام الحسابات والبطاقات والبريد…)"),
    "ob.s3_title": ("You're ready", "كل شيء جاهز"),
    "ob.s3_body": (
        "Turn the shield on before you share your whole screen — or let VeilCast do it when a meeting app starts. Try it now with the test window.",
        "فعّل الدرع قبل مشاركة شاشتك كاملة — أو دع سِتر كاست يفعل ذلك عند بدء تطبيق اجتماعات. جرّبه الآن مع نافذة الاختبار.",
    ),
    "ob.next": ("Next", "التالي"),
    "ob.back": ("Back", "السابق"),
    "ob.finish": ("Start using VeilCast", "ابدأ استخدام سِتر كاست"),
    "ob.skip": ("Skip", "تخطٍّ"),
    "ob.try": ("Open the test window", "افتح نافذة الاختبار"),
    "ob.step": ("Step {i} of {n}", "الخطوة {i} من {n}"),
    # errors
    "err.title": ("Something went wrong", "حدث خطأ ما"),
    "err.body": (
        "VeilCast hit an unexpected problem and kept running. The details were written to the log file.",
        "واجه سِتر كاست مشكلة غير متوقعة واستمر في العمل. كُتبت التفاصيل في ملف السجل.",
    ),
}


def detect_system_language() -> str:
    try:
        from PySide6.QtCore import QLocale

        name = QLocale.system().name()
    except Exception:
        name = (locale.getlocale()[0] or "")
    return "ar" if name.lower().startswith("ar") else "en"


def set_language(lang: str) -> str:
    global _lang
    _lang = detect_system_language() if lang in ("auto", "", None) else ("ar" if lang == "ar" else "en")
    return _lang


def language() -> str:
    return _lang


def is_rtl() -> bool:
    return _lang == "ar"


def tr(msg_id: str, /, **kw) -> str:
    pair = S.get(msg_id)
    if pair is None:
        return msg_id
    text = pair[1] if _lang == "ar" else pair[0]
    if kw:
        try:
            text = text.format(**kw)
        except (KeyError, IndexError, ValueError):
            pass
    return text
